from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timedelta, timezone
import hashlib, hmac

from app.config.db import get_db
from app.models.subscription import SubscriptionPlan
from app.models.teacherInsight import TeacherInsight
from app.models.student_subscription import StudentSubscription
from app.models.payment_order import PaymentOrder
from app.schemas.subscription import (
    CreatePlanSchema,
    CreateOrderSchema,
    VerifyPaymentSchema,
    PlanOut,
    StudentSubscriptionOut,
)
from app.schemas.plan import TeacherPlanResponse, UpdatePlanSchema
from app.schemas.auth import userRole
from app.services.razorpay_services import client
from app.dependencies.dependencies import get_current_user
from app.models.auth import User
from app.config.config import RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET
from app.services.plan import get_teacher_plans, get_plan_owned_by_teacher, delete_plan

from app.dependencies.require_teacher_group import require_teacher_group

router = APIRouter()


@router.post("/plan", status_code=status.HTTP_201_CREATED)
def create_plan(
    data: CreatePlanSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_teacher_group),
):
    group = (
        db.query(TeacherInsight)
        .filter(TeacherInsight.user_id == current_user.id)
        .first()
    )
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found for this teacher",
        )

    group_id = group.id

    plan_count = (
        db.query(SubscriptionPlan).filter(SubscriptionPlan.group_id == group_id).count()
    )

    if plan_count >= 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only 3 subscription plans are allowed per group",
        )

    plan = SubscriptionPlan(
        group_id=group_id,
        plan_name=data.plan_name,
        amount=data.amount,
        validity_days=data.validity_days,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    db.add(plan)
    db.commit()
    db.refresh(plan)

    return {"message": "Plan created successfully"}


@router.get("/me")
def get_my_created_plans(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_teacher_group),
):
    rows = get_teacher_plans(db, current_user.id)

    result = []
    for plan, group in rows:
        result.append(
            TeacherPlanResponse(
                id=plan.id,
                group_id=group.id,
                group_name=group.group_name,
                plan_name=plan.plan_name,
                amount=plan.amount,
                validity_days=plan.validity_days,
                created_at=plan.created_at,
            )
        )

    return result



