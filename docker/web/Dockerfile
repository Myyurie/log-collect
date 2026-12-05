# Frontend: Node multi-stage build output + Nginx hosting with reverse proxy for /api
#
# Build context = docker/ (this file and nginx.conf are here); the frontend source is passed in
# under the named context srcdir (= ../web).
#   docker compose up -d --build web
#
# Stage one runs npm ci + vite build inside the container; stage two copies only dist; the runtime image contains no node.

# ---------- Build stage ----------
FROM node:22-alpine AS build

WORKDIR /app

# If the lock file was generated on Windows and is missing linux/musl optional deps, set NPM_FORCE_OPTIONAL=1
ARG NPM_FORCE_OPTIONAL=0

# Install based only on the lock file, so source changes don't trigger reinstall
COPY --from=srcdir package.json package-lock.json ./
RUN if [ "$NPM_FORCE_OPTIONAL" = "1" ]; then \
        npm install --no-audit --no-fund; \
    else \
        npm ci --no-audit --no-fund; \
    fi

COPY --from=srcdir . .

RUN npm run build

# ---------- Runtime stage ----------
FROM nginx:1.27-alpine

COPY --from=build /app/dist /usr/share/nginx/html
COPY web/nginx.conf /etc/nginx/conf.d/default.conf
