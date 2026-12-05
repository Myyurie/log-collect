# docker-api: restricted Docker Engine API proxy
#
# Build context is this docker/ directory (Dockerfile, .dockerignore, requirements.txt are all here),
# the docker-api main program source is in docker-api/ at the repo root, passed in via compose's additional_contexts
# under the named context `srcdir`.
# Built uniformly by docker/compose.yaml; normally not run manually:
#   docker compose build docker-api

FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Shanghai

# Copy only the dependency manifest first, so source changes don't trigger dependency reinstall
COPY docker-api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY --from=srcdir app/ ./app/

CMD ["python", "-m", "app"]
