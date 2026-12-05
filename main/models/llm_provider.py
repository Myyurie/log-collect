# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""LLM provider model: configures external AI services for features such as AI log analysis."""

from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import DateTime, String, UInt64, UInt8

from consts.llm_const import API_FORMAT_META as API_FORMATS

from models.base import AutoIDMixin, Base


class LLMProvider(AutoIDMixin, Base):
    __tablename__ = "llm_provider"

    name = Column(String)           # Provider name
    base_url = Column(String)       # API address
    api_format = Column(String)     # API format, see API_FORMATS
    api_key = Column(String)        # API key
    model_list = Column(String)     # Available model list (JSON string array)
    selected_model = Column(String)  # Currently selected model
    selected = Column(UInt8, default=0)  # Whether currently selected (only one is 1 globally)
    enabled = Column(UInt8, default=1)
    version = Column(UInt64, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["id"]),
        {"implicit_returning": False},
    )
