"""
Клиент для Telemt Control API v1 (Telemt 3.5.11).
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Any, Optional

import aiohttp

logger = logging.getLogger(__name__)

TIMEOUT = aiohttp.ClientTimeout(total=10, connect=3)

# Ограничение параллельных запросов к одному инстансу API
_semaphores: dict[str, asyncio.Semaphore] = {}

# Пул keep-alive сессий: одна на инстанс API вместо новой на каждый запрос
# (иначе каждый вызов платит TCP+TLS handshake). Клиенты TelemetClient
# создаются на каждый вызов хендлера, поэтому кэшируем глобально по base_url.
_sessions: dict[str, aiohttp.ClientSession] = {}


def _get_semaphore(base_url: str) -> asyncio.Semaphore:
    if base_url not in _semaphores:
        _semaphores[base_url] = asyncio.Semaphore(5)
    return _semaphores[base_url]


def _get_session(base_url: str) -> aiohttp.ClientSession:
    session = _sessions.get(base_url)
    if session is None or session.closed:
        session = aiohttp.ClientSession(timeout=TIMEOUT)
        # aiohttp also retries DELETE by default. Keep replay limited to GET below.
        session._retry_connection = False
        _sessions[base_url] = session
    return session


async def close_http_sessions():
    """Закрывает все кэшированные сессии — вызывать при остановке бота."""
    for base_url, session in _sessions.items():
        if not session.closed:
            try:
                await session.close()
            except Exception as e:
                logger.warning("Не удалось закрыть сессию [%s]: %s", base_url, e)
    _sessions.clear()


class ApiError(Exception):
    def __init__(self, code: str, message: str, status: int = 0, *, request_id=None, details=None):
        self.code = code
        self.message = message
        self.status = status
        self.request_id = request_id
        self.details = details
        super().__init__(f"[{code}] {message}")


class TelemetClient:
    def __init__(self, base_url: str, auth_header: str = ""):
        self.base_url = base_url.rstrip("/")
        self.auth_header = auth_header

    def _headers(self) -> dict:
        h = {"Content-Type": "application/json"}
        if self.auth_header:
            h["Authorization"] = self.auth_header
        return h

    async def _request(
        self,
        method: str,
        path: str,
        json: Any = None,
        if_match: Optional[str] = None,
        *,
        if_runtime_match: str | None = None,
        include_revision: bool = False,
        accepted_statuses: tuple[int, ...] = (),
        params: dict[str, str] | None = None,
        timeout: aiohttp.ClientTimeout = TIMEOUT,
    ) -> Any:
        url = f"{self.base_url}/v1{path}"
        headers = self._headers()
        if if_match:
            headers["If-Match"] = if_match
        if if_runtime_match:
            headers["If-Runtime-Match"] = if_runtime_match

        session = _get_session(self.base_url)
        async with _get_semaphore(self.base_url):
            attempts = 2 if method == "GET" else 1
            for attempt in range(attempts):
                try:
                    async with session.request(
                        method, url, headers=headers, json=json, params=params,
                        timeout=timeout, allow_redirects=method == "GET",
                    ) as resp:
                        try:
                            envelope = await resp.json(content_type=None)
                        except (ValueError, UnicodeError) as error:
                            raise ApiError(
                                "invalid_response", "Expected a JSON response from Telemt",
                                status=resp.status,
                            ) from error
                        if not isinstance(envelope, dict) or not isinstance(envelope.get("ok"), bool):
                            raise ApiError(
                                "invalid_response", "Invalid Telemt response envelope",
                                status=resp.status,
                            )
                        if not envelope["ok"]:
                            err = envelope.get("error")
                            if not isinstance(err, dict):
                                err = {}
                            raise ApiError(
                                code=err.get("code", "unknown"),
                                message=err.get("message", "Telemt request failed"),
                                status=resp.status,
                                request_id=envelope.get("request_id"),
                                details=err.get("details"),
                            )
                        if not (200 <= resp.status < 300 or resp.status in accepted_statuses):
                            raise ApiError("unexpected_status", "Unexpected HTTP status", resp.status)
                        payload = envelope.get("data", {})
                        if include_revision:
                            if not isinstance(payload, dict):
                                raise ApiError("invalid_response", "Expected a JSON object", resp.status)
                            return {**payload, "revision": envelope.get("revision") or payload.get("revision")}
                        return payload
                except TimeoutError as error:
                    raise ApiError("timeout", "Telemt request timed out") from error
                except aiohttp.ServerDisconnectedError as error:
                    if attempt + 1 == attempts:
                        raise ApiError("unreachable", "Connection to Telemt was closed") from error
                except aiohttp.ClientError as error:
                    raise ApiError("unreachable", "Connection to Telemt failed") from error

    # ─── Endpoints ───────────────────────────────────────────────────────────

    async def get_health(self) -> dict:
        return await self._request("GET", "/health")

    async def get_health_ready(self) -> dict:
        """GET /v1/health/ready (3.5.11). 503 всё равно несёт ok=true и HealthReadyData."""
        return await self._request("GET", "/health/ready", accepted_statuses=(503,))

    async def get_system_info(self) -> dict:
        return await self._request("GET", "/system/info")

    async def get_stats_summary(self) -> dict:
        return await self._request("GET", "/stats/summary")

    async def get_stats_zero_all(self) -> dict:
        """GET /v1/stats/zero/all (3.5.11)."""
        return await self._request("GET", "/stats/zero/all")

    async def get_stats_minimal_all(self) -> dict:
        """GET /v1/stats/minimal/all (3.5.11)."""
        return await self._request("GET", "/stats/minimal/all")

    async def get_stats_users_active_ips(self) -> list:
        """GET /v1/stats/users/active-ips (3.5.11)."""
        result = await self._request("GET", "/stats/users/active-ips")
        return result if isinstance(result, list) else []

    async def get_runtime_gates(self) -> dict:
        return await self._request("GET", "/runtime/gates")

    async def get_runtime_initialization(self) -> dict:
        return await self._request("GET", "/runtime/initialization")

    async def get_security_posture(self) -> dict:
        return await self._request("GET", "/security/posture")

    async def get_security_whitelist(self) -> dict:
        return await self._request("GET", "/security/whitelist")

    async def get_limits_effective(self) -> dict:
        return await self._request("GET", "/limits/effective")

    async def get_stats_upstreams(self) -> dict:
        return await self._request("GET", "/stats/upstreams")

    async def get_stats_dcs(self) -> dict:
        return await self._request("GET", "/stats/dcs")

    async def get_stats_me_writers(self) -> dict:
        return await self._request("GET", "/stats/me-writers")

    async def get_runtime_me_quality(self) -> dict:
        return await self._request("GET", "/runtime/me_quality")

    async def get_runtime_me_pool_state(self) -> dict:
        """GET /v1/runtime/me_pool_state (3.5.11)."""
        return await self._request("GET", "/runtime/me_pool_state")

    async def get_runtime_nat_stun(self) -> dict:
        """GET /v1/runtime/nat_stun (3.5.11)."""
        return await self._request("GET", "/runtime/nat_stun")

    async def get_runtime_me_selftest(self) -> dict:
        """GET /v1/runtime/me-selftest (3.5.11)."""
        return await self._request("GET", "/runtime/me-selftest")

    async def get_runtime_upstream_quality(self) -> dict:
        return await self._request("GET", "/runtime/upstream_quality")

    async def get_runtime_events(self, limit: int = 20) -> dict:
        return await self._request("GET", f"/runtime/events/recent?limit={limit}")

    async def get_runtime_connections(self) -> dict:
        return await self._request("GET", "/runtime/connections/summary")

    async def get_users(self) -> list:
        result = await self._request("GET", "/users")
        return result if isinstance(result, list) else []

    async def get_user(self, username: str) -> dict:
        return await self._request("GET", f"/users/{username}")

    async def get_users_quota(self) -> dict:
        """GET /v1/stats/users/quota — сводка использования квот (3.4.12+, путь изменён в 3.4.13)"""
        return await self._request("GET", "/stats/users/quota")

    async def create_user(self, payload: dict) -> dict:
        return await self._request("POST", "/users", json=payload)

    async def patch_user(self, username: str, payload: dict) -> dict:
        return await self._request("PATCH", f"/users/{username}", json=payload)

    async def rotate_secret(self, username: str, secret: str) -> dict:
        """POST /v1/users/{username}/rotate-secret (3.5.11).

        Смена секрета идёт этим вызовом: он обновляет admission identity
        и WEB capability. Ответ — CreateUserResponse {user, secret}.
        """
        return await self._request(
            "POST",
            f"/users/{username}/rotate-secret",
            json={"secret": secret},
        )

    async def enable_user(self, username: str) -> dict:
        """POST /v1/users/{username}/enable (3.4.14+)"""
        return await self._request("POST", f"/users/{username}/enable")

    async def disable_user(self, username: str) -> dict:
        """POST /v1/users/{username}/disable (3.4.14+)"""
        return await self._request("POST", f"/users/{username}/disable")

    async def delete_user(self, username: str) -> Any:
        return await self._request("DELETE", f"/users/{username}")

    async def reset_user_quota(self, username: str) -> dict:
        """POST /v1/users/{username}/reset-quota (3.4.11+)"""
        return await self._request("POST", f"/users/{username}/reset-quota")

    async def get_config(self) -> dict:
        """GET /v1/config (3.4.16+)"""
        return await self._request("GET", "/config", include_revision=True)

    async def get_capabilities(self) -> dict:
        return await self._request("GET", "/capabilities", include_revision=True)

    async def get_config_schema(self) -> dict:
        return await self._request("GET", "/config/schema", include_revision=True)

    async def get_config_state(self, sections: str = "") -> dict:
        return await self._request(
            "GET", "/config/state", params={"sections": sections} if sections else None,
            include_revision=True,
        )

    async def validate_config(
        self, payload: dict, *, if_match: str = "", if_runtime_match: str = "",
    ) -> dict:
        return await self._request(
            "POST", "/config/validate", json=payload, if_match=if_match,
            if_runtime_match=if_runtime_match, include_revision=True,
            timeout=aiohttp.ClientTimeout(total=35, connect=3),
        )

    async def get_access_policy(self) -> dict:
        return await self._request("GET", "/access/policy", include_revision=True)

    async def patch_access_policy(
        self, payload: dict, *, if_match: str, if_runtime_match: str,
    ) -> dict:
        return await self._request(
            "PATCH", "/access/policy", json=payload, if_match=if_match,
            if_runtime_match=if_runtime_match, include_revision=True,
        )

    async def patch_config(self, payload: dict, if_match: str = "", reload: str = "") -> dict:
        """PATCH /v1/config (3.4.16+). reload: 'instant' или 'drain' (3.4.25+)"""
        path = "/config"
        if reload:
            path += f"?reload={reload}"
        return await self._request("PATCH", path, json=payload, if_match=if_match or None)

    async def system_reload(
        self, mode: str = "instant", failure_policy: str = "keep_new", timeout_secs: int = 30,
        *, if_match: str = "",
    ) -> dict:
        """POST /v1/system/reload (3.4.25+) — runtime reload без перезапуска процесса"""
        body = {"mode": mode, "failure_policy": failure_policy}
        if mode == "drain":
            body["timeout_secs"] = timeout_secs
        return await self._request("POST", "/system/reload", json=body, if_match=if_match)

    async def get_reload_status(self, reload_id: int) -> dict:
        """GET /v1/system/reload/{id} (3.4.25+) — статус reload операции"""
        return await self._request("GET", f"/system/reload/{reload_id}")

    async def get_runtime_tls_fingerprints(self, limit: int = 100) -> dict:
        """GET /v1/runtime/tls-fingerprints?limit=N (3.4.14+)"""
        return await self._request("GET", f"/runtime/tls-fingerprints?limit={limit}")

    # ─── WEB Proxy endpoints ───────────────────────────────────────────────────

    async def get_web_status(self) -> dict:
        """GET /v1/runtime/web/status — WEB runtime lifecycle и статус"""
        return await self._request("GET", "/runtime/web/status")

    async def get_web_sessions(self, limit: int = 50, user: str = "", host: str = "",
                                carrier: str = "", state: str = "",
                                cursor: str = "") -> dict:
        """GET /v1/runtime/web/sessions — список активных WEB-сессий"""
        params = [f"limit={min(limit, 200)}"]
        if user:
            params.append(f"user={user}")
        if host:
            params.append(f"host={host}")
        if carrier:
            params.append(f"carrier={carrier}")
        if state:
            params.append(f"state={state}")
        if cursor:
            params.append(f"cursor={cursor}")
        qs = "&".join(params)
        return await self._request("GET", f"/runtime/web/sessions?{qs}")

    async def get_web_session(self, session_ref: str) -> dict:
        """GET /v1/runtime/web/sessions/{session_ref} — детали одной сессии"""
        return await self._request("GET", f"/runtime/web/sessions/{session_ref}", accepted_statuses=(410,))

    async def close_web_sessions(self, runtime_instance: str, selector: dict) -> dict:
        """POST /v1/runtime/web/sessions/close — закрыть сессии"""
        body = {"runtime_instance": runtime_instance, "selector": selector}
        return await self._request("POST", "/runtime/web/sessions/close", json=body)

    async def get_web_operation(self, operation_id: str) -> dict:
        """GET /v1/runtime/web/operations/{operation_id} — статус операции закрытия"""
        return await self._request("GET", f"/runtime/web/operations/{operation_id}")

    async def clear_web_debug(self, runtime_instance: str) -> dict:
        """POST /v1/runtime/web/debug/clear — очистить debug-записи"""
        return await self._request("POST", "/runtime/web/debug/clear",
                                   json={"runtime_instance": runtime_instance})

    async def reset_web_carrier_learning(self, runtime_instance: str) -> dict:
        """POST /v1/runtime/web/carrier-learning/reset — сбросить carrier learning"""
        return await self._request("POST", "/runtime/web/carrier-learning/reset",
                                   json={"runtime_instance": runtime_instance})

    async def web_lifecycle_pause(self, runtime_instance: str) -> dict:
        """POST /v1/runtime/web/lifecycle/pause — пауза WEB admission"""
        return await self._request("POST", "/runtime/web/lifecycle/pause",
                                   json={"runtime_instance": runtime_instance})

    async def web_lifecycle_drain(self, runtime_instance: str, timeout_secs: int = 30) -> dict:
        """POST /v1/runtime/web/lifecycle/drain — graceful drain с таймаутом"""
        return await self._request("POST", "/runtime/web/lifecycle/drain",
                                   json={"runtime_instance": runtime_instance,
                                         "timeout_secs": timeout_secs})

    async def web_lifecycle_resume(self, runtime_instance: str) -> dict:
        """POST /v1/runtime/web/lifecycle/resume — отмена drain, открытие admission"""
        return await self._request("POST", "/runtime/web/lifecycle/resume",
                                   json={"runtime_instance": runtime_instance})

    async def ping(self) -> bool:
        try:
            await self.get_health()
            return True
        except Exception:
            return False


# ─── Кластерные операции ─────────────────────────────────────────────────────

@dataclass
class NodeResult:
    """Результат операции на одном узле кластера."""
    server_name: str
    ok: bool
    data: Any = None
    error: str = ""


async def cluster_read(servers: list, method_name: str, *args, **kwargs) -> Any:
    """
    Читает данные с первого доступного узла кластера.
    servers: list[ServerConfig]
    """
    last_error = None
    for srv in servers:
        try:
            client = TelemetClient(srv.url, srv.auth_header)
            method = getattr(client, method_name)
            return await method(*args, **kwargs)
        except ApiError as e:
            last_error = e
            continue
    raise last_error or ApiError("unreachable", "Все узлы кластера недоступны")


async def cluster_write(
    servers: list,
    method_name: str,
    *args,
    **kwargs,
) -> list[NodeResult]:
    """
    Выполняет write-операцию параллельно на всех узлах кластера.
    Возвращает список NodeResult — успех/ошибка по каждому узлу.
    servers: list[ServerConfig]
    """
    async def _call_one(srv) -> NodeResult:
        try:
            client = TelemetClient(srv.url, srv.auth_header)
            method = getattr(client, method_name)
            data = await method(*args, **kwargs)
            return NodeResult(server_name=srv.name, ok=True, data=data)
        except ApiError as e:
            return NodeResult(server_name=srv.name, ok=False, error=f"{e.code}: {e.message}")
        except Exception as e:
            return NodeResult(server_name=srv.name, ok=False, error=str(e)[:100])

    results = await asyncio.gather(*[_call_one(srv) for srv in servers])
    return list(results)


async def cluster_users_with_nodes(servers: list) -> list[dict]:
    """
    Получает список пользователей и добавляет информацию о том,
    на каком узле кластера активны соединения.
    Возвращает пользователей с полем '_nodes': {'HA_A': conns, 'HA_B': conns}
    IP-адреса объединяются с всех узлов.
    """
    async def _get_users_from(srv) -> tuple[str, list]:
        try:
            client = TelemetClient(srv.url, srv.auth_header)
            users = await client.get_users()
            return srv.name, users
        except Exception:
            return srv.name, []

    # Параллельно опрашиваем все узлы
    results = await asyncio.gather(*[_get_users_from(srv) for srv in servers])

    users_by_name: dict[str, dict] = {}
    for srv_name, users in results:
        for u in users:
            username = u["username"]
            if username not in users_by_name:
                users_by_name[username] = dict(u)
                users_by_name[username]["_nodes"] = {}
                users_by_name[username]["_all_ips"] = set()

            conns = u.get("current_connections", 0)
            users_by_name[username]["_nodes"][srv_name] = conns

            # Суммируем соединения по всем узлам
            users_by_name[username]["current_connections"] = sum(
                users_by_name[username]["_nodes"].values()
            )

            # Объединяем IP-адреса со всех узлов
            ip_list = u.get("active_unique_ips_list", [])
            users_by_name[username]["_all_ips"].update(ip_list)

            # Суммируем active_unique_ips — берём максимум между узлами
            # (один клиент не может быть на двух узлах с разных IP одновременно)
            cur_ips = users_by_name[username].get("active_unique_ips", 0)
            node_ips = u.get("active_unique_ips", 0)
            users_by_name[username]["active_unique_ips"] = max(cur_ips, node_ips)

            # recent_unique_ips — берём максимум
            cur_recent = users_by_name[username].get("recent_unique_ips", 0)
            node_recent = u.get("recent_unique_ips", 0)
            users_by_name[username]["recent_unique_ips"] = max(cur_recent, node_recent)

    # Финализируем IP-листы
    for username, u in users_by_name.items():
        all_ips = list(u.pop("_all_ips", set()))
        u["active_unique_ips_list"] = all_ips
        # Если агрегированный список длиннее — обновляем счётчик
        if len(all_ips) > u.get("active_unique_ips", 0):
            u["active_unique_ips"] = len(all_ips)

    return list(users_by_name.values())
