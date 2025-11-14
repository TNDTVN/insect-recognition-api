# models/history.py
from sqlalchemy import Column, String, Float, DateTime, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base


class History(Base):
    __tablename__ = "histories"
    id = Column(PGUUID(as_uuid=True), primary_key=True,
                server_default=func.gen_random_uuid())
    account_id = Column(PGUUID(as_uuid=True), ForeignKey(
        "accounts.id"), nullable=False)
    image_id = Column(PGUUID(as_uuid=True), ForeignKey(
        "image_storages.id"), nullable=False)
    model_id = Column(PGUUID(as_uuid=True), ForeignKey(
        "model_registries.id"), nullable=False)
    result_species = Column(String)
    confidence = Column(Float)
    detected_at = Column(DateTime(timezone=True), server_default=func.now())
    bounding_boxes = Column(JSON)

    # QUAN HỆ
    image = relationship("ImageStorage", back_populates="histories")
    account = relationship("Account", back_populates="histories")
    model = relationship("ModelRegistry")
    feedbacks = relationship(
        "Feedback", back_populates="history")  # THÊM QUAN HỆ NÀY

    model_config = {"from_attributes": True, "protected_namespaces": ()}
