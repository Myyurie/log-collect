# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log classification structures: create/update input, query output.

Match semantics: match_pattern (regex) and keywords (keywords) — fill at least one.
- Only one filled: judge by the one that is filled
- Both filled: both must match (AND)
- Within keywords, keyword_mode decides: any=any one / all=all
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from i18n.catalog import translate
from i18n.context import current_locale

from consts.level_const import LEVEL_VALUES

Level = Literal["debug", "info", "warn", "error"]
KeywordMode = Literal["any", "all"]


class ClassificationCreate(BaseModel):
    project_id: str
    name: str = Field(min_length=1, max_length=64)
    category: str | None = Field(default=None, max_length=64)
    match_pattern: str | None = Field(default=None, max_length=512)
    keywords: str | None = Field(default=None, max_length=512)
    keyword_mode: KeywordMode = "any"
    level: Level = "info"
    priority: int = 0
    rule_id: str | None = None
    enabled: bool = True

    @model_validator(mode="after")
    def _check_matchers(self) -> "ClassificationCreate":
        if not (self.match_pattern or "").strip() and not (self.keywords or "").strip():
            raise ValueError(translate("error.validation.matcher_required", current_locale()))
        return self


class ClassificationUpdate(BaseModel):
    """PATCH semantics: only submitted fields are updated. project_id cannot be changed.

    The "fill at least one" validation is placed in the service layer: only the merged full row can be judged;
    looking at this submission alone cannot tell whether the other field already has a value.
    """

    name: str | None = Field(default=None, min_length=1, max_length=64)
    category: str | None = Field(default=None, max_length=64)
    match_pattern: str | None = Field(default=None, max_length=512)
    keywords: str | None = Field(default=None, max_length=512)
    keyword_mode: KeywordMode | None = None
    level: Level | None = None
    priority: int | None = None
    rule_id: str | None = None
    enabled: bool | None = None


class ClassificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    rule_id: str | None = None
    name: str
    category: str | None = None
    match_pattern: str | None = None
    keywords: str | None = None
    keyword_mode: str = "any"
    level: str
    level_value: int
    priority: int
    enabled: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
