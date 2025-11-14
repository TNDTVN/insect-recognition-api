# models/feedback.py
from sqlalchemy import Column, Text, Boolean, DateTime
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.sql import func
from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship  # THÊM DÒNG NÀY
from ..core.database import Base


class Feedback(Base):
    __tablename__ = "feedbacks"
    id = Column(PGUUID(as_uuid=True), primary_key=True,
                server_default=func.gen_random_uuid())
    account_id = Column(PGUUID(as_uuid=True), ForeignKey(
        "accounts.id"), nullable=False)
    history_id = Column(PGUUID(as_uuid=True), ForeignKey(
        "histories.id"), nullable=False)
    comment = Column(Text)
    is_correct = Column(Boolean)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # THÊM QUAN HỆ
    history = relationship("History", back_populates="feedbacks")
    account = relationship("Account", back_populates="feedbacks")

    def __repr__(self):
        return f"<Feedback {self.id}>"
