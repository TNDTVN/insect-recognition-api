# src/schemas/model_registry.py
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID


class ModelRegistryCreate(BaseModel):
    name: str
    version: str
    description: Optional[str] = None
    file_path: str

    model_config = {
        "from_attributes": True,
        "protected_namespaces": ()  # THÊM DÒNG NÀY
    }


class ModelRegistryUpdate(BaseModel):
    name: Optional[str] = None
    version: Optional[str] = None
    description: Optional[str] = None
    file_path: Optional[str] = None
    is_active: Optional[bool] = None

    model_config = {
        "from_attributes": True,
        "protected_namespaces": ()  # THÊM DÒNG NÀY
    }


class ModelRegistryResponse(BaseModel):
    id: UUID
    name: str
    version: str
    description: Optional[str]
    file_path: str
    is_active: bool
    uploaded_at: datetime

    model_config = {
        "from_attributes": True,
        "protected_namespaces": ()  # THÊM DÒNG NÀY
    }
