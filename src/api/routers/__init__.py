# api/routers/__init__.py
from .auth import router as auth_router
from .user import router as user_router
from .detection import router as detection_router
from .species import router as species_router
from .statistics import router as statistics_router
from .history import router as history_router
from .feedback import router as feedback_router

__all__ = [
    "auth_router",
    "user_router",
    "detection_router",
    "species_router",
    "statistics_router",
    "history_router",
    "feedback_router"
]
