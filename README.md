# LogCollect

**English** | [简体中文](README.zh-CN.md)

LogCollect is a self-hosted **log collection, analysis, and alerting platform**. It gathers the log files scattered across project directories as well as Docker container logs, classifies and structurally parses them through a rule engine, pushes alerts to multiple notification channels, and provides an admin console for consolidating and analyzing logs.

---

## Why LogCollect

- **Spot system issues in time** — the only way to know whether a system is healthy is often to dig through its logs. LogCollect runs in the background tailing logs continuously and pushes an alert as soon as a rule matches, with no waiting for someone to open the files. Anomalies reach Slack, email, and other channels the moment they happen.
- **Simple, universal, non-intrusive** — alerting is built on log files, so you only mount the log directory by convention. There is no SDK to embed, no instrumentation, and no component to modify. Existing systems in any language or framework can onboard at near-zero cost.
- **Large log files are no longer painful** — a log file of hundreds of MB or even GBs makes editors stall and grep painfully slow. LogCollect tails logs incrementally and writes them structured into ClickHouse, supporting fast search and aggregation by project, time, level, and keyword — pinpointing issues in massive volumes within seconds.

---

## Features

- **Multi-project log collection**
  - File logs: log files stored on disk.
  - Container logs: Docker container logs.
- **Rule engine**: regex matching, keyword classification, date-format extraction (multiple formats tried in order); configurable per project, with AI one-click configuration.
- **Log storage & search**: fast search by project, classification, time, and keyword; configurable retention days with automatic cleanup.
- **Alert notifications**: built-in channels — email, Slack, Discord, Microsoft Teams, Google Chat, Feishu, Mattermost, Twitch, custom Webhook.
- **AI log analysis**: LLM-assisted log analysis, supporting multiple providers (Anthropic, OpenAI Chat / Responses, Gemini, etc.).
- **Internationalization**: supports Chinese / English / Japanese.

---

## Before You Deploy

**Install Docker**

- Docker Desktop (Windows / macOS) or Docker Engine + Compose v2
- https://www.docker.com/

---

## Running

### One-command Docker deployment
```bash
# 1. Clone the repository
git clone https://github.com/Myyurie/log-collect.git
# 2. Configure
cp docker/.env.example docker/.env
# Edit docker/.env: set the ClickHouse credentials, ports, etc.

# 3. Build and start
cd docker
docker compose up -d
```

#### Configuration

| Variable | Description | Default |
| --- | --- | --- |
| `WEB_PORT` | Public port of the web console | `8080` |
| `NPM_FORCE_OPTIONAL` | Set to `1` to fall back to `npm install` when the frontend lockfile lacks linux/musl optional deps | `0` |
| `CLICKHOUSE_USER` | ClickHouse username | `admin` |
| `CLICKHOUSE_PASSWORD` | ClickHouse password | `admin@123` |
| `CLICKHOUSE_DATABASE` | ClickHouse database name | `log_collect` |

#### Once started, open in a browser:

```
http://localhost:8080
```

> After creating a new **file-based log** project, re-run `docker compose up -d app` so the new collection takes effect.
