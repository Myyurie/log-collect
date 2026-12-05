# LogCollect

[English](README.md) | **简体中文**

LogCollect 是一个自托管的**日志采集、分析与告警平台**。它把分散在各个项目目录里的日志文件、以及 Docker 容器日志采集起来，按规则引擎做分类与结构化解析，针对性推送到多种通知渠道，并提供一个能够进行日志归整分析的管理平台。

---

## 为什么要用

- **及时发现系统问题** —— 系统运行是否正常，往往只有翻开日志才知道。LogCollect 常驻后台持续读取日志、命中规则即主动推送告警，无需等人去翻文件，异常第一时间就能送到Slack、邮件等渠道。
- **配置简单、通用、非侵入** —— 基于日志文件做告警，只需按约定把日志目录挂载进来，不用在业务代码里嵌入 SDK、埋点或改动任何组件。多语言、多框架的存量系统都能接入，接入成本几乎为零。
- **大日志文件不再难读** —— 动辄几百 MB 甚至 GB 的日志文件，用编辑器打开卡顿、grep 翻找低效。LogCollect 增量采集并结构化写入 ClickHouse，支持按项目、时间、级别、关键字快速检索与统计，海量日志也能秒级定位。

---

## 功能

- **多项目日志采集**
  - 文件日志：存储中以文件形式存储的日志文件。
  - 容器日志：Docker容器日志
- **规则引擎**：正则匹配、关键字分类、日期格式提取（多格式按顺序尝试），规则可逐项目配置，支持AI一键配置。
- **日志存储与检索**：支持按项目、分类、时间、关键字快速检索；可配置日志保留天数自动清理。
- **告警通知**：内置多条通知渠道 —— 邮件、Slack、Discord、Microsoft Teams、Google Chat、飞书、Mattermost、Twitch、自定义 Webhook。
- **AI 日志分析**：接入大模型辅助分析日志，支持多家供应商（Anthropic、OpenAI Chat / Responses、Gemini 等）。
- **国际化**：支持中文 / 英文 / 日文。

---

## 部署前

**Docker安装**

- Docker Desktop（Windows / macOS）或 Docker Engine + Compose v2
- https://www.docker.com/

---

## 运行

### Docker 一键部署
```bash
# 1. 拉仓库
git clone https://github.com/Myyurie/log-collect.git
# 2. 配置
cp docker/.env.example docker/.env
# 编辑 docker/.env，配置 ClickHouse 账号密码、端口等

# 3. 构建并启动
cd docker
docker compose up -d
```

#### 配置

| 变量 | 说明 | 默认值 |
| --- | --- | --- |
| `WEB_PORT` | Web 控制台对外端口 | `8080` |
| `NPM_FORCE_OPTIONAL` | 前端构建锁文件缺 linux/musl 可选依赖时设 `1`，改用 `npm install` 重建 | `0` |
| `CLICKHOUSE_USER` | ClickHouse 用户名 | `admin` |
| `CLICKHOUSE_PASSWORD` | ClickHouse 密码 | `admin@123` |
| `CLICKHOUSE_DATABASE` | ClickHouse 数据库名 | `log_collect` |

#### 启动完成后打开浏览器访问：

```
http://localhost:8080
```

> 新增 **文件类日志** 项目后，重新跑docker compose up -d app让新的采集生效
