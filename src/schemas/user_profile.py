# src/api/schemas/user_profile.py
from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime
from uuid import UUID


class UserProfileBase(BaseModel):
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    date_of_birth: Optional[date] = None  # Sử dụng datetime.date
    address: Optional[str] = None
    avatar_url: Optional[str] = None


class UserProfileCreate(UserProfileBase):
    pass


class UserProfileUpdate(UserProfileBase):
    pass


class UserProfileResponse(UserProfileBase):
    account_id: UUID
    created_at: datetime

    @property
    def joined_at(self) -> datetime:
        return self.created_at

    class Config:
        from_attributes = True


class EmailUpdateRequest(BaseModel):
    new_email: str


class AccountUpdateRequest(BaseModel):
    username: Optional[str] = None


class RoleUpdateRequest(BaseModel):
    role: str
