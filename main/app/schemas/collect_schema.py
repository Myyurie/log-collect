# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Collection queue item: the file event pushed by the collection module to the processing channel."""

from typing import Literal

from pydantic import BaseModel

# Action type: change=create or modify, delete=delete
Action = Literal["change", "delete"]


class FileEvent(BaseModel):
    path: str  # full file path
    action: Action
