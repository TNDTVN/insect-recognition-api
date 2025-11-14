# services/auth_service.py
from datetime import datetime, timedelta, timezone
import uuid
from fastapi.params import Depends
from sqlalchemy.orm import Session
from fastapi import HTTPException
import logging

from ..core.security import hash_password, verify_password, create_access_token
from ..core.database import get_db
from ..models.account import Account
from ..models.user_profile import UserProfile
from ..models.verification_code import VerificationCode
from ..schemas.account import AccountCreate, LoginRequest
from .email_service import email_service

logger = logging.getLogger(__name__)


async def resend_verification_email(account_id: str, db: Session = Depends(get_db)):
    try:
        # Kiểm tra tài khoản
        account = db.query(Account).filter(Account.id == account_id).first()
        if not account:
            raise HTTPException(404, "Tài khoản không tồn tại")

        # Kiểm tra xem tài khoản đã xác minh chưa
        if account.is_verified:
            raise HTTPException(400, "Tài khoản đã được xác minh")

        # Kiểm tra mã xác minh cũ (nếu có)
        existing_code = db.query(VerificationCode).filter(
            VerificationCode.account_id == account_id,
            VerificationCode.purpose == 'VERIFY_EMAIL',
            VerificationCode.is_used == False
        ).first()

        # Sử dụng datetime.now() thay vì datetime.utcnow() để đồng bộ múi giờ
        current_time = datetime.now(timezone.utc)

        # Nếu có mã chưa sử dụng và chưa hết hạn, sử dụng lại mã đó
        if existing_code and existing_code.expires_at > current_time:
            verification_token = existing_code.code
        else:
            # Tạo mã xác minh mới
            verification_token = str(uuid.uuid4())
            expires_at = datetime.now(timezone.utc) + timedelta(hours=24)

            verification_code = VerificationCode(
                account_id=account_id,
                code=verification_token,
                purpose='VERIFY_EMAIL',
                expires_at=expires_at
            )
            db.add(verification_code)
            db.commit()

        # Gửi email xác minh
        try:
            await email_service.send_verification_email(
                email=account.email,
                verification_token=verification_token,
                username=account.username
            )
            logger.info(f"Đã gửi lại email xác minh đến {account.email}")
        except Exception as e:
            logger.error(
                f"Lỗi khi gửi lại email xác minh đến {account.email}: {str(e)}")
            raise HTTPException(500, f"Lỗi khi gửi email xác minh: {str(e)}")

        return {"message": "Email xác minh đã được gửi lại. Vui lòng kiểm tra hộp thư của bạn."}

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Lỗi khi gửi lại email xác minh: {str(e)}")
        raise HTTPException(500, f"Lỗi khi gửi lại email xác minh: {str(e)}")


