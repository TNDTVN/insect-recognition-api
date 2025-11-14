from fastapi import APIRouter, Depends
from ...schemas.user_profile import UserProfileUpdate
from ...services import auth_service
from ...core.security import get_current_user

router = APIRouter()


@router.put("/profile")
async def update_profile(profile: UserProfileUpdate, current_user=Depends(get_current_user)):
    return await auth_service.update_profile(current_user.id, profile)
