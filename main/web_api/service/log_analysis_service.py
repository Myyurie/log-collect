# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log analysis report business: equidistant sampling -> AI extracts feature regexes -> full grouping -> AI root-cause analysis.

Flow (executed by a background thread; the frontend polls the report status):
1. Fetch all logs by filter conditions (log time ascending); the full set participates in grouping
2. Adaptive equidistant sampling of about 20 (head and tail always included), asking AI for "same-root-cause" regex features
3. Rescan all logs one by one with the feature regexes, grouping by "the set of features hit simultaneously"
4. Take one representative log per group, asking AI for a summary, cause, and solution

Filter conditions are persisted when the analysis is started; after a page refresh they are queried back by "current account + analyzing" and refilled.
"""

import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from consts.analysis_const import (
    ANALYSIS_STATUS_DONE,
    ANALYSIS_STATUS_FAILED,
    ANALYSIS_STATUS_RUNNING,
    GROUP_BATCH_SIZE,
    GROUP_BATCH_WORKERS,
    LOG_TEXT_LIMIT,
    MAX_ANALYSABLE_LOGS,
    MAX_GROUPS,
    SAMPLE_LIMIT,
)
from consts.level_const import LEVEL_VALUES
from i18n.catalog import DEFAULT_LOCALE, translate
from i18n.context import current_locale, set_locale
from i18n.prompts import get_prompt
from core.config import settings
from core.database import SessionLocal
from core.llm import get_client
from core.llm.base import LLMError
from models.admin import Admin
from models.log_analysis_report import LogAnalysisReport
from utils.logger import get_logger

from web_api.crud.admin_crud import admin_crud
from web_api.crud.llm_provider_crud import provider_crud
from web_api.crud.log_analysis_report_crud import report_crud
from web_api.crud.log_record_crud import list_records
from web_api.schemas.log_analysis import AnalysisStartRequest
from web_api.service import admin_service
from web_api.utils.errors import NotFoundError, WebAPIError

logger = get_logger("log_analysis_service")

# Interruption marker for running background tasks: report_id -> {"cancelled": bool}
_cancel_flags: dict[str, dict] = {}
_flags_lock = threading.Lock()

# If an analyzing record has had no progress update for longer than this, consider the process interrupted (no write-back after restart)
_STALE_AFTER = timedelta(minutes=30)


# ==================== Query helpers ====================


def _check_cancel(flag: dict) -> None:
    if flag.get("cancelled"):
        raise _Cancelled()


class _Cancelled(Exception):
    """Internal cancel signal, not persisted (cancellation is written as failed synchronously by the endpoint)."""


def _fetch_filtered(
    db: Session,
    admin: Admin,
    *,
    project_id: str,
    levels: list[str],
    keywords: list[str],
    start_time: datetime | None,
    end_time: datetime | None,
    limit: int,
) -> tuple[list, int]:
    """Fetch logs by filter conditions: returns (at most `limit` rows in reverse time order, total hits).

    The total hit count is used for the frontend hint "over the limit, only the first N are analyzed"; the returned row count is controlled by limit.
    """
    admin_service.ensure_project_readable(admin, project_id)
    visible = admin_service.visible_project_ids(db, admin)
    return list_records(
        db,
        project_ids=visible,
        project_id=project_id,
        levels=levels or None,
        keywords=keywords or None,
        start_time=start_time,
        end_time=end_time,
        skip=0,
        limit=limit,
    )


def _brief(row) -> dict:
    return {
        "id": row.id,
        "timestamp": row.timestamp,
        "level": row.level,
        "filename": row.filename,
        "project_id": row.project_id,
        # Preview is only a summary; the body is truncated
        "content": (row.content or "")[:500],
    }


def predict_total(
    db: Session, admin: Admin, req: AnalysisStartRequest
) -> dict:
    """Pre-submit prediction: how many logs match. When 0, the frontend intercepts directly without starting analysis."""
    _, total = _fetch_filtered(
        db,
        admin,
        project_id=req.project_id,
        levels=req.levels,
        keywords=req.keywords,
        start_time=req.start_time,
        end_time=req.end_time,
        limit=1,
    )
    return {"total": total}


def preview(
    db: Session, admin: Admin, req: AnalysisStartRequest, limit: int = 8
) -> dict:
    """Log preview for the folded tag at the top right of the page: take the latest few in reverse time order."""
    rows, total = _fetch_filtered(
        db,
        admin,
        project_id=req.project_id,
        levels=req.levels,
        keywords=req.keywords,
        start_time=req.start_time,
        end_time=req.end_time,
        limit=limit,
    )
    return {
        "total": total,
        "logs": [_brief(r) for r in rows],
        "max_analysable": MAX_ANALYSABLE_LOGS,
    }


# ==================== AI ====================


def _call_llm(client, messages: list[dict], system: str) -> str:
    try:
        reply = client.chat(
            messages,
            system=system,
            max_tokens=settings.llm_max_tokens,
            timeout=settings.llm_request_timeout,
        )
    except LLMError as exc:
        logger.warning("Analysis AI call failed: %s", exc)
        raise WebAPIError("error.llm.api_call_failed", error=str(exc)) from exc
    return reply


def _parse_json(content: str):
    text = (content or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"(\{.*\}|\[.*\])", text, re.S)
        if not match:
            raise WebAPIError("error.llm.json_unparseable") from None
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError as exc:
            raise WebAPIError("error.llm.json_unparseable") from exc


def _log_llm(tag: str, report_id: str, request_text: str, reply: str) -> None:
    """Fully record the request and response of the two AI inferences, untruncated, for post-hoc troubleshooting of feature/root-cause quality.

    Logged at DEBUG: verbose and only needed when diagnosing model output quality,
    so it stays silent under the default INFO level unless LOG_LEVEL=DEBUG.
    """
    logger.debug(
        "AI inference %s report=%s\n===== REQUEST =====\n%s\n===== RESPONSE =====\n%s",
        tag,
        report_id,
        request_text,
        reply,
    )


def _extract_value(compiled: re.Pattern, text: str, group: int) -> str:
    """Extract the feature value by capture group; returns an empty string if the regex misses or the capture group did not participate."""
    try:
        match = compiled.search(text)
    except (TypeError, ValueError):
        return ""
    if match is None:
        return ""
    try:
        value = match.group(group)
    except (IndexError, ValueError):  # group does not exist or text cannot be grouped
        return ""
    return (value or "").strip()


def _extract_features(client, samples: list[dict], report_id: str = "") -> list[dict]:
    request_text = "Log samples (JSON):\n" + json.dumps(samples, ensure_ascii=False)
    content = _call_llm(
        client,
        [{"role": "user", "content": request_text}],
        system=get_prompt("feature"),
    )
    _log_llm("feature extraction", report_id, request_text, content)
    data = _parse_json(content)

    raw_items = []
    if isinstance(data, dict):
        for key in ("features", "items", "patterns"):
            if isinstance(data.get(key), list):
                raw_items = data[key]
                break
    elif isinstance(data, list):
        raw_items = data

    features: list[dict] = []
    seen: set[tuple[str, int]] = set()
    for raw in raw_items:
        if not isinstance(raw, dict):
            continue
        pattern = str(raw.get("regex") or raw.get("pattern") or "").strip()
        if not pattern:
            continue
        try:
            compiled = re.compile(pattern, re.MULTILINE)
        except re.error:
            continue
        # order = capture group number: must exist, otherwise no feature value can be extracted
        try:
            group = int(raw.get("order") or 1)
        except (TypeError, ValueError):
            group = 1
        if group < 1 or group > compiled.groups:
            continue
        if (pattern, group) in seen:
            continue
        # At least one sample must yield a non-empty feature value, otherwise it is a useless feature
        if not any(_extract_value(compiled, s["text"], group) for s in samples):
            continue
        seen.add((pattern, group))
        features.append(
            {
                "name": str(raw.get("name") or pattern)[:64],
                "regex": pattern,
                "compiled": compiled,
                "group": group,
            }
        )
        if len(features) >= 8:
            break

    if not features:
        raise WebAPIError("error.llm.no_features")
    return features


# ==================== Sampling / grouping ====================


def _sample_equidistant(records: list) -> list[tuple[int, object]]:
    """Equidistant sampling, returning [(1-based index in the full set, log)]; records must be in ascending time order.

    Under the premise that "the first and last are always included", spread the samples evenly across the whole interval, with the step adapting to the total.
    Example: with 19 entries and 10 samples, positions are 1/3/5/.../19; with 19 entries and 19 samples, that is everything.
    """
    n = len(records)
    if n == 0:
        return []
    k = min(n, SAMPLE_LIMIT)
    if k == n:
        return [(i + 1, records[i]) for i in range(n)]
    # round(i*(n-1)/(k-1)): i=0 lands on the first, i=k-1 lands on the last, evenly in between
    positions = sorted({round(i * (n - 1) / (k - 1)) for i in range(k)})
    return [(p + 1, records[p]) for p in positions]


def _group_logs(records: list, features: list[dict]) -> list[dict]:
    """Group by "their respective feature values": extract a value per feature (empty string if missed); identical value tuples are one group.

    E.g. different IPs accessing the same path have the same path feature value and are grouped together.
    """
    groups: dict[tuple, dict] = {}
    for row in records:
        text = row.content or ""
        values = tuple(_extract_value(f["compiled"], text, f["group"]) for f in features)
        bucket = groups.get(values)
        if bucket is None:
            bucket = {"values": values, "members": []}
            groups[values] = bucket
        bucket["members"].append(row)

    result = list(groups.values())
    # Groups with more members are more likely the main problem; analyze them first
    result.sort(key=lambda g: len(g["members"]), reverse=True)
    return result[:MAX_GROUPS]


# ==================== Background task ====================


def _render_error(exc: WebAPIError) -> str:
    """Render the message key in the current context locale (the background thread has set_locale from the origin)."""
    if not exc.is_key:
        return exc.message
    try:
        from i18n import translate

        return translate(exc.message, current_locale(), **exc.params)
    except Exception:  # noqa: BLE001 rendering failed; fall back to the key name
        return exc.message


def _fail(db: Session, row: LogAnalysisReport, message: str) -> LogAnalysisReport:
    return report_crud.save(
        db,
        row,
        status=ANALYSIS_STATUS_FAILED,
        error_message=message[:2000],
        finished_at=datetime.now(),
    )


def _run(report_id: str, flag: dict) -> None:
    # The background thread has no request context: use the language recorded at start; AI prompts and report text all follow it
    locale = flag.get("locale") or DEFAULT_LOCALE
    set_locale(locale)
    db = SessionLocal()
    row: LogAnalysisReport | None = None
    try:
        row = report_crud.get(db, report_id)
        if row is None:
            return
        if flag.get("cancelled"):
            return
        admin = admin_crud.get(db, row.admin_id)
        if admin is None:
            _fail(db, row, translate("analysis.failed.admin_missing", current_locale()))
            return

        levels = [lv for lv in (row.levels or "").split(",") if lv in LEVEL_VALUES]
        keywords = [kw for kw in json.loads(row.keywords or "[]") if kw]
        # Take only the first MAX_ANALYSABLE_LOGS (in reverse time order); the excess does not participate in analysis
        records, total = _fetch_filtered(
            db,
            admin,
            project_id=row.project_id,
            levels=levels,
            keywords=keywords,
            start_time=row.start_time,
            end_time=row.end_time,
            limit=MAX_ANALYSABLE_LOGS,
        )
        _check_cancel(flag)
        if total == 0:
            _fail(db, row, translate("analysis.failed.no_logs", current_locale()))
            return
        # The query is in reverse time order and sampling is equidistant by time; unify to ascending here
        records = list(reversed(records))
        samples = _sample_equidistant(records)
        row = report_crud.save(
            db, row, total_logs=len(records), sampled_logs=len(samples)
        )
        _check_cancel(flag)

        provider = provider_crud.get_selected(db)
        if provider is None or not provider.selected_model:
            _fail(db, row, translate("analysis.failed.provider_invalid", current_locale()))
            return
        client = get_client(provider)

        feature_samples = [
            {
                "index": index,
                "text": (sample.content or "")[:LOG_TEXT_LIMIT],
            }
            for index, sample in samples
        ]
        features = _extract_features(client, feature_samples, report_id)
        _check_cancel(flag)

        # Grouping rescan uses the full text, unaffected by sample truncation
        groups = _group_logs(records, features)
        row = report_crud.save(db, row, group_count=len(groups))
        _check_cancel(flag)

        # Build a per-group spec first so batches can be processed concurrently
        specs = []
        for group_no, group in enumerate(groups, 1):
            hits = group["values"]
            feature_items = [
                {"name": f["name"], "value": value}
                for f, value in zip(features, hits)
                if value
            ]
            members = group["members"]
            representative = members[0]
            specs.append(
                {
                    "group_no": group_no,
                    "feature_text": feature_text_of(feature_items, locale),
                    "members": members,
                    "representative": representative,
                    "feature_items": feature_items,
                }
            )

        # Attribution in concurrent batches: each batch = one AI request over GROUP_BATCH_SIZE groups
        detail_by_no: dict[int, dict] = {}
        if specs:
            batches = [
                specs[i : i + GROUP_BATCH_SIZE]
                for i in range(0, len(specs), GROUP_BATCH_SIZE)
            ]
            with ThreadPoolExecutor(max_workers=GROUP_BATCH_WORKERS) as pool:
                futures = [
                    pool.submit(_analyze_groups_batch, client, batch, report_id, locale)
                    for batch in batches
                ]
                for future in as_completed(futures):
                    _check_cancel(flag)
                    detail_by_no.update(future.result())

        _check_cancel(flag)

        reports: list[dict] = []
        for spec in specs:
            group_no = spec["group_no"]
            feature_items = spec["feature_items"]
            members = spec["members"]
            representative = spec["representative"]
            detail = detail_by_no.get(group_no) or _fallback_detail(locale)
            # The summary is shown on the frontend as the first two lines of the group's representative log; the model no longer generates it
            reports.append(
                {
                    "group_no": group_no,
                    "features": feature_items,
                    "cause": detail["cause"],
                    "solution": detail["solution"],
                    "count": len(members),
                    "sample_log_id": representative.id,
                    "sample_content": (representative.content or "")[:SAMPLE_CONTENT_LIMIT],
                    "sample_level": representative.level,
                    "sample_timestamp": representative.timestamp,
                    # The prompt to copy to an AI tool is assembled by the backend; the frontend only copies it
                    "agent_prompt": _agent_prompt(
                        row=row,
                        group_no=group_no,
                        members=members,
                        representative=representative,
                        cause=detail["cause"],
                        solution=detail["solution"],
                        locale=locale,
                    ),
                }
            )

        _check_cancel(flag)
        report_crud.save(
            db,
            row,
            status=ANALYSIS_STATUS_DONE,
            report_json=json.dumps(reports, ensure_ascii=False, default=str),
            group_count=len(reports),
            error_message=None,
            finished_at=datetime.now(),
        )
        logger.info(
            "Log analysis done report=%s logs=%d groups=%d", report_id, len(records), len(reports)
        )
    except _Cancelled:
        logger.info("Log analysis cancelled report=%s", report_id)
    except WebAPIError as exc:
        if row is not None:
            _fail(db, row, _render_error(exc))
    except Exception as exc:  # noqa: BLE001 a background task must not raise exceptions to any request
        logger.exception("Log analysis error report=%s: %s", report_id, exc)
        if row is not None:
            _fail(db, row, translate("analysis.failed.exception", current_locale()))
    finally:
        db.close()
        with _flags_lock:
            if _cancel_flags.get(report_id) is flag:
                _cancel_flags.pop(report_id, None)


SAMPLE_CONTENT_LIMIT = 600
# In the prompt copied to the AI tool, the full length of the log body retained
AGENT_PROMPT_LOG_LIMIT = 4000


def _agent_prompt(
    *,
    row: LogAnalysisReport,
    group_no: int,
    members: list,
    representative,
    cause: str,
    solution: str,
    locale: str = DEFAULT_LOCALE,
) -> str:
    """Assemble the "copy to Agent" prompt: require directly modifying code and executing, with the raw log and the solution.

    The text comes from i18n.prompts, selected by the browser language at request time.
    """
    start = row.start_time.strftime("%Y-%m-%d %H:%M:%S") if row.start_time else "—"
    end = row.end_time.strftime("%Y-%m-%d %H:%M:%S") if row.end_time else "—"
    log_text = (representative.content or "")[:AGENT_PROMPT_LOG_LIMIT]
    empty = translate("ai.empty.none", locale)
    return get_prompt("agent", locale).format(
        group_no=group_no,
        count=len(members),
        start=start,
        end=end,
        log_text=log_text,
        cause=cause or empty,
    )


def feature_text_of(feature_items: list[dict], locale: str = DEFAULT_LOCALE) -> str:
    """Assemble the feature list into readable text fed to the model."""
    empty = "No feature value extracted"
    if not feature_items:
        return empty
    return "; ".join(
        f"{item['name']}: {item['value']}"
        for item in feature_items
        if item.get("value")
    ) or empty


def _fallback_detail(locale: str | None = None) -> dict:
    """Attribution unavailable for a group (batch timed out / parse failed) -> show a retry hint, don't fail the report."""
    return {"cause": translate("analysis.failed.group_attribution_failed", locale or current_locale()), "solution": ""}


