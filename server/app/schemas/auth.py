from pydantic import BaseModel, EmailStr, Field

from app.schemas.user import UserPublic


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class AuthResponse(BaseModel):
    """Returned by login and register. Tokens are NOT in the body -
    they are set as httpOnly cookies by the server so JS cannot read them."""
    user: UserPublic
