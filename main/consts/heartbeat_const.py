# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Collector process heartbeat constants (shared by the app writer side and the web_api reader side).

Kept in consts rather than either side's crud: the writer is the app process and the reader is web_api,
and both sides must use the same timeout criteria, otherwise you get "app thinks it's still writing, web_api thinks it stopped long ago".
"""

# Heartbeat write interval (seconds)
HEARTBEAT_INTERVAL = 10

# No heartbeat for this many seconds means the collector process is considered stopped.
# Set to 6x the heartbeat interval: an occasional write stall or short GC won't falsely report a stop.
HEARTBEAT_TIMEOUT = 60

# Fixed primary key: the whole table always has exactly one row
HEARTBEAT_ID = "app"

# Collection phase (written to heartbeat.phase; web_api shows three states based on it)
# init    = initial scan in progress, collector not started yet
# running = normal collection
# empty string = legacy heartbeat row, treated as running for backward compatibility
PHASE_INIT = "init"
PHASE_RUNNING = "running"