def _group_block(spec: dict) -> str:
    """Render one group's spec as part of the batched user message."""
    return (
        f"### group_no {spec['group_no']}\n"
        f"Common feature: {spec['feature_text']}\n"
        f"Logs in this group: {len(spec['members'])}\n"
        f"Representative log:\n{(spec['representative'].content or '')[:LOG_TEXT_LIMIT]}"
    )


def _analyze_groups_batch(
    client, batch: list[dict], report_id: str = "", locale: str | None = None
) -> dict[int, dict]:
    """Send one AI request covering a batch of groups; return {group_no: {cause, solution}}.

    locale is passed explicitly because contextvars do not propagate into executor threads.
    A batch failure (timeout / parse error) is contained here: every group in the batch falls back to a
    retry hint, so one slow batch never fails the whole report.
    """
    request_text = "\n\n".join(_group_block(spec) for spec in batch)
    group_nos = [spec["group_no"] for spec in batch]
    try:
        detail = _call_llm(
            client,
            [{"role": "user", "content": request_text}],
            system=get_prompt("detail_batch", locale),
        )
        _log_llm(f"attribution analysis groups {group_nos}", report_id, request_text, detail)
        data = _parse_json(detail)
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            raise WebAPIError("error.llm.bad_analysis")
    except Exception as exc:  # noqa: BLE001 one batch failing must not fail the report
        logger.warning("attribution batch failed groups=%s: %s", group_nos, exc)
        return {no: _fallback_detail(locale) for no in group_nos}

    wanted = set(group_nos)
    out: dict[int, dict] = {}
    for item in data["items"]:
        if not isinstance(item, dict):
            continue
        try:
            no = int(item.get("group_no"))
        except (TypeError, ValueError):
            continue
        if no not in wanted or no in out:
            continue
        out[no] = {
            "cause": str(item.get("cause") or "").strip()[:8000],
            "solution": str(item.get("solution") or "").strip()[:8000],
        }
    # Any group the model forgot -> retry hint (keep the report usable)
    for no in group_nos:
        out.setdefault(no, _fallback_detail(locale))
    return out


