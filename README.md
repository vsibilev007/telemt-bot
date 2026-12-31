# Telemt Manager Bot

[![Docker](https://github.com/vsibilev007/telemt-bot/actions/workflows/docker.yml/badge.svg)](https://github.com/vsibilev007/telemt-bot/actions/workflows/docker.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> Telegram bot for managing [Telemt MTProxy](https://github.com/telemt/telemt) servers via Control API v1.

**Compatibility:** Telemt 3.4.14 — 3.5.11+

[🇷🇺 README на русском](README.ru.md)

---

## Quick Start

```bash
# One-line Docker setup
curl -O https://raw.githubusercontent.com/vsibilev007/telemt-bot/main/docker-compose.yml
curl -O https://raw.githubusercontent.com/vsibilev007/telemt-bot/main/.env.example
cp .env.example .env && nano .env
docker compose up -d
```

Set `SERVER_URL` in `.env` to an address reachable from the bot container.

- [Quick Start Guide](docs/QUICKSTART.en.md)
- [Инструкция по быстрому запуску](docs/QUICKSTART.ru.md)

---

## Features

| Category | Capabilities |
|----------|-------------|
| **Client Management** | Create, edit, delete users; traffic history with charts |
| **Bulk Wizard** | Mass user creation: name template + count/expiry/quota buttons, preview & confirm before creating, "Repeat" for the same batch |
| **Bilingual UI** | Russian and English interface, `BOT_LANG=ru\|en` (default: `ru`) |
| **Monitoring** | Dashboard, runtime, security, DC/Writers, upstreams |
| **Alerts** | 10 event types with configurable thresholds and cooldowns |
| **HA Cluster** | Parallel write operations across nodes, aggregated reads |
| **Multi-Server** | Switch between servers and clusters from the menu |
| **Node Diagnostics** | DNS, TCP, SSH, Ping, MTProto checks with remote agents |
| **WEB Proxy** | Status, sessions, debug, carrier learning management (Telemt 3.5.5+) |
| **Config Editor** | Modify server settings via bot (PATCH /v1/config) |
| **Runtime Reload** | Reload configuration without process restart (Telemt 3.4.25+) |
| **Lite Mode** | Minimal feature set without alerts and charts |

---

## Documentation

- [Quick Start Guide](docs/QUICKSTART.en.md)
- [Configuration Reference](docs/CONFIGURATION.en.md)
- [Deployment Guide](docs/DEPLOYMENT.en.md)
- [WEB Proxy Setup](docs/WEB-PROXY.en.md)
- [Proxy Agent Setup](docs/PROXY-AGENT.en.md)

---

## Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome and main menu |
| `/menu` | Main menu |
| `/help` | Help |
| `/api` | Control API for the selected node in a private chat |
| `/adduser name [days]` | Quick create client |
| `/find query` | Search client by name |
| `/check tg://proxy?...` | Node diagnostics |
| `/reload [instant\|drain]` | Runtime reload (3.4.25+) |
| `/alerts` | Alert settings |
| `/alert_log` | Last 20 alert history |
| `/status` | Status of all servers |
| `/reload_status id` | Reload phase and old-generation shutdown when available |
| `/id` | Your Telegram ID |
| `/skip` | Cancel value entry in the configuration editor |

Lite hides `/check`, `/alerts`, `/alert_log`, `/reload`, `/reload_status` and the configuration editor. Use `/skip` only while entering a configuration value. In both modes, **Runtime → Zero** shows connection permit timeouts when the node reports this counter.


`/api` in a private chat opens the Control API command list for the selected node, including when a cluster is selected. Availability depends on the Telemt build. Results are sent as JSON attachments.

- `/api capabilities`, `/api schema [path]`, `/api state general,access` show capabilities, configuration schema and published state. Omit the schema path or state section list to get the full report. See the [Telemt 3.5.18 checks](docs/CONFIGURATION.en.md#inspecting-telemt-3518-from-the-bot).
- `/api validate {"general":{"log_level":"normal"}}` checks a patch without writing it.
- `/api policy` reads access policy. `/api policy-set {"user_max_tcp_conns_global_each":12}` asks for confirmation before writing it.

---

## Docker Images

```bash
docker pull ghcr.io/vsibilev007/telemt-bot:latest
```

| Tag | Description |
|-----|-------------|
| `latest` | Latest commit on `main` |
| `v1.2.3` | Specific version |
| `sha-abc1234` | Specific commit |

---

## Project Structure

```
telemt-bot/
├── bot.py              # Entry point
├── config.py           # Configuration from .env
├── handlers.py         # Command and callback handlers
├── keyboards.py        # Inline keyboards
├── formatters.py       # HTML response formatting
├── i18n*.py            # Bilingual UI strings (ru/en)
├── api_client.py       # HTTP client + cluster operations
├── database.py         # SQLite: traffic, alerts, sessions
├── scheduler.py        # Background tasks and alerts
├── proxy_checker.py    # MTProto proxy verification
├── proxy_agent.py      # Remote check agent (stdlib only)
├── docs/               # Detailed documentation
└── docker-compose.yml  # Docker Compose configuration
```

---

## Support

If you find this project helpful, consider supporting its development:

**USDT (TON):**
```
UQDly-HkY2hukMN8d1O6epG5PliTbxmlKyjt_7Mrn-gN93Fv
```

---

## License

[MIT](LICENSE)
