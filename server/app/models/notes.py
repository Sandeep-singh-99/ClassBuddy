from sqlalchemy import Boolean, Column, Enum, Integer, String, DateTime, Table, ForeignKey
from sqlalchemy.orm import relationship
from ..config.db import Base
import uuid
import enum
from datetime import datetime, timezone


def _utc_now():
    return datetime.now(timezone.utc)


class Note(Base):
    __tablename__ = "notes"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, index=True, nullable=False)
    content = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)

    owner = relationship("User", back_populates="notes")

    group_id = Column(String, ForeignKey("teacher_insights.id"), nullable=False, index=True)

    group = relationship("TeacherInsight", back_populates="notes")