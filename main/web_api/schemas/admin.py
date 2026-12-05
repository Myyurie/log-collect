# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Administrator structures: create/update input, query output, log output."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from web_api.schemas.password_rules import MIN_PASSWORD_LEN, password_problem

ProjectRole = Literal["super", "viewer", "none"]


class AdminCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=MIN_PASSWORD_LEN, max_length=128)
    name: str | None = None
    email: EmailStr | None = None
    role: str = Field(default="viewer", pattern="^(super|viewer)$")
    project_roles: dict[str, ProjectRole] = Field(default_factory=dict)

    @field_validator("password")
    @classmethod
    def _check_strength(cls, value: str) -> str:
        problem = password_problem(value)
        if problem:
            raise ValueError(problem)
        return value


class AdminUpdate(BaseModel):
    """PATCH semantics: only submitted fields are updated."""

    name: str | None = None
    email: EmailStr | None = None
    role: str | None = Field(default=None, pattern="^(super|viewer)$")
    project_roles: dict[str, ProjectRole] | None = None
    enabled: bool | None = None
    password: str | None = Field(default=None, min_length=MIN_PASSWORD_LEN, max_length=128)

    @field_validator("password")
    @classmethod
    def _check_strength(cls, value: str | None) -> str | None:
        # Leaving it empty means the password is not changed; skip complexity validation
        if value:
            problem = password_problem(value)
            if problem:
                raise ValueError(problem)
        return value


class AdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    name: str | None
    email: str | None
    role: str | None
    project_roles: dict[str, str] = Field(default_factory=dict)  # resolved by admin_service
    enabled: int
    created_at: datetime | None = None
    last_login_at: datetime | None = None


class AdminLoginLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    admin_id: str | None
    success: int
    ip: str | None
    user_agent: str | None
    message: str | None
    created_at: datetime | None = None


class AdminOperationLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    admin_id: str
    username: str | None
    method: str | None
    path: str | None
    target: str | None
    detail: str | None
    ip: str | None
    success: int
    created_at: datetime | None = None
