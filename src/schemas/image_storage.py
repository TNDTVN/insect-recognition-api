from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID


class ImageStorageResponse(BaseModel):
    id: UUID
    account_id: Optional[UUID]
    file_path: str
    annotated_path: str
    uploaded_at: datetime
    file_size: int
    file_type: str

    model_config = {"from_attributes": True}
