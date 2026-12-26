# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""AI-assisted business: paste log text and let the currently active large model infer how to fill the rule engine / which classifications to create.

Only performs "inference + validation", no persistence: the result is returned to the frontend for the user to confirm before saving.
"""

import json
import re
from datetime import datetime

from sqlalchemy.orm import Session

from core.database import SessionLocal
from core.config import settings
from core.llm import get_client
from core.llm.base import LLMError
from utils.logger import get_logger

from consts.level_const import DEFAULT_LEVEL, LEVEL_VALUES
from core.date_format_map import (
    COMMON_FORMATS,
    build_pattern,
    format_example,
    unsupported_directives,
)
from i18n.catalog import DEFAULT_LOCALE, translate
from i18n.context import current_locale
from i18n.prompts import get_prompt, render_prompt
from web_api.crud.llm_provider_crud import provider_crud
from web_api.schemas.ai import (
    ClassificationSuggestOut,
    FilenamePatternSuggestOut,
    RuleSuggestOut,
    SuggestedClassification,
)
from web_api.service import project_service, rule_engine_service
from web_api.utils.errors import WebAPIError

logger = get_logger("ai_service")

# The model sometimes wraps JSON in ```json or adds chatter around it; grab the first brace block as a fallback
_JSON_BLOCK = re.compile(r"\{.*\}", re.S)

# Human-readable "what" labels used when reporting an invalid regex; rendered per request locale.
def _what(key: str) -> str:
    return translate(key, current_locale())


def _chat(messages: list[dict], system: str) -> str:
    """Get the currently active provider and call the large model. Give an actionable hint when none is configured."""
    db = SessionLocal()
    try:
        provider = provider_crud.get_selected(db)
    finally:
        db.close()

    if provider is None:
        raise WebAPIError("error.ai.provider_missing")
    if not provider.selected_model:
        raise WebAPIError("error.ai.model_missing")

    try:
        return get_client(provider).chat(
            messages,
            system=system,
            max_tokens=settings.llm_max_tokens,
            timeout=settings.llm_request_timeout,
        )
    except LLMError as exc:
        logger.warning("AI call failed provider=%s: %s", provider.name, exc)
        raise WebAPIError("error.llm.api_call_failed", error=str(exc)) from exc


def _parse_json(content: str) -> dict:
    text = content.strip()
    if text.startswith("```"):
        # Strip the ```json / ``` fence
        text = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = _JSON_BLOCK.search(text)
        if not match:
            raise WebAPIError("error.llm.json_unparseable") from None
        try:
            return json.loads(match.group())
        except json.JSONDecodeError as e:
            raise WebAPIError("error.llm.json_unparseable") from e


def _check_regex(pattern: str, what: str) -> None:
    try:
        re.compile(pattern)
    except re.error as e:
        raise WebAPIError("error.llm.bad_regex", what=what, error=str(e)) from e


def _as_list(value) -> list[str]:
    """The AI may return a string/list/None; normalize into an empty-stripped string list."""
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    return [str(item).strip() for item in value if str(item).strip()]


def _validate(data: dict, log_text: str = "") -> RuleSuggestOut:
    """AI output cannot be fully trusted: normalize first, then validate regex and date formats; raise on failure to let the user retry.

    log_text is used to actually test whether a format can parse the time in the log—being strptime-valid is not enough;
    the AI may give an answer that is "a valid format but the log has no such form at all".
    """
    if not isinstance(data, dict):
        raise WebAPIError("error.llm.unexpected_structure", data=repr(data))

    has_date = data.get("has_date")
    has_date = (
        bool(has_date)
        if not isinstance(has_date, str)
        else has_date.lower() in ("true", "1", "yes")
    )

    # Compatible with three kinds of answers: date_formats only (old) / matched+custom only (new) / all three
    raw_all = _as_list(data.get("date_formats"))
    matched = _as_list(data.get("matched_formats"))
    custom = _as_list(data.get("custom_formats"))
    if not matched and not custom:
        # The model gave only date_formats: built-in formats go to matched, the rest count as custom
        matched = [f for f in raw_all if f in COMMON_FORMATS]
        custom = [f for f in raw_all if f not in COMMON_FORMATS]

    # Keep only built-in formats that actually exist in the system, preventing the model from fabricating ones
    matched = [f for f in matched if f in COMMON_FORMATS]

    valid_custom: list[str] = []
    rejected: list[str] = []
    for fmt in custom:
        if fmt in matched or fmt in valid_custom:
            continue
        missing = unsupported_directives(fmt)
        if missing:
            rejected.append(translate("ai.reject.unsupported_directive", current_locale(), fmt=fmt, directives=", ".join(missing)))
            continue
        if not format_example(fmt):
            rejected.append(translate("ai.reject.unparseable", current_locale(), fmt=fmt))
            continue
        if log_text and not _format_hits_sample(fmt, log_text):
            rejected.append(translate("ai.reject.no_sample_match", current_locale(), fmt=fmt))
            continue
        valid_custom.append(fmt)

    formats = matched + valid_custom

    normalized = {
        "has_date": has_date,
        "split_pattern": str(data.get("split_pattern") or "").strip(),
        "matched_formats": matched,
        "custom_formats": valid_custom,
        "date_formats": formats,
        "reason": str(data.get("reason") or "").strip(),
    }
    out = RuleSuggestOut(**normalized)

    if not out.split_pattern.strip():
        raise WebAPIError("error.llm.no_split_pattern")
    _check_regex(out.split_pattern, _what("what.split_pattern"))

    if out.has_date:
        if not out.date_formats:
            detail = (
                translate("error.llm.rejected_formats", current_locale(), formats="；".join(rejected))
                if rejected
                else ""
            )
            raise WebAPIError("error.llm.no_rule_fmt", detail=detail)
    else:
        out.matched_formats = []
        out.custom_formats = []
        out.date_formats = []

    return out


def _format_hits_sample(fmt: str, log_text: str) -> bool:
    """Actually test using the format's derived regex against the log sample; usable only if it matches and can parse a time."""
    pattern, _ = build_pattern([fmt])
    if not pattern:
        return False
    try:
        m = re.search(pattern, log_text)
    except re.error:
        return False
    if not m:
        return False
    try:
        datetime.strptime(m.group(1), fmt)
    except ValueError:
        return False
    return True


