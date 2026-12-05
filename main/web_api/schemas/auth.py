# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Authentication-related structures: login input, token output, first-time setup input."""

from pydantic import BaseModel, EmailStr, Field, field_validator

from web_api.schemas.password_rules import MIN_PASSWORD_LEN, password_problem


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class SetupRequest(BaseModel):
    """First-time super administrator setup: the email is the account."""

    email: EmailStr
    password: str = Field(min_length=MIN_PASSWORD_LEN, max_length=128)

    @field_validator("password")
    @classmethod
    def _check_strength(cls, value: str) -> str:
        problem = password_problem(value)
        if problem:
            raise ValueError(problem)
        return value


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=512)


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=MIN_PASSWORD_LEN, max_length=128)

    @field_validator("new_password")
    @classmethod
    def _check_strength(cls, value: str) -> str:
        problem = password_problem(value)
        if problem:
            raise ValueError(problem)
        return value


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # access token validity (seconds)
    refresh_expires_in: int  # refresh token validity (seconds)
