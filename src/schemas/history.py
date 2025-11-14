# schemas/history.py
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID


class ImageInfo(BaseModel):
    id: UUID
    file_path: str
    annotated_path: str
    uploaded_at: datetime

    model_config = {"from_attributes": True, "protected_namespaces": ()}


# schemas/history.py - SỬA HistoryResponse
class HistoryResponse(BaseModel):
    id: UUID
    account_id: UUID
    image_id: Optional[UUID] = None
    model_id: UUID
    result_species: str
    confidence: float
    detected_at: datetime
    bounding_boxes: Optional[Dict[str, Any]] = None
    account: Optional[Dict[str, str]] = None
    image: Optional[ImageInfo] = None
    object_count: Optional[int] = 1
    species_count: Optional[int] = 1

    model_config = {"from_attributes": True, "protected_namespaces": ()}


class HistoryCreate(BaseModel):
    account_id: UUID
    image_id: UUID
    model_id: UUID
    result_species: str
    confidence: float
    bounding_boxes: Optional[Dict[str, Any]] = None

    model_config = {"from_attributes": True, "protected_namespaces": ()}
