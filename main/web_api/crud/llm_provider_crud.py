# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""LLM provider CRUD.

The llm_provider table is ReplacingMergeTree (order_by=[id]):
reads include FINAL dedupe (automatic in base class); version cannot be UPDATEd,
all changes go through _insert_new_version: keep the original id, version increments, insert a new row with all fields.
"""

import json
from datetime import datetime

from sqlalchemy.orm import Session

from core import llm_crypto
from models.llm_provider import LLMProvider
from utils.common import next_version

from web_api.crud.base import CRUDBase

# UInt8 columns must store 0/1, a bool cannot be inserted directly
_BOOL_FIELDS = ("selected", "enabled")


class LLMProviderCRUD(CRUDBase[LLMProvider]):
    keyword_fields = ("name", "api_format")

    def _insert_new_version(
        self, db: Session, obj: LLMProvider, **changes
    ) -> LLMProvider:
        """Insert a new version based on the existing row: id unchanged, version increments, unchanged fields carried over as-is."""
        for field in _BOOL_FIELDS:
            if field in changes and changes[field] is not None:
                changes[field] = 1 if changes[field] else 0
        fields = {
            "id": obj.id,
            "name": obj.name,
            "base_url": obj.base_url,
            "api_format": obj.api_format,
            "api_key": obj.api_key,
            "model_list": obj.model_list,
            "selected_model": obj.selected_model,
            "selected": obj.selected,
            "enabled": obj.enabled,
            "created_at": obj.created_at,
            "version": next_version(obj.version),
        }
        fields.update(changes)
        new_obj = LLMProvider(updated_at=datetime.now(), **fields)
        if obj in db:
            db.expunge(obj)
        db.add(new_obj)
        db.commit()
        return new_obj

    def create(self, db: Session, obj_in: dict) -> LLMProvider:
        """Override base class: convert UInt8 column bools to 0/1, model_list to JSON, encrypt api_key."""
        data = dict(obj_in)
        if isinstance(data.get("model_list"), list):
            data["model_list"] = json.dumps(data["model_list"], ensure_ascii=False)
        if data.get("api_key"):
            data["api_key"] = llm_crypto.encrypt(data["api_key"])
        for field in _BOOL_FIELDS:
            if data.get(field) is not None:
                data[field] = 1 if data[field] else 0
        data.setdefault("enabled", 1)
        data.setdefault("selected", 0)
        return super().create(db, data)

    def update(
        self, db: Session, obj: LLMProvider, obj_in: dict
    ) -> LLMProvider:
        """Override base class: change to inserting a new version row (normalize bool / model_list / api_key first)."""
        data = dict(obj_in)
        if isinstance(data.get("model_list"), list):
            data["model_list"] = json.dumps(data["model_list"], ensure_ascii=False)
        if data.get("api_key"):
            data["api_key"] = llm_crypto.encrypt(data["api_key"])
        return self._insert_new_version(db, obj, **data)

    def set_enabled(
        self, db: Session, obj: LLMProvider, enabled: bool
    ) -> LLMProvider:
        """Soft delete / restore: only flip enabled, the row is retained."""
        return self._insert_new_version(db, obj, enabled=1 if enabled else 0)

    def set_selected(
        self, db: Session, obj: LLMProvider, selected: bool
    ) -> LLMProvider:
        """Switch the "active" state: when enabling, set selected=0 on all other enabled providers as well.

        ReplacingMergeTree has no UPDATE, so displaced rows must also be inserted as new versions,
        otherwise rows with old selected=1 only yield after the background merge, during which two active providers would appear.
        """
        if selected:
            rows, _ = self.list(db, enabled=1, selected=1, skip=0, limit=10000)
            for row in rows:
                if row.id != obj.id:
                    self._insert_new_version(db, row, selected=0)
        return self._insert_new_version(db, obj, selected=1 if selected else 0)

    def get_selected(self, db: Session) -> LLMProvider | None:
        """The currently active (selected=1 and not deleted) provider, used by AI analysis callers.

        The returned api_key has been decrypted to plaintext: callers (core/llm/client) use it directly as the key,
        without each adapter needing to care about storage details.
        """
        rows, _ = self.list(db, enabled=1, selected=1, skip=0, limit=2)
        if not rows:
            return None
        return _decrypted_copy(rows[0])

    def exists_by_name(self, db: Session, name: str, exclude_id: str | None = None) -> bool:
        """Whether the name is already taken by an enabled provider (exclude self when editing)."""
        rows, _ = self.list(db, name=name, enabled=1, skip=0, limit=2)
        return any(row.id != exclude_id for row in rows)


def migrate_plaintext_keys(db: Session) -> int:
    """Encrypt legacy plaintext api_keys in the DB in place, returning the number migrated.

    Early versions stored api_key in plaintext. After upgrade the read path still supports plaintext (decrypt returns as-is),
    but the storage layer should converge on one form, otherwise the old risk of "the whole DB visible when the key leaks" persists.
    Idempotent: rows already in ciphertext are skipped; repeated calls do not produce new version rows.
    """
    from core import llm_crypto

    rows, _ = LLMProviderCRUD(LLMProvider).list(
        db, skip=0, limit=100000, enabled=None
    )
    migrated = 0
    for row in rows:
        raw = row.api_key or ""
        if not raw or llm_crypto.is_encrypted(raw):
            continue
        # update encrypts internally and inserts a new version row
        LLMProviderCRUD(LLMProvider).update(db, row, {"api_key": raw})
        migrated += 1
    return migrated


def _decrypted_copy(obj: LLMProvider) -> LLMProvider:
    """Return a shallow copy with api_key decrypted.

    On decryption failure (key file lost/replaced), do not raise: set api_key to empty;
    callers receiving an empty string will get an "unconfigured"-type error, which is more diagnosable than a 500 on the whole list page.
    """
    try:
        plain = llm_crypto.decrypt(obj.api_key or "")
    except ValueError:
        plain = ""
    clone = LLMProvider(
        id=obj.id,
        name=obj.name,
        base_url=obj.base_url,
        api_format=obj.api_format,
        api_key=plain,
        model_list=obj.model_list,
        selected_model=obj.selected_model,
        selected=obj.selected,
        enabled=obj.enabled,
        version=obj.version,
        created_at=obj.created_at,
        updated_at=obj.updated_at,
    )
    return clone


provider_crud = LLMProviderCRUD(LLMProvider)
