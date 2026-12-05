# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Docker management structures."""

from pydantic import BaseModel, Field


class DockerRunRequest(BaseModel):
    image: str = Field(min_length=1, max_length=255)
    name: str | None = Field(default=None, max_length=128)
    command: list[str] = Field(default_factory=list, max_length=64)
    env: dict[str, str] = Field(default_factory=dict)
    ports: dict[str, int] = Field(default_factory=dict)
