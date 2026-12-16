from sqlalchemy import Boolean, Column, Enum, Integer, String, DateTime, Table, ForeignKey, JSON, UniqueConstraint
from sqlalchemy.orm import relationship
from ..config.db import Base
import uuid
import enum
from datetime import datetime, timezone


def _utc_now():
    return datetime.now(timezone.utc)


class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    due_date = Column(DateTime, nullable=False)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    is_generating = Column(Boolean, default=False)

    owner = relationship("User", back_populates="assignments")
    questions = relationship("AssignmentQuestion", back_populates="assignment", cascade="all, delete-orphan")
    submissions = relationship("Submission", back_populates="assignment", cascade="all, delete-orphan")

    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    group_id = Column(String, ForeignKey("teacher_insights.id"), nullable=False, index=True)
    group = relationship("TeacherInsight", back_populates="assignments")



class AssignmentQuestion(Base):
    __tablename__ ="assignment_questions"
    __table_args__ = (UniqueConstraint("assignment_id", name="uq_assignment_questions_assignment"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    assignment_id = Column(String, ForeignKey("assignments.id", ondelete="CASCADE"), nullable=False)
    question_text = Column(JSON, nullable=False, default=dict)

    assignment = relationship("Assignment", back_populates="questions")

    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (UniqueConstraint("student_id", "assignment_id", name="uq_submissions_student_assignment"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    assignment_id = Column(String, ForeignKey("assignments.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    answers = Column(JSON, nullable=False, default=dict)
    submitted_at = Column(DateTime(timezone=True), default=_utc_now)
    grade = Column(Integer)
    feedback = Column(String)
    status = Column(String, nullable=False, default="completed", server_default="completed")

    assignment = relationship("Assignment", back_populates="submissions")
    student = relationship("User", back_populates="submissions")
