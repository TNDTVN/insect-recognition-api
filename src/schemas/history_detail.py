# schemas/history_detail.py
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime
from uuid import UUID
from .image_storage import ImageStorageResponse


class DetectionDetail(BaseModel):
    species_name: str
    confidence: float
    bounding_box: Optional[Dict[str, Any]] = None
    detected_at: datetime

    model_config = {"from_attributes": True}


class HistoryDetailResponse(BaseModel):
    image_id: UUID
    annotated_image_url: str
    original_image_url: str
    total_detections: int
    detections: List[DetectionDetail]
    created_at: datetime

    model_config = {"from_attributes": True}
