# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""ORM base class: all data table models inherit from this (ClickHouse).

Uses clickhouse-sqlalchemy's declarative base to support table engines such as MergeTree.
"""

import uuid

from sqlalchemy import Column

from clickhouse_sqlalchemy import get_declarative_base
from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import String

Base = get_declarative_base()


def uses_final(model: type[Base]) -> bool:
    """Whether the table needs `SELECT ... FINAL` to get the latest version of a row.

    Only ReplacingMergeTree keeps multiple historical rows for the same primary key due to lagging background merges,
    requiring FINAL for deduplication; plain MergeTree (e.g. log tables) doesn't support the FINAL syntax and must be excluded.
    Note that ReplacingMergeTree is a subclass of MergeTree, so this can only be checked positively, not negatively excluded.
    """
    return isinstance(getattr(model.__table__, "engine", None), ReplacingMergeTree)


class AutoIDMixin:
    """Generates a string primary key id at object construction time.

    ClickHouse doesn't support INSERT ... RETURNING. If the primary key relies on SQLAlchemy's
    default= (client-side default), the key isn't generated yet at flush time, which triggers the RETURNING
    branch and errors out. So the primary key is determined at construction time, ensuring flush goes directly
    through batch INSERT.
    """

    id = Column(String, primary_key=True)

    def __init__(self, **kwargs) -> None:
        kwargs.setdefault("id", str(uuid.uuid4()))
        super().__init__(**kwargs)
