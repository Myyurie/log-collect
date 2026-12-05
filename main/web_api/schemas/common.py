# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Common response structures and pagination parameters."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ResponseModel(BaseModel):
    """Unified response wrapper."""

    code: int = 0
    message: str = "ok"
    data: Any = None


class PageData(BaseModel, Generic[T]):
    """Paginated data body."""

    items: list[T]
    total: int
    skip: int
    limit: int


class PageParams(BaseModel):
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=20, ge=1, le=100)