def suggest_rule(log_text: str) -> RuleSuggestOut:
    # Feed the system built-in formats together with a current-time example to the model, so it prioritizes ready-made ones
    now = datetime.now()
    nl = chr(10)
    format_lines = nl.join(
        f"   - {fmt} (e.g. {format_example(fmt, now)})" for fmt in COMMON_FORMATS
    )
    user_text = "Log sample:" + nl * 2 + log_text
    content = _chat(
        [{"role": "user", "content": user_text}],
        system=render_prompt("rule", formats=format_lines),
    )
    return _validate(_parse_json(content), log_text)


# ==================== Classification suggestions ====================

# Priority baseline for basic classifications: fallback by level, lower than refined classifications of the same level (see _validate_classifications)
BASE_PRIORITY = {"debug": 5, "info": 10, "warn": 30, "error": 50}
# Priority baseline for refined classifications: must be higher than basic classifications of the same level to win on the same log
REFINED_PRIORITY = {"debug": 20, "info": 40, "warn": 60, "error": 100}


def _rule_context(db: Session, project_id: str, rule: dict | None) -> str:
    """Render the project's rule engine config into context for the model, so classification suggestions fit the actual split method.

    rule is looked up and passed in by the caller: classification suggestion first validates whether the rule exists, avoiding duplicate queries.
    """
    project = project_service.get(db, project_id)
    unset = "not set"
    lines = [
        f"Project name: {project.name}",
        f"Log root path: {project.root_path or unset}",
    ]
    if rule:
        formats = ", ".join(rule.get("date_formats") or []) or "not set (all system default formats)"
        lines += [
            f"Log split regex: {rule.get('split_pattern') or unset}",
            f"Date formats: {formats}",
            f"Default level: {rule.get('default_level') or unset}",
        ]
    else:
        lines.append("Rule engine: not configured for this project")
    return "\n".join(lines)


