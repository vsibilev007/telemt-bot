# v1.9.1 — Bot help and commands / Справка и команды бота

Docker

```sh
docker pull ghcr.io/vsibilev007/telemt-bot:1.9.1
```

## English

- Open `/help` for the same Control API commands as `/api`, an example schema lookup and a guide to Runtime → Zero.
- Find `/status` in the Telegram menu. Outside Lite mode, use `/reload_status` with the ID from the reload response. Help now explains shutdown stages and cleanup timeouts.
- Lite help lists only available commands and menu items.

## Русский

- В `/help` доступны все подкоманды `/api`, пример поиска поля в схеме и описание счётчика в Runtime → Zero.
- В меню Telegram появилась команда `/status`. В полном режиме доступна и `/reload_status`. Укажите ID из ответа на перезагрузку. Справка объясняет этапы завершения старого поколения и тайм-аут очистки.
- В Lite справка показывает только доступные команды и разделы меню.
