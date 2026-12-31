# Configuration Reference

[🇷🇺 Справочник конфигурации](CONFIGURATION.ru.md)

---

## Required Variables

| Variable | Description |
|----------|-------------|
| `BOT_TOKEN` | Bot token from [@BotFather](https://t.me/BotFather) |
| `ALLOWED_USERS` | Telegram user_id list, comma-separated |

---

## Server Configuration

### Single Server

```env
SERVER_URL=http://127.0.0.1:9091
SERVER_NAME=My Telemt
SERVER_AUTH=
```

### Multiple Servers

```env
SERVER_1_URL=http://10.0.0.1:9091
SERVER_1_NAME=Main
SERVER_1_AUTH=secret1

SERVER_2_URL=http://10.0.0.2:9091
SERVER_2_NAME=Backup
SERVER_2_AUTH=secret2
```

### HA Cluster

Servers with the same `GROUP` form a cluster. Write operations execute on all nodes in parallel; reads use the first available.

```env
SERVER_1_URL=http://10.0.0.1:9091
SERVER_1_NAME=HA_A
SERVER_1_GROUP=cluster_ha

SERVER_2_URL=http://10.0.0.2:9091
SERVER_2_NAME=HA_B
SERVER_2_GROUP=cluster_ha
```

---

## General Settings

| Variable | Description | Default |
|----------|-------------|---------|
| `TZ` | Timezone | System |
| `LITE_MODE` | Minimal mode: no scheduler/alerts, reduced menu | `false` |
| `LOG_LEVEL` | Log level | `INFO` |
| `LOG_FILE` | Log file path | stdout |
| `LOG_MAX_MB` | Max log file size | `10` |
| `LOG_BACKUPS` | Number of backups | `3` |
| `NO_COLOR` | Disable ANSI colors | — |
| `TELEMT_CONFIG_PATH` | Path to telemt.toml | `/etc/telemt/telemt.toml` |
| `TELEMT_BOT_DB_PATH` | Database file path | Next to script (`/data/` in Docker) |
| `TELEMT_BOT_HEARTBEAT_PATH` | Heartbeat file for Docker HEALTHCHECK | `/tmp/healthy` |

---

## Alert Thresholds

| Variable | Description | Default |
|----------|-------------|---------|
| `ALERT_CONN_SPIKE_PCT` | Connection spike threshold, % | `50` |
| `ALERT_CONN_SPIKE_MIN_BASE` | Minimum base for spike detection | `100` |
| `ALERT_WRITERS_LOW_PCT` | ME Writers coverage threshold, % | `80` |
| `ALERT_HS_TIMEOUT_SPIKE` | Handshake timeout spike, +N per 2 min | `50` |
| `ALERT_BAD_CLIENT_SPIKE` | Bad TLS clients spike, +N per 2 min | `100` |
| `ALERT_QUOTA_PCT` | Client quota warning threshold, % | `80` |

---

## Telegram API Proxy

```env
# SOCKS5
TELEGRAM_PROXY_URL=socks5://user:password@host:port

# HTTP proxy
TELEGRAM_PROXY_URL=http://host:port
```

Supports SOCKS5, SOCKS4, HTTP. Credentials are masked in logs.

---

## Proxy Agent Configuration

```env
AGENT_1_URL=http://agent-ip:8765
AGENT_1_NAME=RU
AGENT_1_TOKEN=your-secret-token
AGENT_1_FLAG=🇷🇺

# Multiple agents
AGENT_2_URL=http://agent2-ip:8765
AGENT_2_NAME=Asia
AGENT_2_TOKEN=another-token
AGENT_2_FLAG=🇨🇳
```

---

## Example .env

```env
# Required
BOT_TOKEN=1234567890:AABBCCDDEEFFaabbccddeeff
ALLOWED_USERS=123456789,987654321

# Server
SERVER_URL=http://127.0.0.1:9091
SERVER_NAME=My Telemt
SERVER_AUTH=

# Optional
TZ=Europe/Moscow
LITE_MODE=false
LOG_LEVEL=INFO

# Alert thresholds
ALERT_CONN_SPIKE_PCT=50
ALERT_WRITERS_LOW_PCT=80
```

---

## Inspecting Telemt 3.5.18 from the bot

1. Open a private chat with the bot using a Telegram account listed in `ALLOWED_USERS`. In `/menu`, select the target node. Configure `SERVER_URL` (or `SERVER_1_URL` for the first indexed node) to an address reachable from the bot. If Telemt requires an Authorization header, set `SERVER_AUTH` (or `SERVER_1_AUTH`) in the local `.env` to the exact configured header value. Keep the token out of Git and Telegram.
2. Send `/api schema server.client_mss_prefix` to download a JSON file containing that field's contract. Send `/api schema general` to get an entire section. The `api.config_write` flag determines whether a field can be changed through the API. On Telemt 3.5.18, `server.client_mss_prefix` is managed in the server configuration file. Stop if the field is missing or the schema request is unavailable and check the selected node and its version.
3. For an existing reload outside Lite mode, send `/reload_status 7`, replacing `7` with the ID returned by Telemt. The status shows old-generation retirement when the latest sampled operation matches the ID and phase. A reload can succeed even if Middle-End cleanup timed out. Look at the warnings for session and background task timeouts. If there is no retirement line, the historical reload status still applies.
4. In the Runtime menu, select `Zero` to open Zero counters. When the API reports `accept_permit_timeout_total`, the bot displays it even if it is zero. This counts expired waits for a connection permit. It excludes sockets closed during a generation handover.

Telemt 3.5.18's reference describes a dedicated WEB user-link route, but the release handlers and route catalog do not implement it. The bot continues using the existing WEB link flow.

Sources checked on 2026-12-31 for Telemt 3.5.18. [Release notes](https://github.com/telemt/telemt/releases/tag/3.5.18) · [Control API contract](https://github.com/telemt/telemt/blob/3.5.18/docs/Architecture/API/API.md) · [Route catalog](https://github.com/telemt/telemt/blob/3.5.18/src/api/discovery/operations.json)

## See Also

- [Quick Start Guide](QUICKSTART.en.md)
- [Deployment Guide](DEPLOYMENT.en.md)
- [WEB Proxy Setup](WEB-PROXY.en.md)
