from sqlalchemy import Column, String, Integer, Float, DateTime
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.sql import func
from ..core.database import Base


class StatisticsCache(Base):
    __tablename__ = "statistics_cache"
    id = Column(PGUUID(as_uuid=True), primary_key=True,
                server_default=func.gen_random_uuid())
    species_name = Column(String, nullable=False)
    total_detections = Column(Integer, nullable=False)
    avg_confidence = Column(Float)
    last_updated = Column(DateTime(timezone=True), server_default=func.now())
