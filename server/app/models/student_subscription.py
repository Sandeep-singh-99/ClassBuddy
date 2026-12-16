from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Boolean, UniqueConstraint
from sqlalchemy.orm import relationship
from app.config.db import Base
from uuid import uuid4
from datetime import datetime, timezone


def _utc_now():
    return datetime.now(timezone.utc)

class StudentSubscription(Base):
    __tablename__ = "student_subscriptions"
    __table_args__ = (
        UniqueConstraint("razorpay_order_id", name="uq_student_subscriptions_order"),
        UniqueConstraint("razorpay_payment_id", name="uq_student_subscriptions_payment"),
    )

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid4()))

    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    group_id = Column(String, ForeignKey("teacher_insights.id", ondelete="CASCADE"), index=True)
    plan_id = Column(String, ForeignKey("subscription_plans.id", ondelete="CASCADE"), index=True)

    amount = Column(Integer, nullable=False)
    start_date = Column(DateTime(timezone=True), default=_utc_now)
    valid_till = Column(DateTime(timezone=True))
    is_active = Column(Boolean, default=True)

    razorpay_order_id = Column(String, nullable=True)
    razorpay_payment_id = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", back_populates="student_subscriptions")
    group = relationship("TeacherInsight", back_populates="student_subscriptions")
    plan = relationship("SubscriptionPlan", back_populates="student_subscriptions")