# ==================== Public business ====================


def _filters(req: AnalysisStartRequest) -> dict:
    return {
        "project_id": req.project_id,
        "start_time": req.start_time,
        "end_time": req.end_time,
        "levels": ",".join(req.levels),
        "keywords": json.dumps(req.keywords, ensure_ascii=False),
    }


def _reset_progress() -> dict:
    return {
        "status": ANALYSIS_STATUS_RUNNING,
        "error_message": None,
        "total_logs": 0,
        "sampled_logs": 0,
        "group_count": 0,
        "report_json": None,
        "finished_at": None,
    }


def _selected_provider(db: Session):
    """The currently active model provider; returns (provider, reason unavailable). The reason is a message key; the frontend recognizes it and guides to configuration."""
    provider = provider_crud.get_selected(db)
    if provider is None:
        return None, "error.ai.provider_missing"
    if not provider.selected_model:
        return None, "error.ai.model_missing"
    return provider, ""


def start_analysis(db: Session, admin: Admin, req: AnalysisStartRequest) -> dict:
    """Start analysis. When an analyzing record already exists, reuse the same row: overwrite the filter conditions and restart the task.

    This way "refill as-is after page refresh" only needs to query the current account's analyzing row.
    """
    admin_service.ensure_project_readable(admin, req.project_id)

    # Without a usable AI provider, do not persist or start a thread; give an actionable hint directly
    _, reason = _selected_provider(db)
    if reason:
        raise WebAPIError(reason)

    existing = report_crud.find_running(db, admin.id)
    if existing is not None:
        # First cancel the old task still hanging, preventing it from continuing to write back old results
        with _flags_lock:
            old_flag = _cancel_flags.get(existing.id)
            if old_flag is not None:
                old_flag["cancelled"] = True
        row = report_crud.save(db, existing, **_filters(req), **_reset_progress())
    else:
        row = report_crud.create(
            db,
            {"admin_id": admin.id, **_filters(req), **_reset_progress()},
        )

    flag = {"cancelled": False, "locale": current_locale()}
    with _flags_lock:
        _cancel_flags[row.id] = flag

    thread = threading.Thread(
        target=_run,
        args=(row.id, flag),
        name=f"log-analysis-{row.id[:8]}",
        daemon=True,
    )
    thread.start()
    return to_out(row)


