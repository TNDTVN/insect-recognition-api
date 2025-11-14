from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID


class SpeciesCreate(BaseModel):
    # Cho phép model_id là optional
    model_id: Optional[UUID] = Field(default=None)
    name_en: str
    name_vi: str
    description: Optional[str] = None
    harm: Optional[str] = None
    benefit: Optional[str] = None
    prevention: Optional[str] = None
    class_id: int
    image_path: Optional[str] = None  # Thêm trường cho đường dẫn ảnh

    model_config = {
        "from_attributes": True,
        "protected_namespaces": ()
    }


class SpeciesResponse(BaseModel):
    id: UUID
    model_id: UUID
    name_en: str
    name_vi: str
    description: Optional[str]
    harm: Optional[str]
    benefit: Optional[str]
    prevention: Optional[str]
    class_id: int
    image_path: Optional[str] = None  # Thêm trường cho đường dẫn ảnh

    model_config = {
        "from_attributes": True,
        "protected_namespaces": ()
    }
