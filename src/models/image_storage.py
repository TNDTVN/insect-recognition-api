# models/image_storage.py
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base


class ImageStorage(Base):
    __tablename__ = "image_storages"

    id = Column(PGUUID(as_uuid=True), primary_key=True,
                server_default=func.gen_random_uuid())
    account_id = Column(PGUUID(as_uuid=True), ForeignKey(
        "accounts.id"), nullable=False)
    file_path = Column(String, nullable=False)
    annotated_path = Column(String)
    file_size = Column(Integer)
    file_type = Column(String)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())

    # Quan hệ
    account = relationship("Account", back_populates="images")
    histories = relationship(
        "History", back_populates="image", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<ImageStorage {self.id}>"
