# Справочник конфигурации

[🇬🇧 Configuration Reference](CONFIGURATION.en.md)

---

## Обязательные переменные

| Переменная | Описание |
|------------|----------|
| `BOT_TOKEN` | Токен бота от [@BotFather](https://t.me/BotFather) |
| `ALLOWED_USERS` | Telegram user_id через запятую |

---

## Конфигурация серверов

### Один сервер

```env
SERVER_URL=http://127.0.0.1:9091
SERVER_NAME=My Telemt
SERVER_AUTH=
```

### Несколько серверов

```env
SERVER_1_URL=http://10.0.0.1:9091
SERVER_1_NAME=Main
SERVER_1_AUTH=secret1

SERVER_2_URL=http://10.0.0.2:9091
SERVER_2_NAME=Backup
SERVER_2_AUTH=secret2
```

### Кластер HA

Серверы с одинаковым `GROUP` образуют кластер. Write-операции выполняются параллельно на всех узлах; чтение — с первого доступного.

```env
SERVER_1_URL=http://10.0.0.1:9091
SERVER_1_NAME=HA_A
SERVER_1_GROUP=cluster_ha

SERVER_2_URL=http://10.0.0.2:9091
SERVER_2_NAME=HA_B
SERVER_2_GROUP=cluster_ha
```

---

## Общие настройки

| Переменная | Описание | По умолчанию |
|------------|----------|--------------|
| `TZ` | Часовой пояс | Системный |
| `LITE_MODE` | Минимальный режим: без scheduler и алертов, сокращённое меню | `false` |
| `LOG_LEVEL` | Уровень логов | `INFO` |
| `LOG_FILE` | Файл логов | stdout |
| `LOG_MAX_MB` | Макс. размер файла | `10` |
| `LOG_BACKUPS` | Кол-во бэкапов | `3` |
| `NO_COLOR` | Отключить ANSI | — |
| `TELEMT_CONFIG_PATH` | Путь к telemt.toml | `/etc/telemt/telemt.toml` |
| `TELEMT_BOT_DB_PATH` | Путь к файлу БД | Рядом со скриптом (`/data/` в Docker) |
| `TELEMT_BOT_HEARTBEAT_PATH` | Файл heartbeat для Docker HEALTHCHECK | `/tmp/healthy` |

---

## Пороги алертов

| Переменная | Описание | По умолчанию |
|------------|----------|--------------|
| `ALERT_CONN_SPIKE_PCT` | Всплеск соединений, % | `50` |
| `ALERT_CONN_SPIKE_MIN_BASE` | Мин. база для срабатывания | `100` |
| `ALERT_WRITERS_LOW_PCT` | Порог ME Writers coverage, % | `80` |
| `ALERT_HS_TIMEOUT_SPIKE` | Handshake timeout, +N за 2 мин | `50` |
| `ALERT_BAD_CLIENT_SPIKE` | Плохих TLS, +N за 2 мин | `100` |
| `ALERT_QUOTA_PCT` | Порог квоты клиента, % | `80` |

---

## Прокси для Telegram API

```env
# SOCKS5
TELEGRAM_PROXY_URL=socks5://user:password@host:port

# HTTP прокси
TELEGRAM_PROXY_URL=http://host:port
```

Поддержка SOCKS5, SOCKS4, HTTP. Логин/пароль скрывается в логах.

---

## Конфигурация агентов

```env
AGENT_1_URL=http://agent-ip:8765
AGENT_1_NAME=RU
AGENT_1_TOKEN=your-secret-token
AGENT_1_FLAG=🇷🇺

# Несколько агентов
AGENT_2_URL=http://agent2-ip:8765
AGENT_2_NAME=Asia
AGENT_2_TOKEN=another-token
AGENT_2_FLAG=🇨🇳
```

---

## Пример .env

```env
# Обязательные
BOT_TOKEN=1234567890:AABBCCDDEEFFaabbccddeeff
ALLOWED_USERS=123456789,987654321

# Сервер
SERVER_URL=http://127.0.0.1:9091
SERVER_NAME=My Telemt
SERVER_AUTH=

# Опционально
TZ=Europe/Moscow
LITE_MODE=false
LOG_LEVEL=INFO

# Пороги алертов
ALERT_CONN_SPIKE_PCT=50
ALERT_WRITERS_LOW_PCT=80
```

---

## Проверка Telemt 3.5.18 из бота

1. Откройте личный чат с ботом с учётной записи Telegram, указанной в `ALLOWED_USERS`. Выберите нужный узел через `/menu`. Укажите адрес, доступный боту, в `SERVER_URL` или в `SERVER_1_URL` для первого узла в списке. Если Telemt требует заголовок Authorization, задайте его точное значение в `SERVER_AUTH` или `SERVER_1_AUTH` в локальном `.env`. Храните токен вне Git и Telegram.
2. Отправьте `/api schema server.client_mss_prefix`. Бот вернёт JSON-файл с описанием поля. Команда `/api schema general` вернёт целую секцию. Возможность правки через API определяется полем `api.config_write`. В Telemt 3.5.18 параметр `server.client_mss_prefix` задаётся в файле конфигурации сервера. Если поле отсутствует или запрос схемы недоступен, проверьте выбранный узел и его версию перед изменением настроек.
3. Чтобы проверить уже запущенную перезагрузку вне Lite-режима, отправьте `/reload_status 7`, заменив `7` на ID из ответа Telemt. Бот показывает завершение старого поколения, если ID и стадия совпали с последним снимком. Перезагрузка может завершиться успешно при тайм-ауте очистки Middle-End. Тайм-ауты сессий и фоновых задач указаны в предупреждениях. Если строки о старом поколении нет, ориентируйтесь на основной статус операции.
4. В меню Runtime нажмите `Zero`, чтобы открыть счётчики. Если API возвращает `accept_permit_timeout_total`, бот показывает и нулевое значение. Счётчик учитывает истёкшие ожидания разрешения на подключение. Сокеты, закрытые при смене поколения, в него не входят.

Справочник Telemt 3.5.18 описывает отдельный маршрут выдачи WEB-ссылок. В обработчиках и каталоге маршрутов релиза его нет. Бот использует прежний механизм выдачи WEB-ссылок.

Источники проверены 2026-12-31 для Telemt 3.5.18. [Заметки к релизу](https://github.com/telemt/telemt/releases/tag/3.5.18) · [Контракт Control API](https://github.com/telemt/telemt/blob/3.5.18/docs/Architecture/API/API.md) · [Каталог маршрутов](https://github.com/telemt/telemt/blob/3.5.18/src/api/discovery/operations.json)

## См. также

- [Инструкция по быстрому запуску](QUICKSTART.ru.md)
- [Развёртывание](DEPLOYMENT.ru.md)
- [WEB Proxy](WEB-PROXY.ru.md)
