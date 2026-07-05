"""
Routes package initialization
"""
from .auth import router as auth_router
from .books import router as books_router
from .reviews import router as reviews_router
from .recommendations import router as recommendations_router
from .ai import router as ai_router

__all__ = [
    "auth_router",
    "books_router",
    "reviews_router",
    "recommendations_router",
    "ai_router"
]


