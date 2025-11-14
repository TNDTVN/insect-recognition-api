from sqlalchemy import Column, String, Text, Enum, Integer
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.sql import func
from sqlalchemy import ForeignKey
from ..core.database import Base


class Species(Base):
    __tablename__ = "species"
    id = Column(PGUUID(as_uuid=True), primary_key=True,
                server_default=func.gen_random_uuid())
    model_id = Column(PGUUID(as_uuid=True), ForeignKey(
        "model_registries.id"), nullable=False)
    name_en = Column(String, nullable=False)
    name_vi = Column(String, nullable=False)
    description = Column(Text)
    harm = Column(Text)
    benefit = Column(Text)
    prevention = Column(Text)
    class_id = Column(Integer, nullable=False)
    image_path = Column(String, nullable=True)  # Thêm cột cho đường dẫn ảnh

    model_config = {
        "from_attributes": True,
        "protected_namespaces": ()
    }
