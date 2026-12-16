from sqlalchemy import Boolean, Column, Enum, Integer, String, DateTime, Table, ForeignKey
from sqlalchemy.orm import relationship
from ..config.db import Base
import uuid
import enum
from datetime import datetime, timezone


def _utc_now():
    return datetime.now(timezone.utc)

class userRole(str, enum.Enum):
    STUDENT = "student"
    TEACHER = "teacher"

group_members = Table(
    "group_members",
    Base.metadata,
    Column("group_id", String, ForeignKey("teacher_insights.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", String, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
)

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    full_name = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    image_url = Column(String, nullable=True)
    image_url_id = Column(String, nullable=True)
    role = Column(Enum(userRole), default=userRole.STUDENT, nullable=False)
    hashed_password = Column(String)
    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    teacher_sub = relationship("TeacherInsight", back_populates="owner")
    groups = relationship("TeacherInsight", secondary=group_members, back_populates="members")
    notes = relationship("Note", back_populates="owner")

    interviewpreps = relationship("InterviewPrep", back_populates="owner")

    docsuploads = relationship("DocsUpload", back_populates="owner")

    student_sub = relationship("StudentInsight", back_populates="owner")

    assignments = relationship("Assignment", back_populates="owner", cascade="all, delete-orphan")
    submissions = relationship("Submission", back_populates="student", cascade="all, delete-orphan")

    sent_messages = relationship("GroupMessage", back_populates="sender", cascade="all, delete-orphan")

    student_subscriptions = relationship("StudentSubscription", back_populates="user", cascade="all, delete-orphan")