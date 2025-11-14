# models/account.py
from sqlalchemy import Column, String, Boolean, DateTime
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base


class Account(Base):
    __tablename__ = "accounts"

    id = Column(PGUUID(as_uuid=True), primary_key=True,
                server_default=func.gen_random_uuid())
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    role = Column(String, default="user")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(
    ), onupdate=func.now())

    # Quan hệ
    profile = relationship(
        "UserProfile", back_populates="account", uselist=False)
    images = relationship(
        "ImageStorage", back_populates="account", cascade="all, delete-orphan")
    histories = relationship(
        "History", back_populates="account", cascade="all, delete-orphan")
    feedbacks = relationship("Feedback", back_populates="account",
                             cascade="all, delete-orphan")  # THÊM QUAN HỆ NÀY

    model_config = {
        "from_attributes": True,
        "protected_namespaces": ()
    }
