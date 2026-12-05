# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Request / response structures."""

import re
from typing import Any

from pydantic import BaseModel, Field, field_validator

_CONTAINER_ID_PATTERN = r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}$"
_PORT_SPEC_PATTERN = re.compile(r"^(\d{1,5})(?:/(tcp|udp))?$")


class ResponseModel(BaseModel):
    code: int = 0
    message: str = "ok"
    data: Any = None


class ContainerRunRequest(BaseModel):
    """A restricted subset of docker run: does not accept volumes / privileged / host network fields."""

    image: str = Field(min_length=1, max_length=255)
    name: str | None = Field(default=None, pattern=_CONTAINER_ID_PATTERN)
    command: list[str] = Field(default_factory=list, max_length=64)
    env: dict[str, str] = Field(default_factory=dict)
    ports: dict[str, int] = Field(default_factory=dict)

    @field_validator("command")
    @classmethod
    def _check_command(cls, value: list[str]) -> list[str]:
        if any(len(arg) > 1024 for arg in value):
            raise ValueError("Each command argument is at most 1024 characters")
        return value

    @field_validator("env")
    @classmethod
    def _check_env(cls, value: dict[str, str]) -> dict[str, str]:
        if len(value) > 64:
            raise ValueError("At most 64 environment variables")
        for key, val in value.items():
            if not key or len(key) > 128:
                raise ValueError(f"Invalid environment variable name: {key!r}")
            if len(val) > 4096:
                raise ValueError(f"Environment variable {key} exceeds 4096 characters")
        return value

    @field_validator("ports")
    @classmethod
    def _check_ports(cls, value: dict[str, int]) -> dict[str, int]:
        if len(value) > 16:
            raise ValueError("At most 16 port mappings")
        for spec, host_port in value.items():
            match = _PORT_SPEC_PATTERN.match(spec)
            if not match or not (1 <= int(match.group(1)) <= 65535):
                raise ValueError(f"Invalid container port: {spec!r}")
            if not host_port or not (1 <= host_port <= 65535):
                raise ValueError(f"Invalid host port: {host_port}")
        return value
