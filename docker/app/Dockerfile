# LogSentry collector container (data plane): file collection, rule matching, alert notifications
#
# This Dockerfile lives in docker/app/, but the **build context is the main/ source root**.
# requirements.txt is outside the context; it is passed in via compose's additional_contexts
# under the named context `buildfiles` (= the docker/ directory).
# Built uniformly by docker/compose.yaml; normally not run manually:
#   docker compose build app

FROM python:3.14-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Shanghai

# Copy only the dependency manifest first, so source changes don't trigger dependency reinstall
# buildfiles points to docker/, so the path is app/requirements.txt
COPY --from=buildfiles app/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Collector-side source + shared layers; web_api/ is not copied
# Paths are relative to the build context (main/)
COPY app/ ./app/
COPY core/ ./core/
COPY consts/ ./consts/
COPY models/ ./models/
COPY utils/ ./utils/
COPY i18n/ ./i18n/

# Runtime log directory
RUN mkdir -p /app/logs
# Log directory is mounted on a volume; create it first to ensure it is writable
RUN mkdir -p /app/collection

CMD ["python", "-m", "app.main"]
