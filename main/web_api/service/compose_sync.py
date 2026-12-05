# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""compose file sync: rewrite the app container's collection mounts based on the log paths of valid projects.

Conventions
-----------
- For each enabled (enabled=1) project with a non-empty root_path, add a
  bind mount under the app service: <root_path> -> <COLLECT_ROOT>/<project_id>:ro (read-only; the collection side should not write back to the host directory).
- Projects with an empty/blank root_path are skipped.
- Project creation, path editing, and deletion (soft delete) all trigger a rewrite.

Implementation notes
--------------------
- Use ruamel.yaml round-trip mode to preserve comments and the original structure in the file;
  plain yaml.safe_dump would clear all comments.
- **Must write in place** (open("w") to truncate then write). A single-file bind mount binds the inode;
  "write a temp file then os.replace" would swap the inode, the in-container mount point would immediately become invalid,
  and new content would never be read.
- Only replace entries mounted under <collect_root>/; other volumes are kept as-is.
- Sync failure does not affect project create/update/delete itself: the caller catches the exception and only logs it.
"""

import os
import threading

from ruamel.yaml import YAML

from core.config import settings
from utils.logger import get_logger

logger = get_logger("compose_sync")

_lock = threading.Lock()

# The collection root directory inside the app container (matches the in-container path at deployment)
_APP_COLLECT_ROOT = "/app/collection"


def _yaml() -> YAML:
    y = YAML()
    y.preserve_quotes = True
    y.indent(mapping=2, sequence=4, offset=2)
    # Long paths (e.g. "E:\Program Files (x86):/app/collection/<uuid>") wrap at 80 columns by default;
    # after folding the value is equivalent but poorly readable and hard to diff. Widen to disable wrapping.
    y.width = 4096
    return y


def _mount_target(project_id: str) -> str:
    return f"{_APP_COLLECT_ROOT}/{project_id}"


def _split_mount(entry) -> tuple[str, str] | None:
    """Short syntax "source:target[:mode]" -> (source, target); returns None for long syntax.

    Cannot simply split on ":": a Windows drive letter (E:\\path:/target) already contains a colon;
    splitting on colons would yield source="E", target="\\path", making later judgment inaccurate and preventing entry deduplication.
    """
    if not isinstance(entry, str):
        return None
    parts = entry.split(":")
    if len(parts) >= 2 and len(parts[0]) == 1 and parts[0].isalpha():
        parts = [parts[0] + ":" + parts[1], *parts[2:]]
    if len(parts) < 2:
        return None
    return parts[0], parts[1]


def _is_collect_mount(target: str) -> bool:
    return target == _APP_COLLECT_ROOT or target.startswith(_APP_COLLECT_ROOT + "/")


def build_mounts(projects) -> list[str]:
    """Generate collection mount entries from the project list. Sorted by project_id to ensure stable output."""
    mounts = []
    for project in sorted(projects, key=lambda p: p.id):
        if not project.enabled:
            continue
        # Container-type projects do not mount host directories
        if (project.source_type or "file") != "file":
            continue
        path = (project.root_path or "").strip()
        if not path:
            continue
        mounts.append(f"{path}:{_mount_target(project.id)}:ro")
    return mounts


def sync_compose(projects) -> bool:
    """Rewrite the app service's collection mounts to the mounts corresponding to the given project set.

    Returns True if the file was updated; False if unchanged or skipped.
    """
    path = settings.compose_path
    if not path:
        logger.debug("compose_path not configured, skip sync")
        return False

    with _lock:
        if not os.path.isfile(path):
            logger.warning("compose file not found: %s, skip sync", path)
            return False

        yaml = _yaml()
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.load(f)

        if not isinstance(data, dict):
            logger.warning("compose file is not a mapping: %s", path)
            return False

        app_service = (data.get("services") or {}).get("app")
        if app_service is None:
            logger.warning("compose file has no 'app' service: %s", path)
            return False

        old_volumes = app_service.get("volumes")
        if old_volumes is None:
            old_volumes = []
            app_service["volumes"] = old_volumes

        kept = []
        for entry in old_volumes:
            parsed = _split_mount(entry)
            if parsed is None or not _is_collect_mount(parsed[1]):
                kept.append(entry)

        new_volumes = kept + build_mounts(projects)

        if len(old_volumes) == len(new_volumes) and all(
            str(a) == str(b) for a, b in zip(old_volumes, new_volumes)
        ):
            logger.debug("compose mounts unchanged, skip write")
            return False

        app_service["volumes"] = new_volumes
        with open(path, "w", encoding="utf-8") as f:
            yaml.dump(data, f)

        logger.info("compose mounts updated: %s", path)
        return True
