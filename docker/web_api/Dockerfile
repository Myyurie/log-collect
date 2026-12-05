# LogSentry management platform container (control plane): FastAPI API service
#
# This Dockerfile lives in docker/web_api/, but the **build context is the main/ source root**.
# requirements.txt is outside the context; it is passed in via compose's additional_contexts
# under the named context `buildfiles` (= the docker/ directory).
# Built uniformly by docker/compose.yaml; normally not run manually:
#   docker compose build web_api

FROM python:3.14-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Shanghai

# Copy only the dependency manifest first, so source changes don't trigger dependency reinstall
# buildfiles points to docker/, so the path is web_api/requirements.txt
COPY --from=buildfiles web_api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# API-side source + shared layers; app/ (collector engine) is not copied
# Paths are relative to the build context (main/)
COPY web_api/ ./web_api/
COPY core/ ./core/
COPY consts/ ./consts/
COPY models/ ./models/
COPY utils/ ./utils/
COPY i18n/ ./i18n/

# Runtime log directory
RUN mkdir -p /app/logs

CMD ["python", "-m", "web_api.main"]
