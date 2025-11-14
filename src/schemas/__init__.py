from .account import AccountCreate, AccountUpdate, AccountResponse
from .user_profile import UserProfileCreate, UserProfileUpdate, UserProfileResponse
from .history import HistoryResponse
from .image_storage import ImageStorageResponse
from .model_registry import ModelRegistryCreate, ModelRegistryUpdate, ModelRegistryResponse
from .feedback import FeedbackCreate, FeedbackResponse
from .verification_code import VerificationCodeResponse
from .statistics_cache import StatisticsCacheResponse
from .species import SpeciesCreate, SpeciesResponse

from pydantic import BaseModel


class BaseSchema(BaseModel):
    model_config = {
        "from_attributes": True,
        "protected_namespaces": ()
    }