def _admin_names(db: Session, rows: list[LogAnalysisReport]) -> dict[str, str]:
    """Report id -> creator nickname. Fetch per deduplicated administrator (at most limit distinct people per page)."""
    cache: dict[str, str] = {}
    result: dict[str, str] = {}
    for row in rows:
        admin_id = row.admin_id
        if not admin_id:
            continue
        if admin_id not in cache:
            creator = admin_crud.get(db, admin_id)
            cache[admin_id] = (
                (creator.name or creator.username or admin_id) if creator else admin_id
            )
        result[row.id] = cache[admin_id]
    return result


def list_reports(
    db: Session, admin: Admin, *, skip: int = 0, limit: int = 20, mine: bool = False
) -> tuple[list[dict], int]:
    """Visible historical reports: those created by oneself + those whose project is within the current administrator's visible range (same as project permission).

    mine=True returns only those created by oneself, used by the page to initialize and refill "my analyses".
    """
    visible = admin_service.visible_project_ids(db, admin)
    rows, total = report_crud.list_visible(
        db,
        admin_id=admin.id,
        project_ids=visible,
        skip=skip,
        limit=limit,
        mine=mine,
    )
    names = _admin_names(db, rows)
    return [
        to_out(_reap_stale(db, r), creator_name=names.get(r.id)) for r in rows
    ], total


