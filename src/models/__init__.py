from .account import Account
from .user_profile import UserProfile
from .history import History
from .image_storage import ImageStorage
from .model_registry import ModelRegistry
from .feedback import Feedback
from .verification_code import VerificationCode
from .statistics_cache import StatisticsCache

from pydantic import BaseModel


class BaseSchema(BaseModel):
    model_config = {
        "from_attributes": True,
        "protected_namespaces": ()
    }
