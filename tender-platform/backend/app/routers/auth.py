"""
Auth router — returns current user profile.
GET /api/v1/auth/me
"""
from fastapi import APIRouter, Depends
import structlog

from app.middleware.auth import get_current_user
from app.models.models import User
from app.schemas.schemas import UserOut

router = APIRouter()
log = structlog.get_logger()

@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    """Return the profile of the currently authenticated user."""
    return UserOut.model_validate(current_user)
