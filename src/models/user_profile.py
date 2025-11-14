# models/user_profile.py
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(PGUUID(as_uuid=True), primary_key=True,
                server_default=func.gen_random_uuid())
    account_id = Column(PGUUID(as_uuid=True), ForeignKey(
        "accounts.id"), nullable=False, unique=True)
    full_name = Column(String)
    avatar_url = Column(String)
    phone_number = Column(String)
    date_of_birth = Column(DateTime(timezone=True))
    address = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # QUAN HỆ
    account = relationship("Account", back_populates="profile")
