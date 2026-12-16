from datetime import datetime, timezone


def _utc_now():
    return datetime.now(timezone.utc)

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from app.config.db import Base


class PaymentOrder(Base):
    __tablename__ = "payment_orders"

    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    plan_id = Column(String, ForeignKey("subscription_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    amount = Column(Integer, nullable=False)  # INR paise, as sent to Razorpay.
    validity_days = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc_now, nullable=False)
