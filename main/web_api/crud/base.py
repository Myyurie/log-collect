# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Generic CRUD base class: web_api business CRUDs inherit and implement their own queries.

ClickHouse-specific constraints:
- ReplacingMergeTree background merge lags, so the same primary key may have multiple historical rows. All reads always include
  `FINAL` for deduplication (`uses_final()` is auto-determined per table engine; plain MergeTree does not support FINAL and must be excluded).
- Do not use the ORM Query's `.final()`: under clickhouse-sqlalchemy 0.3.2 + SQLAlchemy 2.x it
  is not compiled into the SQL (silently ineffective). Therefore reads go through `from_statement(text(...))`.
- FINAL must take effect before `LIMIT/OFFSET`, so pagination can be safely pushed down to the DB side (dedupe by primary key first, then paginate),
  without pulling the whole table into memory.
"""

from typing import Any, Generic, TypeVar

from sqlalchemy import text
from sqlalchemy.orm import Session

from models.base import Base, uses_final

ModelType = TypeVar("ModelType", bound=Base)


class CRUDBase(Generic[ModelType]):
    """Provide generic CRUD; upper-layer business code must not write SQL directly or manipulate Session directly.

    keyword_fields: columns participating in `keyword` fuzzy matching; subclasses declare as needed;
    once declared, `list()` supports keyword without overriding the list signature (avoiding incompatibility with base class signature).
    """

    keyword_fields: tuple[str, ...] = ()

    def __init__(self, model: type[ModelType]) -> None:
        self.model = model

    # ---------- Internal: SQL fragment construction ----------

    def _table(self) -> str:
        return self.model.__tablename__

    def _final(self) -> str:
        return " FINAL" if uses_final(self.model) else ""

    @staticmethod
    def _where(filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Equality / IN filtering -> WHERE clause + bound parameters (field names come from code constants, all values go through binding).

        list/tuple/set values compile into `IN (...)`, expanded item by item into independent bound parameters—
        not relying on SQLAlchemy tuple expansion (unreliable under native text()).
        An empty collection compiles into an always-false condition, avoiding `IN ()` syntax errors.
        """
        clauses: list[str] = []
        params: dict[str, Any] = {}
        for index, (field, value) in enumerate(filters.items()):
            if value is None:
                continue
            key = f"f{index}"
            if isinstance(value, (list, tuple, set)):
                items = list(value)
                if not items:
                    clauses.append("0")
                    continue
                placeholders = []
                for offset, item in enumerate(items):
                    item_key = f"{key}_{offset}"
                    placeholders.append(f":{item_key}")
                    params[item_key] = item
                clauses.append(f"{field} IN ({', '.join(placeholders)})")
            else:
                clauses.append(f"{field} = :{key}")
                params[key] = value
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        return where, params

    def _where_keyword(self, where: str, keyword: str | None) -> tuple[str, dict[str, Any]]:
        """Append keyword fuzzy matching on top of the equality conditions (multi-column OR, case-insensitive)."""
        if not keyword or not self.keyword_fields:
            return where, {}
        clause = " OR ".join(
            f"positionCaseInsensitiveUTF8({field}, :kw) > 0"
            for field in self.keyword_fields
        )
        joiner = " AND " if where else " WHERE "
        return f"{where}{joiner}({clause})", {"kw": keyword}

    def _default_order(self) -> str:
        """When no ordering is specified, sort by created_at descending (no sorting if the table lacks that column)."""
        if "created_at" in self.model.__table__.columns:
            return "created_at DESC"
        return ""

    def _paginate(
        self,
        db: Session,
        where: str,
        params: dict[str, Any],
        *,
        skip: int,
        limit: int,
        order_by: str | None = None,
    ) -> tuple[list[ModelType], int]:
        """DB-side pagination + count, returning (current page, total).

        Field names in `where` come from code; values are bound parameters, so there is no injection surface.
        """
        table = self._table()
        final = self._final()

        total = (
            db.execute(text(f"SELECT count() FROM {table}{final}{where}"), params).scalar()
            or 0
        )

        order = order_by if order_by is not None else self._default_order()
        order_clause = f" ORDER BY {order}" if order else ""
        sql = (
            f"SELECT * FROM {table}{final}{where}{order_clause} "
            "LIMIT :limit OFFSET :skip"
        )
        rows = (
            db.query(self.model)
            .from_statement(text(sql))
            .params(**params, limit=limit, skip=skip)
            .all()
        )
        return rows, total

    # ---------- Read ----------

    def get(self, db: Session, pk: Any) -> ModelType | None:
        """Fetch the latest-version row by primary key (FINAL dedupe)."""
        sql = f"SELECT * FROM {self._table()}{self._final()} WHERE id = :id LIMIT 1"
        return db.query(self.model).from_statement(text(sql)).params(id=pk).first()

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 100,
        order_by: str | None = None,
        keyword: str | None = None,
        **filters: Any,
    ) -> tuple[list[ModelType], int]:
        """List + total: equality filters (None ignored) + keyword fuzzy matching (see keyword_fields)."""
        where, params = self._where(filters)
        where, keyword_params = self._where_keyword(where, keyword)
        params.update(keyword_params)
        return self._paginate(
            db, where, params, skip=skip, limit=limit, order_by=order_by
        )

    # ---------- Write ----------

    def create(self, db: Session, obj_in: dict[str, Any]) -> ModelType:
        obj = self.model(**obj_in)
        db.add(obj)
        db.commit()
        return obj

    def create_many(self, db: Session, objs_in: list[dict[str, Any]]) -> list[ModelType]:
        objs = [self.model(**data) for data in objs_in]
        db.add_all(objs)
        db.commit()
        return objs

    def update(self, db: Session, obj: ModelType, obj_in: dict[str, Any]) -> ModelType:
        for field, value in obj_in.items():
            setattr(obj, field, value)
        db.add(obj)
        db.commit()
        return obj

    def delete(self, db: Session, pk: Any) -> bool:
        obj = db.get(self.model, pk)
        if obj is None:
            return False
        db.delete(obj)
        db.commit()
        return True
