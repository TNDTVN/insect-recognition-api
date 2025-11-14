from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID


class VerificationCodeResponse(BaseModel):
    id: UUID
    account_id: UUID
    code: str
    purpose: str
    is_used: bool
    created_at: datetime
    expires_at: datetime

    model_config = {"from_attributes": True}
