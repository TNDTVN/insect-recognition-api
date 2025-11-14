# api/routers/auth.py
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from requests import Session

from ...core.database import get_db
from ...models.account import Account
from ...services import auth_service
from ...schemas.account import AccountCreate, AccountUpdate, ChangePasswordRequest, LoginRequest, ForgotPasswordRequest, ResetPasswordRequest
from ...core.security import get_current_user, hash_password, verify_password

router = APIRouter()

# Xử lý preflight OPTIONS requests


@router.options("/register")
async def options_register():
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization"
        }
    )


@router.options("/login")
async def options_login():
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization"
        }
    )


@router.post("/register")
async def register(account: AccountCreate):
    return await auth_service.register(account)


@router.post("/login")
async def login(account: LoginRequest):
    return await auth_service.login(account)


@router.get("/verify-email")  # Thay đổi từ POST thành GET
async def verify_email_endpoint(token: str, db: Session = Depends(get_db)):
    return await auth_service.verify_email(token, db)


@router.post("/resend-verification-email")
async def resend_verification_email(current_user: Account = Depends(get_current_user), db: Session = Depends(get_db)):
    """Gửi lại email xác minh cho người dùng chưa xác minh"""
    return await auth_service.resend_verification_email(current_user.id, db)


@router.post("/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    """Yêu cầu gửi email đặt lại mật khẩu"""
    return await auth_service.forgot_password(request.email)


@router.post("/reset-password")
async def reset_password(request: ResetPasswordRequest):
    """Đặt lại mật khẩu với token"""
    return await auth_service.reset_password(request.token, request.new_password)
# api/routers/auth.py - ĐẢM BẢO CÓ ENDPOINT NÀY


@router.get("/me")
async def get_current_user(current_user: dict = Depends(get_current_user)):
    return current_user

# api/routers/auth.py - THÊM ENDPOINT CHANGE PASSWORD


@router.put("/change-password")
async def change_password(
    request: ChangePasswordRequest,  # Nhận dữ liệu từ request body
    current_user: Account = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Đổi mật khẩu"""
    # Kiểm tra mật khẩu cũ
    if not verify_password(request.old_password, current_user.hashed_password):
        raise HTTPException(400, "Mật khẩu cũ không đúng")

    # Kiểm tra mật khẩu mới
    if len(request.new_password) < 6:
        raise HTTPException(400, "Mật khẩu mới phải có ít nhất 6 ký tự")

    # Cập nhật mật khẩu mới
    current_user.hashed_password = hash_password(request.new_password)
    db.commit()

    return {"message": "Đổi mật khẩu thành công"}
