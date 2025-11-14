# schemas/feedback.py
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID


class FeedbackCreate(BaseModel):
    image_id: UUID
    comment: Optional[str] = None
    is_correct: bool


class FeedbackResponse(BaseModel):
    id: UUID
    account_id: UUID
    history_id: UUID
    comment: Optional[str]
    is_correct: bool
    created_at: datetime

    model_config = {"from_attributes": True}

# THÊM SCHEMA CHO HISTORY VÀ IMAGE


class ImageBasic(BaseModel):
    id: UUID
    file_path: str
    annotated_path: Optional[str]

    model_config = {"from_attributes": True}


class HistoryWithImage(BaseModel):
    id: UUID
    result_species: Optional[str] = None
    confidence: Optional[float] = None
    detected_at: Optional[datetime] = None  # Đổi thành Optional
    image_id: Optional[UUID] = None
    image: Optional[ImageBasic] = None

    model_config = {"from_attributes": True}


class AccountBasic(BaseModel):
    id: Optional[UUID] = None  # Đổi thành Optional
    username: str
    email: str

    model_config = {"from_attributes": True}


class FeedbackWithDetails(BaseModel):
    id: UUID
    account_id: UUID
    history_id: UUID
    comment: Optional[str]
    is_correct: bool
    created_at: datetime

    # Thông tin chi tiết
    history: Optional[HistoryWithImage] = None
    account: Optional[AccountBasic] = None

    model_config = {"from_attributes": True}
