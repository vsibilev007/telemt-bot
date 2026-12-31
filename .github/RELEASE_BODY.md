# v1.9 — Telemt 3.5.18 diagnostics / Диагностика Telemt 3.5.18

Docker

```sh
docker pull ghcr.io/vsibilev007/telemt-bot:1.9
```

## English

- Use `/api schema server.client_mss_prefix` to look up one field or `/api schema server` to inspect a whole section. Run `/api schema` without arguments for the full schema.
- `/reload_status <id>` shows how the previous generation is shutting down, including cleanup timeouts. The bot checks that the latest observation matches both the reload ID and its phase.
- **Runtime → Zero counters** shows how many times the wait for a connection permit timed out. The bot displays zero when reported and hides the line when the node omits the counter.

## Русский

- Команда `/api schema server.client_mss_prefix` выводит описание одного поля, а `/api schema server` — всего раздела. Без аргументов `/api schema` по-прежнему возвращает полную схему.
- В `/reload_status <id>` теперь видно, как завершается работа предыдущего поколения и истекло ли время ожидания очистки. Бот показывает эти сведения, только если в последнем снимке Telemt совпадают идентификатор и этап перезагрузки.
- В меню **Runtime → Zero counters** видно, сколько раз истекало время ожидания разрешения на подключение. Бот показывает нулевое значение и скрывает строку, если узел не передаёт счётчик.
