# v1.8 — Telemt Control API Tools / Инструменты Telemt Control API

Image: `docker pull ghcr.io/vsibilev007/telemt-bot:1.8` (or `:latest`)

## English

### Control API tools

- Open `/api` in a private bot chat to inspect the selected node's API capabilities, configuration schema, published configuration state, and access policy. Reports arrive as JSON attachments.
- Use `/api validate <JSON>` to check a configuration patch before saving. Use `/api policy-set <JSON>` to review and confirm an access-policy change for the selected node. The server checks both the source revision and the active publication before writing.
- The selected Telemt build determines which operations are available. When a cluster is selected, these commands operate on the selected node.

### Fixes

- The configuration editor retains the revision received from Telemt and uses it to detect concurrent edits. Runtime reload from the editor uses the revision saved by that editor.
- The bot sends mutation requests only once when an HTTP connection drops. It handles documented readiness and closed WEB session responses separately.
- Docker health checks work in Lite mode and honor the configured heartbeat path. The Compose quick start downloads `.env.example` and explains how to set a Telemt address reachable from the bot container.
- Updated aiohttp to 3.14.4 and Pillow to 13.0.0 to address the HIGH and CRITICAL findings from the Docker image scan.
- Releases with two-part Git tags such as `v1.8` also publish the matching versioned Docker image.

## Русский

### Инструменты Control API

- Команда `/api` в личном чате с ботом показывает возможности API, схему, состояние опубликованной конфигурации и политику доступа выбранного узла. Отчёты приходят JSON-файлами.
- Команда `/api validate <JSON>` проверяет изменения конфигурации перед сохранением. Команда `/api policy-set <JSON>` запрашивает подтверждение правки политики доступа на выбранном узле. Перед записью сервер проверяет ревизию исходной конфигурации и состояние активной публикации.
- Набор доступных операций зависит от сборки Telemt. Если выбран кластер, команды выполняются на выбранном узле.

### Исправления

- Редактор конфигурации сохраняет ревизию из ответа Telemt и распознаёт параллельные правки. Перезагрузка из редактора привязана к ревизии, которую он сохранил.
- При разрыве HTTP-соединения бот пропускает повторы запросов записи. Клиент отдельно обрабатывает предусмотренные API ответы о готовности и закрытых WEB-сессиях.
- Проверка состояния Docker работает в Lite-режиме и учитывает заданный путь к heartbeat-файлу. Инструкция по запуску через Compose скачивает `.env.example` и объясняет, как указать доступный из контейнера адрес Telemt.
- Обновлены aiohttp до 3.14.4 и Pillow до 13.0.0 для устранения уязвимостей HIGH и CRITICAL, обнаруженных при сканировании Docker-образа.
- Для релизов с двухкомпонентными Git-тегами вроде `v1.8` публикуется Docker-образ с соответствующим номером версии.