@router.put("/{plan_id}")
def update_plan(
    plan_id: str,
    data: UpdatePlanSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != userRole.TEACHER:
        raise HTTPException(status_code=403, detail="Only teachers can update plans")

    plan = get_plan_owned_by_teacher(db, plan_id, current_user.id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found or not yours")

    if data.plan_name is not None:
        plan.plan_name = data.plan_name
    if data.amount is not None:
        plan.amount = data.amount
    if data.validity_days is not None:
        plan.validity_days = data.validity_days

    db.commit()
    db.refresh(plan)

    return {"message": "Plan updated successfully"}


@router.delete("/{plan_id}")
def delete_subscription_plan(
    plan_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != userRole.TEACHER:
        raise HTTPException(status_code=403, detail="Only teachers can delete plans")

    plan = get_plan_owned_by_teacher(db, plan_id, current_user.id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found or not yours")

    if plan.student_subscriptions or db.query(PaymentOrder).filter(PaymentOrder.plan_id == plan.id).first():
        raise HTTPException(
            status_code=400, detail="Cannot delete plan with subscriptions or payment orders"
        )

    delete_plan(db, plan)

    return {"message": "Plan deleted successfully"}


@router.get("/")
def get_all_plans(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    if current_user.role != userRole.STUDENT:
        raise HTTPException(status_code=403, detail="Only students can access plans")

    groups = (
        db.query(TeacherInsight)
        .options(
            joinedload(TeacherInsight.owner),
            selectinload(TeacherInsight.plans),
        )
        .filter(TeacherInsight.members.any(id=current_user.id))
        .all()
    )

    if not groups:
        return []

    group_ids = [g.id for g in groups]
    subs = (
        db.query(StudentSubscription)
        .filter(
            StudentSubscription.group_id.in_(group_ids),
            StudentSubscription.user_id == current_user.id,
        )
        .order_by(StudentSubscription.created_at.desc())
        .all()
    )
    latest_sub_by_group = {}
    for sub in subs:
        if sub.group_id not in latest_sub_by_group:
            latest_sub_by_group[sub.group_id] = sub

    result = []
    for group in groups:
        teacher = group.owner
        if not teacher:
            continue

        plans = group.plans
        subscription = latest_sub_by_group.get(group.id)

        result.append(
            {
                "teacher": {
                    "id": teacher.id,
                    "name": teacher.full_name,
                    "email": teacher.email,
                    "image_url": teacher.image_url,
                },
                "group": {
                    "id": group.id,
                    "name": group.group_name,
                    "image_url": group.image_url,
                },
                "plans": plans,
                "subscription": (
                    StudentSubscriptionOut.model_validate(subscription)
                    if subscription
                    else None
                ),
            }
        )

    return result


@router.post("/create-order")
def create_order(
    data: CreateOrderSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != userRole.STUDENT:
        raise HTTPException(403, "Only students can create payment orders")

    plan = db.get(SubscriptionPlan, data.plan_id)
    if not plan:
        raise HTTPException(404, "Plan not found")

    # Prevent paying again if current subscription has not expired and is still active
    active_sub = (
        db.query(StudentSubscription)
        .filter(
            StudentSubscription.user_id == current_user.id,
            StudentSubscription.group_id == plan.group_id,
            StudentSubscription.is_active == True,
            StudentSubscription.valid_till > datetime.utcnow(),
        )
        .first()
    )
    if active_sub:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have an active subscription for this teacher's group. You can subscribe again after it expires or is cancelled.",
        )

    order = client.order.create(
        {
            "amount": plan.amount * 100,
            "currency": "INR",
            "receipt": f"sub_{plan.id}",
        }
    )

    db.add(PaymentOrder(
        id=order["id"],
        user_id=current_user.id,
        plan_id=plan.id,
        amount=plan.amount * 100,
        validity_days=plan.validity_days,
    ))
    db.commit()

    return {
        "key": RAZORPAY_KEY_ID,
        "amount": order["amount"],
        "order_id": order["id"],
    }


@router.post("/verify-payment")
def verify_payment(
    data: VerifyPaymentSchema,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role != userRole.STUDENT:
        raise HTTPException(403, "Only students can verify payments")

    if not RAZORPAY_KEY_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment verification is not configured.",
        )

    body = f"{data.razorpay_order_id}|{data.razorpay_payment_id}"

    expected_sig = hmac.new(
        RAZORPAY_KEY_SECRET.encode(), body.encode(), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected_sig.encode(), data.razorpay_signature.encode()):
        raise HTTPException(400, "Invalid payment signature")

    order = (
        db.query(PaymentOrder)
        .filter(PaymentOrder.id == data.razorpay_order_id)
        .populate_existing()
        .with_for_update()
        .first()
    )
    if not order or order.user_id != user.id or order.plan_id != data.plan_id:
        raise HTTPException(400, "Payment order does not match this user and plan")

    used_payment = db.query(StudentSubscription).filter(or_(
        StudentSubscription.razorpay_order_id == order.id,
        StudentSubscription.razorpay_payment_id == data.razorpay_payment_id,
    )).first()
    if used_payment:
        raise HTTPException(400, "Payment or order has already been used")

    plan = db.get(SubscriptionPlan, order.plan_id)
    if not plan:
        raise HTTPException(404, "Plan not found")

    # Prevent duplicate payment verification for an active unexpired subscription
    active_sub = (
        db.query(StudentSubscription)
        .filter(
            StudentSubscription.user_id == user.id,
            StudentSubscription.group_id == plan.group_id,
            StudentSubscription.is_active == True,
            StudentSubscription.valid_till > datetime.utcnow(),
        )
        .first()
    )
    if active_sub:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have an active subscription for this group.",
        )

    valid_till = datetime.utcnow() + timedelta(days=order.validity_days)

    sub = StudentSubscription(
        user_id=user.id,
        group_id=plan.group_id,
        plan_id=plan.id,
        amount=order.amount // 100,
        valid_till=valid_till,
        razorpay_order_id=data.razorpay_order_id,
        razorpay_payment_id=data.razorpay_payment_id,
    )

    db.add(sub)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Payment or order has already been used")

    return {"message": "Subscription activated"}


@router.post("/cancel/{group_id}")
def cancel_student_subscription(
    group_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != userRole.STUDENT:
        raise HTTPException(status_code=403, detail="Only students can cancel their subscriptions")

    active_sub = (
        db.query(StudentSubscription)
        .filter(
            StudentSubscription.user_id == current_user.id,
            StudentSubscription.group_id == group_id,
            StudentSubscription.is_active == True,
            StudentSubscription.valid_till > datetime.utcnow(),
        )
        .order_by(StudentSubscription.created_at.desc())
        .first()
    )

    if not active_sub:
        raise HTTPException(status_code=404, detail="No active unexpired subscription found to cancel")

    active_sub.is_active = False
    active_sub.updated_at = datetime.utcnow()
    db.commit()

    return {"message": "Subscription cancelled successfully"}


@router.get("/stats")
def get_teacher_subscription_stats(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    if current_user.role != userRole.TEACHER:
        raise HTTPException(
            status_code=403, detail="Only teachers can access subscription stats"
        )

    # 1. Get Teacher's Group
    group = (
        db.query(TeacherInsight)
        .filter(TeacherInsight.user_id == current_user.id)
        .first()
    )

    if not group:
        return {"total_students": 0, "paid_students": 0, "total_earnings": 0}

    # 2. Total Students (Members of the group)
    # Since members is a relationship, we can use len() or a count query on the association table
    # Using len(group.members) might be inefficient for large groups, but okay for MVP.
    # Better to query count if possible, but relationship loading works.
    total_students = len(group.members)

    # 3. Paid Students (Active Subscriptions)
    paid_students_count = (
        db.query(StudentSubscription)
        .filter(
            StudentSubscription.group_id == group.id,
            StudentSubscription.is_active == True,
        )
        .count()
    )

    # 4. Total Earnings
    total_earnings_result = (
        db.query(func.sum(StudentSubscription.amount))
        .filter(StudentSubscription.group_id == group.id)
        .scalar()
    )
    total_earnings = total_earnings_result if total_earnings_result else 0

    return {
        "total_students": total_students,
        "paid_students": paid_students_count,
        "total_earnings": total_earnings,
    }


@router.get("/analytics")
def get_teacher_subscription_analytics(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    if current_user.role != userRole.TEACHER:
        raise HTTPException(
            status_code=403, detail="Only teachers can access subscription analytics"
        )

    # 1. Get Teacher's Group
    group = (
        db.query(TeacherInsight)
        .filter(TeacherInsight.user_id == current_user.id)
        .first()
    )

    if not group:
        return {"plan_earnings": [], "monthly_trends": []}

    # 2. Earnings per Plan (For Pie/Bar Chart)
    # Group by plan_name
    earnings_query = (
        db.query(
            SubscriptionPlan.plan_name,
            func.sum(StudentSubscription.amount).label("total_amount"),
        )
        .join(StudentSubscription, SubscriptionPlan.id == StudentSubscription.plan_id)
        .filter(StudentSubscription.group_id == group.id)
        .group_by(SubscriptionPlan.plan_name)
        .all()
    )

    plan_earnings = [
        {"name": row.plan_name, "value": row.total_amount} for row in earnings_query
    ]

    # 3. Monthly Trends (For Line/Area Chart)
    # Fetch all subscriptions and aggregate in Python to handle dates easily
    subs = (
        db.query(
            StudentSubscription.created_at,
            StudentSubscription.amount,
            SubscriptionPlan.plan_name,
        )
        .join(SubscriptionPlan, StudentSubscription.plan_id == SubscriptionPlan.id)
        .filter(StudentSubscription.group_id == group.id)
        .order_by(StudentSubscription.created_at)
        .all()
    )

    # Process into daily buckets for date-wise trends
    # Structure: [{"name": "2024-01-01", "Plan A": 100, "Plan B": 200}, ...]
    daily_map = {}

    for sub in subs:
        date_key = sub.created_at.strftime("%Y-%m-%d")

        if date_key not in daily_map:
            daily_map[date_key] = {"name": date_key}

        if sub.plan_name not in daily_map[date_key]:
            daily_map[date_key][sub.plan_name] = 0

        daily_map[date_key][sub.plan_name] += sub.amount

    # Convert map to list
    trends = list(daily_map.values())

    return {"plan_earnings": plan_earnings, "monthly_trends": trends}
