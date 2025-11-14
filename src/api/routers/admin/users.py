# src/api/routers/admin/users.py
from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, Body, UploadFile, File
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta
from pathlib import Path
import shutil

from ....core.database import get_db
from ....core.security import get_current_admin_user
from ....models.account import Account
from ....models.user_profile import UserProfile
from ....models.history import History
from ....models.feedback import Feedback
from ....models.image_storage import ImageStorage
from ....schemas.account import AccountResponse
from ....schemas.user_profile import UserProfileUpdate, EmailUpdateRequest, RoleUpdateRequest

router = APIRouter()


class UpdateUserStatusRequest(BaseModel):
    is_active: bool


@router.get("/users", response_model=List[AccountResponse])
async def get_all_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    users = db.query(Account).options(
        joinedload(Account.profile)
    ).order_by(Account.created_at.desc()).offset(skip).limit(limit).all()

    # Transform dữ liệu để trả về cấu trúc giống API profile
    user_responses = []
    for user in users:
        profile_data = {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
            "role": user.role,
            "created_at": user.created_at,
            "updated_at": user.updated_at,
            # Thêm các trường profile vào root object
            "full_name": user.profile.full_name if user.profile else None,
            "phone_number": user.profile.phone_number if user.profile else None,
            "date_of_birth": user.profile.date_of_birth if user.profile else None,
            "address": user.profile.address if user.profile else None,
            "avatar_url": user.profile.avatar_url if user.profile else None,
        }
        user_responses.append(profile_data)

    return user_responses


@router.patch("/users/{user_id}/status")
async def update_user_status(
    user_id: UUID,
    request: Request,
    body: UpdateUserStatusRequest = Body(...),
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Cập nhật trạng thái người dùng (admin only)"""
    body_raw = await request.json()
    print(f"Raw request body: {body_raw}")
    print(
        f"Parsed user_id: {user_id}, is_active: {body.is_active}, type: {type(body.is_active)}")

    if user_id == current_user.id:
        raise HTTPException(
            status_code=400, detail="Cannot update your own status")

    user = db.query(Account).filter(Account.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.role == "admin":
        raise HTTPException(
            status_code=403, detail="Cannot change status of an admin user")

    user.is_active = body.is_active
    db.commit()
    print(f"Successfully updated user {user_id} to is_active={body.is_active}")
    return {"message": f"User {'activated' if body.is_active else 'deactivated'} successfully"}


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Xóa người dùng (admin only)"""
    if user_id == current_user.id:
        raise HTTPException(
            status_code=400, detail="Cannot delete your own account")

    user = db.query(Account).filter(Account.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    db.query(Feedback).filter(Feedback.account_id == user_id).delete()
    db.query(History).filter(History.account_id == user_id).delete()
    db.query(ImageStorage).filter(ImageStorage.account_id == user_id).delete()
    db.query(UserProfile).filter(UserProfile.account_id == user_id).delete()
    db.delete(user)
    db.commit()

    return {"message": "User deleted successfully"}


@router.get("/users/{user_id}/stats")
async def get_user_stats(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Lấy thống kê của người dùng (admin only)"""
    user = db.query(Account).filter(Account.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    detection_count = db.query(History).filter(
        History.account_id == user_id).count()
    feedback_count = db.query(Feedback).filter(
        Feedback.account_id == user_id).count()
    image_count = db.query(ImageStorage).filter(
        ImageStorage.account_id == user_id).count()
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    recent_activity = db.query(History).filter(
        History.account_id == user_id,
        History.detected_at >= thirty_days_ago
    ).count()

    return {
        "detection_count": detection_count,
        "feedback_count": feedback_count,
        "image_count": image_count,
        "recent_activity": recent_activity,
        "account_created": user.created_at.isoformat(),
        "last_login": user.updated_at.isoformat() if user.updated_at else user.created_at.isoformat(),
    }


@router.put("/users/{user_id}/profile")
async def update_user_profile(
    user_id: UUID,
    full_name: Optional[str] = Form(None),
    phone_number: Optional[str] = Form(None),
    date_of_birth: Optional[str] = Form(None),
    address: Optional[str] = Form(None),
    avatar: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    user = db.query(Account).filter(Account.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = db.query(UserProfile).filter(
        UserProfile.account_id == user_id).first()
    if not profile:
        # SỬA Ở ĐÂY: Không set full_name = username
        profile = UserProfile(account_id=user_id, full_name=None)
        db.add(profile)

    # Cập nhật các trường
    if full_name is not None:
        profile.full_name = full_name
    if phone_number is not None:
        profile.phone_number = phone_number
    if date_of_birth is not None:
        profile.date_of_birth = date_of_birth
    if address is not None:
        profile.address = address
    if avatar:
        AVATAR_DIR = Path(
            __file__).parent.parent.parent.parent / "public" / "avatars"
        AVATAR_DIR.mkdir(parents=True, exist_ok=True)
        if profile.avatar_url and not any(default in profile.avatar_url for default in {"profile.jpg", "admin.jpg"}):
            old_avatar_path = AVATAR_DIR / Path(profile.avatar_url).name
            if old_avatar_path.exists():
                old_avatar_path.unlink()
        file_extension = Path(avatar.filename).suffix
        new_filename = f"{user_id}{file_extension}"
        avatar_path = AVATAR_DIR / new_filename
        with open(avatar_path, "wb") as buffer:
            shutil.copyfileobj(avatar.file, buffer)
        profile.avatar_url = f"public/avatars/{new_filename}"

    db.commit()
    db.refresh(profile)
    return profile


@router.put("/users/{user_id}/email")
async def update_user_email(
    user_id: UUID,
    request: EmailUpdateRequest,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Update user email (admin only)"""
    user = db.query(Account).filter(Account.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    existing_user = db.query(Account).filter(
        Account.email == request.new_email).first()
    if existing_user and existing_user.id != user_id:
        raise HTTPException(status_code=400, detail="Email already exists")

    user.email = request.new_email
    db.commit()
    return {"message": "Email updated successfully"}


@router.put("/users/{user_id}/role")
async def update_user_role(
    user_id: UUID,
    request: RoleUpdateRequest,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Update user role (admin only)"""
    if user_id == current_user.id:
        raise HTTPException(
            status_code=400, detail="Cannot update your own role")

    user = db.query(Account).filter(Account.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if request.role not in ['user', 'admin']:
        raise HTTPException(status_code=400, detail="Invalid role")

    user.role = request.role
    db.commit()
    return {"message": "Role updated successfully"}


@router.delete("/users/{user_id}/avatar")
async def delete_user_avatar(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Delete user avatar (admin only)"""
    user = db.query(Account).filter(Account.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = db.query(UserProfile).filter(
        UserProfile.account_id == user_id).first()
    if not profile or not profile.avatar_url:
        raise HTTPException(status_code=400, detail="No avatar to delete")

    if not any(default in profile.avatar_url for default in {"profile.jpg", "admin.jpg"}):
        avatar_path = Path(__file__).parent.parent.parent.parent / \
            "public" / "avatars" / Path(profile.avatar_url).name
        if avatar_path.exists():
            avatar_path.unlink()

    profile.avatar_url = None
    db.commit()
    return {"message": "Avatar deleted successfully"}


@router.options("/users/{user_id}/profile")
async def options_user_profile():
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "PUT, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization"
        }
    )


@router.options("/users/{user_id}/email")
async def options_user_email():
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "PUT, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization"
        }
    )


@router.options("/users/{user_id}/role")
async def options_user_role():
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "PUT, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization"
        }
    )


@router.options("/users/{user_id}/avatar")
async def options_user_avatar():
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization"
        }
    )
