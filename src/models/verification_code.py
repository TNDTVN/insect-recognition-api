from sqlalchemy import Column, String, Boolean, DateTime, Enum
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.sql import func
from sqlalchemy import ForeignKey
from ..core.database import Base


class VerificationCode(Base):
    __tablename__ = "verification_codes"
    id = Column(PGUUID(as_uuid=True), primary_key=True,
                server_default=func.gen_random_uuid())
    account_id = Column(PGUUID(as_uuid=True), ForeignKey(
        "accounts.id"), nullable=False)
    code = Column(String, nullable=False)
    purpose = Column(Enum('RESET_PASSWORD', 'VERIFY_EMAIL',
                     name='purpose_enum'), nullable=False)
    is_used = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
