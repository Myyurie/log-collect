# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""AI-assisted structures: paste log text and let the large model infer how to fill the rule engine / which classifications to create."""

from typing import Literal

from pydantic import BaseModel, Field


class RuleSuggestRequest(BaseModel):
    """Log sample. A section at the beginning of the log is enough to infer the split method; length is limited to avoid wasting tokens."""

    log_text: str = Field(min_length=1, max_length=20000)


class RuleSuggestOut(BaseModel):
    """AI inference result; fields correspond one-to-one with the rule engine options on the project edit page.

    - matched_formats: those AI selected from the system built-in formats (only a subset of COMMON_FORMATS)
    - custom_formats: formats AI wrote itself when the built-in ones do not cover the case
    - date_formats: the final result after merging the two, used directly by the frontend
    If there is no date in the log, has_date=False and all three arrays are empty.
    """

    has_date: bool = False
    split_pattern: str = ""
    matched_formats: list[str] = Field(default_factory=list)
    custom_formats: list[str] = Field(default_factory=list)
    # Merged result (filled by service layer); frontend uses only this
    date_formats: list[str] = Field(default_factory=list)
    reason: str = ""


# ---------- Classification suggestions ----------


class ClassificationSuggestRequest(BaseModel):
    """Log sample + target project (+ optional extra requirement). The project determines which rule engine configuration to use as context."""

    project_id: str = Field(min_length=1)
    log_text: str = Field(min_length=1, max_length=20000)
    # Optional extra instruction appended to the prompt (e.g. "focus on auth errors only")
    requirement: str = Field(default="", max_length=2000)


class SuggestedClassification(BaseModel):
    """One candidate classification; fields correspond one-to-one with the classification edit form, created one by one by the frontend after user confirmation.

    kind: base=basic classification based on level fallback (lower priority), refined=refined classification subdivided by specific problem.
    """

    kind: Literal["base", "refined"] = "refined"
    name: str
    category: str = ""
    match_pattern: str = ""
    keywords: str = ""
    keyword_mode: Literal["any", "all"] = "any"
    level: Literal["debug", "info", "warn", "error"] = "info"
    priority: int = 0
    reason: str = ""


class ClassificationSuggestOut(BaseModel):
    items: list[SuggestedClassification] = Field(default_factory=list)
    reason: str = ""


# ---------- Filename match regex ----------


class FilenamePatternSuggestRequest(BaseModel):
    """Infer a filename match regex from samples. Provide at least one filename to match; the rest are distractor samples."""

    include_names: list[str] = Field(min_length=1, max_length=50)
    exclude_names: list[str] = Field(default_factory=list, max_length=50)


class FilenamePatternSuggestOut(BaseModel):
    pattern: str
    # The following three items are measured server-side via re.search, not self-reported by the model
    matched: list[str] = Field(default_factory=list)  # hit samples from "want to match"
    missed: list[str] = Field(default_factory=list)  # missed samples from "want to match"
    excluded_hit: list[str] = Field(default_factory=list)  # wrongly hit samples from "do not want to match"
    reason: str = ""