async def register(account: AccountCreate):
    db = next(get_db())

    # Kiểm tra username đã tồn tại
    if db.query(Account).filter(Account.username == account.username).first():
        raise HTTPException(400, "Tên đăng nhập đã tồn tại")

    # Kiểm tra email đã tồn tại
    if db.query(Account).filter(Account.email == account.email).first():
        raise HTTPException(400, "Email đã được đăng ký")

    try:
        # Tạo account
        hashed = hash_password(account.password)
        db_account = Account(
            username=account.username,
            email=account.email,
            hashed_password=hashed,
            is_verified=False
        )
        db.add(db_account)
        db.commit()
        db.refresh(db_account)

        # Tạo user profile
        db_profile = UserProfile(
            account_id=db_account.id,
            full_name=account.full_name,
            avatar_url='public/avatars/profile.jpg'
        )
        db.add(db_profile)
        db.commit()

        # Tạo mã xác minh
        verification_token = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(hours=24)

        verification_code = VerificationCode(
            account_id=db_account.id,
            code=verification_token,
            purpose='VERIFY_EMAIL',
            expires_at=expires_at
        )
        db.add(verification_code)
        db.commit()

        # Gửi email xác minh
        try:
            await email_service.send_verification_email(
                email=db_account.email,
                verification_token=verification_token,
                username=account.full_name or account.username
            )
            logger.info(f"Đã gửi email xác minh đến {db_account.email}")
        except Exception as e:
            logger.error(
                f"Lỗi khi gửi email xác minh đến {db_account.email}: {str(e)}")
            pass

        return {
            "message": "Đăng ký thành công. Vui lòng kiểm tra email để xác minh tài khoản.",
            "user": {
                "id": str(db_account.id),
                "username": db_account.username,
                "email": db_account.email,
                "full_name": account.full_name,
                "avatar_url": db_profile.avatar_url,
                "is_verified": db_account.is_verified
            }
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Lỗi đăng ký: {str(e)}")
        raise HTTPException(500, f"Lỗi đăng ký: {str(e)}")


async def verify_email(token: str, db: Session = Depends(get_db)):
    try:
        verification_code = db.query(VerificationCode).filter(
            VerificationCode.code == token,
            VerificationCode.purpose == 'VERIFY_EMAIL',
            VerificationCode.is_used == False,
            VerificationCode.expires_at > datetime.now(timezone.utc)
        ).first()

        if not verification_code:
            # Kiểm tra xem token đã được sử dụng hay chưa
            used_code = db.query(VerificationCode).filter(
                VerificationCode.code == token,
                VerificationCode.purpose == 'VERIFY_EMAIL',
                VerificationCode.is_used == True
            ).first()
            if used_code:
                raise HTTPException(
                    400, "Mã xác minh đã được sử dụng. Vui lòng đăng nhập nếu tài khoản đã được xác minh."
                )
            raise HTTPException(
                400, "Mã xác minh không hợp lệ hoặc đã hết hạn"
            )

        account = db.query(Account).filter(
            Account.id == verification_code.account_id).first()
        if not account:
            raise HTTPException(400, "Tài khoản không tồn tại")

        account.is_verified = True
        verification_code.is_used = True
        db.commit()

        logger.info(
            f"Xác minh email thành công cho tài khoản: {account.email}")
        return {"message": "Xác minh email thành công"}

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Lỗi xác minh email: {str(e)}")
        raise HTTPException(500, "Lỗi xác minh email")
# services/auth_service.py


async def login(account: LoginRequest):
    db = next(get_db())
    db_account = db.query(Account).filter(
        Account.username == account.username).first()

    if not db_account:
        raise HTTPException(401, "Tên đăng nhập hoặc mật khẩu không đúng")

    if not verify_password(account.password, db_account.hashed_password):
        raise HTTPException(401, "Tên đăng nhập hoặc mật khẩu không đúng")

    if not db_account.is_active:
        raise HTTPException(
            status_code=403,
            detail="Tài khoản của bạn đã bị vô hiệu hóa. Vui lòng liên hệ quản trị viên."
        )

    db_profile = db.query(UserProfile).filter(
        UserProfile.account_id == db_account.id).first()

    user_data = {
        "id": str(db_account.id),
        "username": db_account.username,
        "email": db_account.email,
        "is_active": db_account.is_active,
        "is_verified": db_account.is_verified,
        "role": db_account.role,
        "created_at": db_account.created_at.isoformat() if db_account.created_at else None,
        "updated_at": db_account.updated_at.isoformat() if db_account.updated_at else None,
        "full_name": db_profile.full_name if db_profile else None,
        "avatar_url": db_profile.avatar_url if db_profile else None
    }

    return {
        "access_token": create_access_token(str(db_account.id)),
        "token_type": "bearer",
        "user": user_data
    }


async def forgot_password(email: str):
    db = next(get_db())

    try:
        account = db.query(Account).filter(Account.email == email).first()
        if not account:
            logger.info(
                f"Password reset requested for non-existent email: {email}")
            return {"message": "Nếu email tồn tại, chúng tôi đã gửi liên kết đặt lại mật khẩu"}

        reset_token = str(uuid.uuid4())
        expires_at = datetime.utcnow() + timedelta(hours=1)

        verification_code = VerificationCode(
            account_id=account.id,
            code=reset_token,
            purpose='RESET_PASSWORD',
            expires_at=expires_at
        )

        db.add(verification_code)
        db.commit()

        profile = db.query(UserProfile).filter(
            UserProfile.account_id == account.id).first()
        username = profile.full_name if profile and profile.full_name else account.username

        import asyncio
        try:
            asyncio.create_task(
                email_service.send_password_reset_email(
                    email=email,
                    reset_token=reset_token,
                    username=username
                )
            )
            logger.info(f"Password reset email scheduled for {email}")
        except Exception as e:
            logger.error(
                f"Failed to schedule password reset email to {email}: {str(e)}")
            pass

        return {"message": "Nếu email tồn tại, chúng tôi đã gửi liên kết đặt lại mật khẩu"}

    except Exception as e:
        db.rollback()
        logger.error(f"Forgot password error for {email}: {str(e)}")
        return {"message": "Nếu email tồn tại, chúng tôi đã gửi liên kết đặt lại mật khẩu"}


async def reset_password(reset_token: str, new_password: str):
    db = next(get_db())

    try:
        verification_code = db.query(VerificationCode).filter(
            VerificationCode.code == reset_token,
            VerificationCode.purpose == 'RESET_PASSWORD',
            VerificationCode.is_used == False,
            VerificationCode.expires_at > datetime.utcnow()
        ).first()

        if not verification_code:
            raise HTTPException(
                400, "Token đặt lại mật khẩu không hợp lệ hoặc đã hết hạn")

        account = db.query(Account).filter(
            Account.id == verification_code.account_id).first()
        if not account:
            raise HTTPException(400, "Tài khoản không tồn tại")

        if len(new_password) < 6:
            raise HTTPException(400, "Mật khẩu mới phải có ít nhất 6 ký tự")

        account.hashed_password = hash_password(new_password)
        account.updated_at = datetime.utcnow()
        verification_code.is_used = True

        db.commit()

        logger.info(f"Password reset successful for account: {account.email}")
        return {"message": "Đặt lại mật khẩu thành công"}

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Reset password error: {str(e)}")
        raise HTTPException(500, "Đặt lại mật khẩu thất bại")
