# api/routers/profile.py
import os
import shutil
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from pathlib import Path
from uuid import UUID
from typing import Optional
from ...core.database import get_db
from ...core.security import get_current_user
from ...models.account import Account
from ...models.user_profile import UserProfile
from ...schemas.user_profile import AccountUpdateRequest, EmailUpdateRequest, UserProfileUpdate, UserProfileResponse

router = APIRouter()

# Thư mục lưu avatar
AVATAR_DIR = Path(__file__).parent.parent.parent / "public" / "avatars"
DEFAULT_AVATARS = {"profile.jpg", "admin.jpg"}


@router.get("/me", response_model=UserProfileResponse)
async def get_my_profile(
    current_user: Account = Depends(
        get_current_user),  # SỬA: Account thay vì dict
    db: Session = Depends(get_db)
):
    """Lấy thông tin profile của user hiện tại"""
    profile = db.query(UserProfile).filter(
        UserProfile.account_id == current_user.id).first()  # SỬA: current_user.id

    if not profile:
        # Tạo profile nếu chưa có
        profile = UserProfile(
            account_id=current_user.id,  # SỬA: current_user.id
            full_name=current_user.username
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)

    return profile


@router.put("/profile", response_model=UserProfileResponse)
async def update_profile(
    full_name: Optional[str] = Form(None),
    phone_number: Optional[str] = Form(None),
    date_of_birth: Optional[str] = Form(None),
    address: Optional[str] = Form(None),
    avatar: Optional[UploadFile] = File(None),
    current_user: Account = Depends(
        get_current_user),  # SỬA: Account thay vì dict
    db: Session = Depends(get_db)
):
    """Cập nhật thông tin profile với avatar"""
    # Lấy hoặc tạo profile
    profile = db.query(UserProfile).filter(
        UserProfile.account_id == current_user.id).first()  # SỬA: current_user.id

    if not profile:
        # SỬA: current_user.id
        profile = UserProfile(account_id=current_user.id)
        db.add(profile)

    # Cập nhật các trường thông tin
    if full_name is not None:
        profile.full_name = full_name
    if phone_number is not None:
        profile.phone_number = phone_number
    if date_of_birth is not None:
        profile.date_of_birth = date_of_birth
    if address is not None:
        profile.address = address

    # Xử lý avatar
    if avatar:
        # Đảm bảo thư mục tồn tại
        AVATAR_DIR.mkdir(parents=True, exist_ok=True)

        # Xóa avatar cũ nếu không phải là ảnh mặc định
        if profile.avatar_url and not any(default in profile.avatar_url for default in DEFAULT_AVATARS):
            old_avatar_path = AVATAR_DIR / Path(profile.avatar_url).name
            if old_avatar_path.exists():
                old_avatar_path.unlink()

        # Lưu avatar mới
        file_extension = Path(avatar.filename).suffix
        # SỬA: current_user.id
        new_filename = f"{current_user.id}{file_extension}"
        avatar_path = AVATAR_DIR / new_filename

        with open(avatar_path, "wb") as buffer:
            shutil.copyfileobj(avatar.file, buffer)

        profile.avatar_url = f"/public/avatars/{new_filename}"

    db.commit()
    db.refresh(profile)
    return profile


@router.delete("/avatar")
async def delete_avatar(
    current_user: Account = Depends(
        get_current_user),  # SỬA: Account thay vì dict
    db: Session = Depends(get_db)
):
    """Xóa avatar (trở về ảnh mặc định)"""
    profile = db.query(UserProfile).filter(
        UserProfile.account_id == current_user.id).first()  # SỬA: current_user.id

    if not profile or not profile.avatar_url:
        raise HTTPException(400, "No avatar to delete")

    # Chỉ xóa nếu không phải ảnh mặc định
    if not any(default in profile.avatar_url for default in DEFAULT_AVATARS):
        avatar_path = AVATAR_DIR / Path(profile.avatar_url).name
        if avatar_path.exists():
            avatar_path.unlink()

    profile.avatar_url = None
    db.commit()

    return {"message": "Avatar deleted successfully"}


@router.put("/email")
async def update_email(
    request: EmailUpdateRequest,  # Nhận từ request body thay vì Form
    current_user: Account = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cập nhật email với kiểm tra trùng lặp"""
    # Kiểm tra email đã tồn tại chưa
    existing_user = db.query(Account).filter(
        Account.email == request.new_email).first()
    if existing_user and existing_user.id != current_user.id:
        raise HTTPException(400, "Email already exists")

    # Cập nhật email
    current_user.email = request.new_email
    db.commit()

    return {"message": "Email updated successfully"}

# SỬA ENDPOINT UPDATE ACCOUNT


@router.put("/account")
async def update_account_info(
    request: AccountUpdateRequest,  # Nhận từ request body thay vì Form
    current_user: Account = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cập nhật thông tin tài khoản (username)"""
    if request.username:
        # Kiểm tra username đã tồn tại chưa
        existing_user = db.query(Account).filter(
            Account.username == request.username).first()
        if existing_user and existing_user.id != current_user.id:
            raise HTTPException(400, "Username already exists")
        current_user.username = request.username

    db.commit()
    return {"message": "Account info updated successfully"}

# THÊM CORS OPTIONS CHO CÁC ENDPOINT MỚI


@router.options("/email")
async def options_email():
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "PUT, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization"
        }
    )


@router.options("/account")
async def options_account():
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "PUT, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization"
        }
    )
