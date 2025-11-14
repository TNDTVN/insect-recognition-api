# services/user_service.py
from ..core.database import get_db
from ..models.account import Account
from ..models.user_profile import UserProfile
from uuid import UUID


def get_current_user_with_profile(user_id: UUID):
    db = next(get_db())
    db_account = db.query(Account).filter(Account.id == user_id).first()
    if not db_account:
        return None

    db_profile = db.query(UserProfile).filter(
        UserProfile.account_id == user_id).first()

    # Xây dựng avatar_url
    avatar_url = None
    if db_profile and db_profile.avatar_url:
        if db_profile.avatar_url.startswith(('http://', 'https://')):
            avatar_url = db_profile.avatar_url
        else:
            avatar_url = f"http://127.0.0.1:8000{db_profile.avatar_url}"

    return {
        "id": db_account.id,
        "username": db_account.username,
        "email": db_account.email,
        "full_name": db_profile.full_name if db_profile else None,
        "avatar_url": avatar_url,
        "role": db_account.role,
        "is_active": db_account.is_active,
        "is_verified": db_account.is_verified
    }