def _ensure_report_readable(db: Session, admin: Admin, report_id: str) -> LogAnalysisReport:
    """Report readability: created by oneself, or the project is visible to this administrator; otherwise 404."""
    row = report_crud.get(db, report_id)
    if row is None:
        raise NotFoundError("error.not_found.resource")
    if row.admin_id != admin.id:
        admin_service.ensure_project_readable(admin, row.project_id)
    return _reap_stale(db, row)


def get_report(db: Session, admin: Admin, report_id: str) -> dict:
    row = _ensure_report_readable(db, admin, report_id)
    names = _admin_names(db, [row])
    return to_out(row, creator_name=names.get(row.id))


def _reap_stale(db: Session, row: LogAnalysisReport) -> LogAnalysisReport:
    """After a process restart the background thread is dead; analyzing records will no longer be written back. Mark as failed once over the threshold."""
    if row.status != ANALYSIS_STATUS_RUNNING or row.updated_at is None:
        return row
    if datetime.now() - row.updated_at < _STALE_AFTER:
        return row
    with _flags_lock:
        flag = _cancel_flags.get(row.id)
        if flag is not None:
            flag["cancelled"] = True
    return report_crud.save(
        db,
        row,
        status=ANALYSIS_STATUS_FAILED,
        error_message=translate("analysis.failed.interrupted", current_locale()),
        finished_at=datetime.now(),
    )