def _validate_classifications(data: dict) -> ClassificationSuggestOut:
    """Validate candidate classifications one by one: the regex must compile, the level must be valid; drop invalid items and explain."""
    if not isinstance(data, dict):
        raise WebAPIError("error.llm.unexpected_structure", data=repr(data))

    raw_items = data.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        raise WebAPIError("error.llm.no_suggestions")

    items: list[SuggestedClassification] = []
    skipped: list[str] = []
    seen: set[str] = set()
    for index, raw in enumerate(raw_items, 1):
        if not isinstance(raw, dict):
            skipped.append(translate("ai.skip.not_object", current_locale(), index=index))
            continue
        name = str(raw.get("name") or "").strip()
        pattern = str(raw.get("match_pattern") or "").strip()
        keywords = str(raw.get("keywords") or "").strip()
        if not name:
            skipped.append(translate("ai.skip.no_name", current_locale(), index=index))
            continue
        if not pattern and not keywords:
            skipped.append(translate("ai.skip.no_matcher", current_locale(), name=name))
            continue
        if pattern:
            try:
                re.compile(pattern)
            except re.error as e:
                skipped.append(translate("ai.skip.bad_regex", current_locale(), name=name, error=str(e)))
                continue
        if name in seen:
            continue
        seen.add(name)

        level = str(raw.get("level") or "info").strip().lower()
        if level not in LEVEL_VALUES:
            level = DEFAULT_LEVEL
        kind = str(raw.get("kind") or "refined").strip().lower()
        if kind not in ("base", "refined"):
            kind = "refined"
        # Do not trust the number the model gives for priority: take a fixed value by "kind + level", ensuring
        # basic classifications are always lower than refined classifications of the same level, and refined ones do not conflict with each other
        priority = (BASE_PRIORITY if kind == "base" else REFINED_PRIORITY)[level]

        items.append(
            SuggestedClassification(
                kind=kind,
                name=name[:64],
                category=str(raw.get("category") or "").strip()[:64],
                match_pattern=pattern[:512],
                keywords=keywords[:512],
                level=level,
                priority=priority,
                reason=str(raw.get("reason") or "").strip(),
            )
        )

    if not items:
        raise WebAPIError("error.llm.suggestions_invalid", detail="；".join(skipped))

    # Sort: refined first (higher priority), basic last, consistent with the list page's priority descending order
    items.sort(key=lambda item: (item.kind == "base", -item.priority))
    reason = str(data.get("reason") or "").strip()
    if skipped:
        reason = translate("ai.reason.rejected_appended", current_locale(), reason=reason, detail="；".join(skipped)).strip()
    return ClassificationSuggestOut(items=items, reason=reason)


def suggest_classifications(
    db: Session, project_id: str, log_text: str, requirement: str = ""
) -> ClassificationSuggestOut:
    """Combine the project's rule engine config + log sample to produce a suggested list of classifications to create.

    Classifications match "already-split single logs", and the split method depends on the rule engine's split regex,
    so the rule engine must exist first with a configured split regex; otherwise the suggested regexes have nothing to match.
    `requirement` is an optional extra instruction appended to the prompt for the model.
    """
    rule = rule_engine_service.get_out_by_project(db, project_id)
    if rule is None:
        raise WebAPIError("error.llm.rule_engine_missing")
    if not (rule.get("split_pattern") or "").strip():
        raise WebAPIError("error.llm.split_pattern_missing")

    context = _rule_context(db, project_id, rule)
    content = _chat(
        [
            {
                "role": "user",
                "content": _classification_user_text(context, log_text, requirement),
            }
        ],
        system=get_prompt("classification"),
    )
    return _validate_classifications(_parse_json(content))


def _classification_user_text(context: str, log_text: str, requirement: str) -> str:
    """Build the classification user message; append the user's extra requirement when provided (English scaffolding)."""
    text = f"Project config:\n{context}\n\nLog sample:\n\n{log_text}"
    req = (requirement or "").strip()
    if req:
        text += f"\n\nAdditional requirements (follow these when designing the classifications):\n{req}"
    return text


# ==================== Filename match regex ====================

def suggest_filename_pattern(
    include_names: list[str], exclude_names: list[str]
) -> FilenamePatternSuggestOut:
    """Infer a filename match regex from samples.

    After generation the server itself backtests with re.search: missing a required sample raises to let the user retry;
    wrongly hitting an excluded sample only warns without blocking (excluded samples are "better not to match", not a hard constraint).
    """
    include = [n.strip() for n in include_names if n and n.strip()]
    exclude = [n.strip() for n in exclude_names if n and n.strip()]
    if not include:
        raise WebAPIError("error.llm.need_filename_sample")

    lines = ["File names that should match:"] + [f"- {n}" for n in include]
    exclude_suffix = "" if exclude else " (none)"
    lines += ["File names that should not match:" + exclude_suffix]
    lines += [f"- {n}" for n in exclude]

    content = _chat(
        [{"role": "user", "content": "\n".join(lines)}],
        system=get_prompt("filename"),
    )
    data = _parse_json(content)
    if not isinstance(data, dict):
        raise WebAPIError("error.llm.unexpected_structure", data=repr(data))

    pattern = str(data.get("pattern") or "").strip()
    if not pattern:
        raise WebAPIError("error.llm.no_pattern")
    _check_regex(pattern, _what("what.filename_pattern"))

    def hits(names: list[str]) -> list[str]:
        return [n for n in names if re.search(pattern, n)]

    matched = hits(include)
    missed = [n for n in include if n not in matched]
    if missed:
        raise WebAPIError("error.llm.pattern_missed", missed="、".join(missed))

    return FilenamePatternSuggestOut(
        pattern=pattern[:512],
        matched=matched,
        missed=[],
        excluded_hit=hits(exclude),
        reason=str(data.get("reason") or "").strip(),
    )
