import logging

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)
from app.models.token import RefreshToken
from app.models.user import User, UserRole
from app.schemas.user import UserCreate
from app.services.user_service import create_user, get_user_by_email, get_user_by_id

logger = logging.getLogger("primetrade")


def register_user(db: Session, payload: UserCreate) -> User:
    existing_user = get_user_by_email(db, payload.email)
    if existing_user:
        raise AppError(status.HTTP_409_CONFLICT, "A user with that email already exists.")

    return create_user(
        db,
        name=payload.name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=UserRole.USER,
    )


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = get_user_by_email(db, email)
    if user is None or not verify_password(password, user.hashed_password):
        logger.warning("auth_failed", extra={"extra_data": {"email": email}})
        raise AppError(status.HTTP_401_UNAUTHORIZED, "Invalid email or password.")
    return user


def issue_tokens(db: Session, user: User) -> tuple[str, str]:
    """Creates an access + refresh token pair and persists the refresh token JTI.
    Returns (access_token, refresh_token) strings to be set as httpOnly cookies
    by the endpoint layer - services don't touch HTTP concerns directly."""
    access_token = create_access_token(str(user.id), user.role.value)
    refresh_token_str, jti, expires_at = create_refresh_token(str(user.id), user.role.value)

    db.add(RefreshToken(jti=jti, user_id=user.id, expires_at=expires_at))
    db.commit()

    return access_token, refresh_token_str


def refresh_access_token(db: Session, refresh_token_str: str) -> str:
    """Validates the refresh token cookie, checks the JTI is not revoked,
    and returns a new access token string to be set as a cookie."""
    try:
        payload = decode_refresh_token(refresh_token_str)
    except Exception:
        raise AppError(status.HTTP_401_UNAUTHORIZED, "Invalid or expired refresh token.")

    jti = payload.get("jti")
    user_id = int(payload["sub"])

    db_token = db.scalar(select(RefreshToken).where(RefreshToken.jti == jti))
    if db_token is None or db_token.revoked:
        raise AppError(status.HTTP_401_UNAUTHORIZED, "Refresh token has been revoked.")

    user = get_user_by_id(db, user_id)
    if user is None:
        raise AppError(status.HTTP_401_UNAUTHORIZED, "User no longer exists.")

    return create_access_token(str(user.id), user.role.value)


def revoke_refresh_token(db: Session, refresh_token_str: str) -> None:
    """Marks the refresh token JTI as revoked. Silent on failure so
    a missing or already-expired cookie doesn't break the logout flow."""
    try:
        payload = decode_refresh_token(refresh_token_str)
    except Exception:
        return

    jti = payload.get("jti")
    db_token = db.scalar(select(RefreshToken).where(RefreshToken.jti == jti))
    if db_token and not db_token.revoked:
        db_token.revoked = True
        db.commit()