def cancel_report(db: Session, admin: Admin, report_id: str) -> dict:
    row = report_crud.get(db, report_id)
    if row is None:
        raise NotFoundError("error.not_found.resource")
    # The creator can cancel; others' reports require write permission on the project (to prevent bystanders from interrupting others' analyses)
    if row.admin_id != admin.id:
        if not admin_service.can_write_project(admin, row.project_id):
            raise NotFoundError("error.not_found.resource")
    if row.status == ANALYSIS_STATUS_RUNNING:
        with _flags_lock:
            flag = _cancel_flags.get(report_id)
            if flag is not None:
                flag["cancelled"] = True
        row = report_crud.save(
            db,
            row,
            status=ANALYSIS_STATUS_FAILED,
            error_message=translate("analysis.failed.cancelled", current_locale()),
            finished_at=datetime.now(),
        )
    return to_out(row)


def _backfill_agent_prompts(row: LogAnalysisReport, groups: list[dict]) -> list[dict]:
    """Old reports do not store agent_prompt: assemble one on the fly from the stored representative log summary and conclusions.

    The language takes the current request context, ensuring it matches the language the user reads the report in.
    """
    locale = current_locale()
    empty = translate("ai.empty.none", locale)
    start = row.start_time.strftime("%Y-%m-%d %H:%M:%S") if row.start_time else "—"
    end = row.end_time.strftime("%Y-%m-%d %H:%M:%S") if row.end_time else "—"
    for group in groups:
        if group.get("agent_prompt"):
            continue
        group["agent_prompt"] = get_prompt("agent", locale).format(
            group_no=group.get("group_no") or 0,
            count=group.get("count") or 0,
            start=start,
            end=end,
            log_text=(group.get("sample_content") or "")[:AGENT_PROMPT_LOG_LIMIT],
            cause=group.get("cause") or empty,
        )
    return groups


def to_out(row: LogAnalysisReport, creator_name: str | None = None) -> dict:
    groups = []
    if row.report_json:
        try:
            groups = json.loads(row.report_json)
        except json.JSONDecodeError:
            groups = []
    if isinstance(groups, list):
        groups = _backfill_agent_prompts(row, groups)
    try:
        keywords = json.loads(row.keywords or "[]")
    except json.JSONDecodeError:
        keywords = []
    return {
        "id": row.id,
        "project_id": row.project_id,
        "admin_id": row.admin_id,
        "creator_name": creator_name or "",
        "start_time": row.start_time,
        "end_time": row.end_time,
        "levels": [lv for lv in (row.levels or "").split(",") if lv],
        "keywords": keywords if isinstance(keywords, list) else [],
        "status": row.status or ANALYSIS_STATUS_RUNNING,
        "error_message": row.error_message,
        "total_logs": row.total_logs or 0,
        "sampled_logs": row.sampled_logs or 0,
        "group_count": row.group_count or 0,
        "groups": groups,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
        "finished_at": row.finished_at,
    }
