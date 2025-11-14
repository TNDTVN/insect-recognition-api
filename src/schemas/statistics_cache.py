from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID


class StatisticsCacheResponse(BaseModel):
    id: UUID
    species_name: str
    total_detections: int
    avg_confidence: Optional[float]
    last_updated: datetime

    model_config = {"from_attributes": True}
