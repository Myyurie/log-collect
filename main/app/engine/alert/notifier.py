# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification check thread: periodically checks enabled notification configs, decides whether to send, and dispatches.

Single round: list_enabled configs → for each bound project query error logs that reach the level within the time window
→ group by error_key → rate-limit check (only status='sent' counts) → send → persist terminal-state row.
"""

import threading
from datetime import datetime, timedelta

from consts.level_const import LEVEL_VALUES
from core.config import settings
from core.database import get_db
from i18n.catalog import translate
from app.crud import (
    log_record_crud,
    notification_channel_crud,
    notification_config_crud,
    notification_crud,
    project_crud,
)
from app.engine.alert import sender
from core.notify.base import NotificationMessage
from utils.logger import get_logger

logger = get_logger("alert.notifier")

# Max length of the notification sample content in the message
_SAMPLE_MAX_LEN = 200

# Level value -> name (used to reverse-look up the actual matched level from aggregate results)
_LEVEL_NAMES = {v: k for k, v in LEVEL_VALUES.items()}


def _t(key: str, **params) -> str:
    """Notification text by the configured notification locale (background thread has no request context)."""
    return translate(key, settings.notification_locale, **params)


class Notifier:
    """Alert notification check thread."""

    def __init__(self) -> None:
        self._stop_event: threading.Event | None = None
        self._thread: threading.Thread | None = None

    # ---------- Thread management ----------

    def start(self) -> None:
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="notifier")
        self._thread.start()
        logger.info("notifier thread started, poll=%ss", settings.notification_poll_interval)

    def stop(self) -> None:
        if self._stop_event is not None:
            self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=settings.notification_send_timeout + 5)
        logger.info("notifier thread stopped")

    def _loop(self) -> None:
        while not self._stop_event.is_set():  # type: ignore[union-attr]
            try:
                self._run_once()
            except Exception as exc:  # noqa: BLE001 a single round's failure does not affect subsequent rounds
                logger.exception("notification check error: %s", exc)
            self._stop_event.wait(settings.notification_poll_interval)  # type: ignore[union-attr]

    # ---------- Single-round check ----------

    def _run_once(self) -> None:
        with get_db() as db:
            configs = notification_config_crud.list_enabled(db)
            if not configs:
                return
            projects = project_crud.list_enabled(db)
            project_map = {p.id: p for p in projects}
            for config in configs:
                try:
                    self._check_config(db, config, project_map)
                except Exception as exc:  # noqa: BLE001 a single config's failure does not affect other configs
                    logger.exception(
                        "check config %s(%s) error: %s", config.name, config.id, exc
                    )

    def _check_config(self, db, config, project_map: dict) -> None:
        channel = notification_channel_crud.get_enabled(db, config.channel_id)
        if channel is None:
            logger.warning(
                "config %s(%s) channel %s disabled or missing, skip",
                config.name, config.id, config.channel_id,
            )
            return

        project_ids = [pid for pid in (config.project_ids or []) if pid in project_map]
        if not project_ids:
            return

        levels = [lv.lower() for lv in (config.levels or []) if lv and lv.strip()]
        if not levels:
            return
        interval = timedelta(minutes=config.interval_minutes or 30)
        now = datetime.now()
        window_start = now - interval

        rows = log_record_crud.group_error_keys(
            db, project_ids=project_ids, levels=levels, window_start=window_start
        )
        if not rows:
            return

        if config.dedup_by_error:
            self._notify_by_error(db, config, channel, project_map, rows, interval, now)
        else:
            self._notify_by_project(db, config, channel, project_map, rows, interval, now)

    # ---------- Branch one: dedupe by error, one message per error_key ----------

    def _notify_by_error(self, db, config, channel, project_map, rows, interval, now) -> None:
        for row in rows:
            last = notification_crud.get_last_sent_at(
                db,
                config_id=config.id,
                project_id=row.project_id,
                error_key=row.error_key,
                not_before=now - interval,
            )
            if last is not None:
                continue
            project = project_map.get(row.project_id)
            message = self._build_error_message(config, project, row)
            self._dispatch(db, config, channel, row.project_id, row.error_key, message, now)

    # ---------- Branch two: project-level rate limiting, one summary message per whole project ----------

    def _notify_by_project(self, db, config, channel, project_map, rows, interval, now) -> None:
        by_project: dict[str, list] = {}
        for row in rows:
            by_project.setdefault(row.project_id, []).append(row)

        for pid, project_rows in by_project.items():
            last = notification_crud.get_last_sent_at(
                db,
                config_id=config.id,
                project_id=pid,
                error_key="",
                not_before=now - interval,
            )
            if last is not None:
                continue
            project = project_map.get(pid)
            message = self._build_summary_message(config, project, project_rows)
            self._dispatch(db, config, channel, pid, "", message, now)

    # ---------- Message construction ----------

    def _build_error_message(self, config, project, row) -> NotificationMessage:
        project_name = project.name if project else row.project_id
        level_name = _LEVEL_NAMES.get(row.max_level_value, config.levels[0] if config.levels else "error")
        sample = (row.sample_content or "")[:_SAMPLE_MAX_LEN]
        content = "\n".join([
            _t("notif.project", name=project_name),
            _t("notif.level", level=level_name),
            _t("notif.window", minutes=config.interval_minutes),
            _t("notif.error_fingerprint", key=row.error_key),
            _t("notif.occurrences", count=row.cnt),
            _t("notif.sample", sample=sample),
        ])
        return NotificationMessage(
            title=_t("notif.title", app=settings.app_name, project=project_name),
            content=content,
            level=level_name,
            project_names=[project_name],
        )

    def _build_summary_message(self, config, project, rows) -> NotificationMessage:
        project_name = project.name if project else rows[0].project_id
        total = sum(r.cnt for r in rows)
        max_level_value = max(r.max_level_value for r in rows)
        level_name = _LEVEL_NAMES.get(max_level_value, config.levels[0] if config.levels else "error")
        shown = rows[: settings.notification_max_errors_per_message]
        lines = [
            _t("notif.summary_line", i=i, fp=r.error_key, count=r.cnt,
               sample=(r.sample_content or "")[:_SAMPLE_MAX_LEN])
            for i, r in enumerate(shown, start=1)
        ]
        if len(rows) > len(shown):
            lines.append(_t("notif.more_errors", count=len(rows) - len(shown)))
        content = "\n".join([
            _t("notif.project", name=project_name),
            _t("notif.level", level=level_name),
            _t("notif.window", minutes=config.interval_minutes),
            _t("notif.type_count", types=len(rows), total=total),
            *lines,
        ])
        return NotificationMessage(
            title=_t("notif.title", app=settings.app_name, project=project_name),
            content=content,
            level=level_name,
            project_names=[project_name],
        )

    # ---------- Send + persist ----------

    def _dispatch(self, db, config, channel, project_id, error_key, message, now) -> None:
        result = sender.send(channel, message)
        notification_crud.create(
            db,
            {
                "project_id": project_id,
                "channel_id": channel.id,
                "config_id": config.id,
                "error_key": error_key,
                "title": message.title,
                "content": message.content,
                "level": message.level,
                "status": "sent" if result.ok else "failed",
                "error": result.error,
                "created_at": now,
                "sent_at": now if result.ok else None,
            },
        )
        if result.ok:
            logger.info("notification sent: %s (project=%s)", message.title, project_id)
        else:
            logger.warning(
                "notification failed: %s (project=%s) error=%s",
                message.title, project_id, result.error,
            )
