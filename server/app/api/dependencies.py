from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User, UserRole
from app.services.cache import CacheService
from app.services.user_service import get_user_by_id
from redis import Redis

redis_client: Redis | None = None


def set_redis_client(client: Redis | None) -> None:
    global redis_client
    redis_client = client


def get_cache_service() -> CacheService:
    return CacheService(redis_client)


def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    access_token: Annotated[str | None, Cookie()] = None,
) -> User:
    """Reads the access token from the httpOnly cookie set at login.
    Raises 401 if the cookie is missing, expired, or tampered with."""
    if access_token is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Authentication credentials were not provided.")

    try:
        payload = decode_access_token(access_token)
        user_id = int(payload["sub"])
    except Exception as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token.") from exc

    user = get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Authenticated user could not be found.")

    return user


def require_admin(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Admin access required.")
    return current_user
