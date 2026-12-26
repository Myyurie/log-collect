# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log analysis report constants: statuses, group limits, and runtime parameters.

Status values correspond one-to-one with the frontend src/consts/analysis.ts; keep both in sync when changing.
"""

# Running: the background thread is performing feature extraction / grouping / attribution
ANALYSIS_STATUS_RUNNING = "running"
# Analysis completed
ANALYSIS_STATUS_DONE = "done"
# Analysis failed (empty logs, AI call failure, etc.); the failure reason is stored in error_message
ANALYSIS_STATUS_FAILED = "failed"

ANALYSIS_STATUSES = (ANALYSIS_STATUS_RUNNING, ANALYSIS_STATUS_DONE, ANALYSIS_STATUS_FAILED)

# User cancelled: internal interrupt signal, not persisted; persisted as failed
ANALYSIS_STATUS_CANCELLED = "cancelled"

# Max evenly-spaced samples used for feature extraction (for 19 items, take odd indices 1/3/…/19, i.e. ceil(n/2) items, then clip to this limit)
SAMPLE_LIMIT = 20
# Max logs processed per analysis. ClickHouse queries on hundreds of thousands are fast; this is just a safeguard against runaway jobs
MAX_ANALYSABLE_LOGS = 10000
# Max groups sent to the AI during attribution (one representative log per group)
MAX_GROUPS = 40
# Body truncation length for a single log sent to the AI
LOG_TEXT_LIMIT = 1200
# Attribution: how many groups are packed into one AI request (one request returns a batched JSON)
GROUP_BATCH_SIZE = 4
# Attribution: how many batch requests run concurrently
GROUP_BATCH_WORKERS = 3
