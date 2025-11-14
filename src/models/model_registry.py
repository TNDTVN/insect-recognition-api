from sqlalchemy import Column, String, Boolean, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.sql import func
from ..core.database import Base


class ModelRegistry(Base):
    __tablename__ = "model_registries"
    id = Column(PGUUID(as_uuid=True), primary_key=True,
                server_default=func.gen_random_uuid())
    name = Column(String, nullable=False)
    version = Column(String, nullable=False)
    description = Column(Text)
    file_path = Column(String, nullable=False)
    is_active = Column(Boolean, default=False)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())

    model_config = {
        "from_attributes": True,
        "protected_namespaces": ()
    }
