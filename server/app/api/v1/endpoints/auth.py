from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import AuthResponse, LoginRequest
from app.schemas.user import UserCreate, UserPublic
from app.services.auth_service import (
    authenticate_user,
    issue_tokens,
    refresh_access_token,
    register_user,
    revoke_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    """Centralises cookie configuration so both login and register set identical options.
    httponly=True: JS cannot read the cookie.
    samesite='none' + secure=True in production: required for cross-domain cookies (e.g. Vercel frontend + backend on different subdomains).
    samesite='strict' in development: tighter but works fine on localhost."""
    settings = get_settings()
    samesite = "none" if settings.secure_cookies else "strict"
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        samesite=samesite,
        secure=settings.secure_cookies,
        max_age=settings.jwt_expire_minutes * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite=samesite,
        secure=settings.secure_cookies,
        max_age=settings.jwt_refresh_expire_days * 86400,
    )


def _clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    samesite = "none" if settings.secure_cookies else "strict"
    response.delete_cookie("access_token", samesite=samesite, secure=settings.secure_cookies, httponly=True)
    response.delete_cookie("refresh_token", samesite=samesite, secure=settings.secure_cookies, httponly=True)


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserCreate,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> AuthResponse:
    user = register_user(db, payload)
    access_token, refresh_token = issue_tokens(db, user)
    _set_auth_cookies(response, access_token, refresh_token)
    return AuthResponse(user=UserPublic.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> AuthResponse:
    user = authenticate_user(db, payload.email, payload.password)
    access_token, refresh_token = issue_tokens(db, user)
    _set_auth_cookies(response, access_token, refresh_token)
    return AuthResponse(user=UserPublic.model_validate(user))


@router.post("/refresh", status_code=status.HTTP_204_NO_CONTENT)
def refresh(
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    refresh_token: Annotated[str | None, Cookie()] = None,
) -> None:
    """Reads the refresh_token cookie (set automatically by the browser), validates it,
    and sets a new access_token cookie. The client never sees the token string."""
    if refresh_token is None:
        from fastapi import HTTPException
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="No refresh token cookie present.")

    settings = get_settings()
    samesite = "none" if settings.secure_cookies else "strict"
    new_access_token = refresh_access_token(db, refresh_token)
    response.set_cookie(
        key="access_token",
        value=new_access_token,
        httponly=True,
        samesite=samesite,
        secure=settings.secure_cookies,
        max_age=settings.jwt_expire_minutes * 60,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
    refresh_token: Annotated[str | None, Cookie()] = None,
) -> None:
    """Revokes the refresh token in the DB, then deletes both cookies.
    Even if the client ignores the cookie deletion, the revoked JTI prevents reuse."""
    if refresh_token:
        revoke_refresh_token(db, refresh_token)
    _clear_auth_cookies(response)


@router.get("/me", response_model=UserPublic)
def me(current_user: Annotated[User, Depends(get_current_user)]) -> UserPublic:
    return UserPublic.model_validate(current_user)
