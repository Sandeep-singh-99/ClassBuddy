from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.config.db import Base
import uuid
from datetime import datetime, timezone


def _utc_now():
    return datetime.now(timezone.utc)


class GroupMessage(Base):
    __tablename__ = "group_messages"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    group_id = Column(String, ForeignKey("teacher_insights.id"), nullable=False, index=True)
    sender_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)

    message = Column(Text, nullable=False)

    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    group = relationship("TeacherInsight", back_populates="messages")
    sender = relationship("User", back_populates="sent_messages")