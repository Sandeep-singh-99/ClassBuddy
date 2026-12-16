from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from ..config.db import Base
import uuid
from datetime import datetime, timezone


def _utc_now():
    return datetime.now(timezone.utc)

class OAuthRefreshToken(Base):
    __tablename__ = "oauth_refresh_tokens"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    token_hash = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(String, ForeignKey("oauth_clients.client_id", ondelete="CASCADE"), nullable=False, index=True)
    scope = Column(String, nullable=False)
    family_id = Column(String, index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    replaced_by = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    client = relationship("OAuthClient")
    user = relationship("User")
