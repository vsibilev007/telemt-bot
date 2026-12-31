import asyncio
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp

from api_client import ApiError, TelemetClient, _get_session, close_http_sessions
from control_handlers import cb_api_policy, cmd_api
from formatters import format_zero_all
from handlers import cmd_reload_status, fsm_config_edit_value
from i18n import t
import scheduler


def response(payload, status=200):
    context = MagicMock()
    context.__aenter__.return_value = SimpleNamespace(
        status=status, json=AsyncMock(return_value=payload),
    )
    return context


class ClientTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = TelemetClient("http://telemt:9091", "Bearer test")
        self.request = MagicMock()
        self.enterContext(patch("api_client._get_session", return_value=SimpleNamespace(
            request=self.request,
        )))
        self.enterContext(patch("api_client._get_semaphore", return_value=asyncio.Semaphore()))

    async def test_config_preserves_revision_for_the_next_write(self):
        self.request.side_effect = [
            response({"ok": True, "data": {"general": {}}, "revision": "old"}),
            response({"ok": True, "data": {}, "revision": "new"}),
        ]
        config = await self.client.get_config()
        await self.client.patch_config({"general": {"log_level": "normal"}}, config["revision"])
        assert self.request.call_args.kwargs["headers"]["If-Match"] == "old"
        assert not self.request.call_args.kwargs["allow_redirects"]

    async def test_get_retries_one_disconnect(self):
        self.request.side_effect = [
            aiohttp.ServerDisconnectedError(),
            response({"ok": True, "data": {"ready": False}}, status=503),
        ]
        assert await self.client.get_health_ready() == {"ready": False}
        assert self.request.call_count == 2

    async def test_writes_are_not_repeated_after_disconnect(self):
        for method, args in (
            (self.client.create_user, ({"username": "alice"},)),
            (self.client.delete_user, ("alice",)),
            (self.client.reset_user_quota, ("alice",)),
        ):
            with self.subTest(method=method):
                self.request.reset_mock()
                self.request.side_effect = aiohttp.ServerDisconnectedError()
                with self.assertRaises(ApiError):
                    await method(*args)
                self.request.assert_called_once()

    async def test_non_json_success_status_is_an_api_error(self):
        self.request.return_value = response(None)
        self.request.return_value.__aenter__.return_value.json.side_effect = ValueError()
        with self.assertRaises(ApiError) as failure:
            await self.client.get_capabilities()
        assert failure.exception.code == "invalid_response"

    async def test_policy_patch_sends_both_preconditions_and_explicit_null(self):
        self.request.return_value = response({"ok": True, "data": {}, "revision": "new"})
        payload = {"cidr_rate_limits": {"192.0.2.0/24": None}}
        result = await self.client.patch_access_policy(
            payload, if_match="source", if_runtime_match="publication",
        )
        assert result["revision"] == "new"
        sent = self.request.call_args.kwargs
        assert sent["json"] == payload
        assert sent["headers"]["If-Match"] == "source"
        assert sent["headers"]["If-Runtime-Match"] == "publication"


    async def test_preflight_sends_a_patch_without_calling_the_write_route(self):
        self.request.return_value = response({"ok": True, "data": {"valid": True}})
        payload = {"general": {"log_level": "normal"}}
        assert (await self.client.validate_config(payload))["valid"]
        assert self.request.call_args.args == ("POST", "http://telemt:9091/v1/config/validate")
        assert self.request.call_args.kwargs["json"] == payload


class TransportTests(IsolatedAsyncioTestCase):
    async def test_aiohttp_does_not_retry_writes_internally(self):
        self.addAsyncCleanup(close_http_sessions)
        session = _get_session("http://telemt:9091")
        assert not session._retry_connection


class HandlerTests(IsolatedAsyncioTestCase):
    async def test_schema_filter_keeps_the_requested_section_and_metadata(self):
        client = SimpleNamespace(get_config_schema=AsyncMock(return_value={
            "schema_version": 1,
            "fields": [
                {"path": "server.client_mss_prefix"},
                {"path": "server.listeners[].ip"},
                {"path": "server_extra.ignored"},
            ],
        }))
        message = SimpleNamespace(
            from_user=SimpleNamespace(id=1), answer=AsyncMock(), answer_document=AsyncMock(),
        )
        with patch("control_handlers.get_client", return_value=(client, SimpleNamespace(name="node"))):
            await cmd_api(message, SimpleNamespace(args="schema server"), None, None)
            attachment = message.answer_document.call_args.args[0]
            assert b"server.client_mss_prefix" in attachment.data
            assert b"server.listeners[].ip" in attachment.data
            assert b"schema_version" in attachment.data
            assert b"server_extra" not in attachment.data
            await cmd_api(message, SimpleNamespace(args="schema server.missing"), None, None)
            message.answer_document.assert_awaited_once()
            assert "server.missing" in message.answer.call_args.args[0]

    async def test_reload_status_only_displays_retirement_for_matching_sample(self):
        state = {
            "reload_observation": "sampled",
            "reload": {
                "reload_id": 7, "phase": "succeeded",
                "retiring_generation": 1, "retirement": "cleanup_timeout",
            },
        }
        client = SimpleNamespace(
            get_reload_status=AsyncMock(return_value={
                "state": "succeeded", "mode": "drain", "target_generation": 2,
                "warnings": ["scope <test>"],
            }),
            get_config_state=AsyncMock(return_value=state),
        )
        message = SimpleNamespace(
            from_user=SimpleNamespace(id=1), text="/reload_status 7", answer=AsyncMock(),
        )
        config = SimpleNamespace(lite_mode=False)
        with patch("handlers.get_client", return_value=(client, None)), patch(
            "handlers.t", side_effect=lambda key, **values: f"{key} {values}",
        ):
            await cmd_reload_status(message, config)
            text = message.answer.call_args.args[0]
            assert "h.reload.retirement_cleanup_timeout" in text
            assert "scope &lt;test&gt;" in text
            client.get_config_state.assert_awaited_once_with("root")

            state["reload"]["reload_id"] = 8
            await cmd_reload_status(message, config)
            assert "h.reload.retirement" not in message.answer.call_args.args[0]

            state["reload"]["reload_id"] = 7
            state["reload"]["phase"] = "draining"
            await cmd_reload_status(message, config)
            assert "h.reload.retirement" not in message.answer.call_args.args[0]

            client.get_config_state.side_effect = ApiError("not_found", "Missing route", 404)
            await cmd_reload_status(message, config)
            assert "succeeded" in message.answer.call_args.args[0]
            assert "h.reload.retirement" not in message.answer.call_args.args[0]

    async def test_config_entry_keeps_the_revision_from_the_edit_prompt(self):
        client = SimpleNamespace(base_url="http://telemt", patch_config=AsyncMock(return_value={}))
        state = SimpleNamespace(
            get_data=AsyncMock(return_value={
                "section": "general", "field": "log_level",
                "revision": "observed", "server_url": "http://telemt",
            }),
            clear=AsyncMock(),
        )
        message = SimpleNamespace(from_user=SimpleNamespace(id=1), text="normal", answer=AsyncMock())
        with patch("handlers.get_client", return_value=(client, None)):
            await fsm_config_edit_value(message, state, None)
            client.patch_config.assert_awaited_once_with(
                {"general": {"log_level": "normal"}}, if_match="observed",
            )
            client.base_url = "http://another-node"
            await fsm_config_edit_value(message, state, None)
            client.patch_config.assert_awaited_once()

    async def test_policy_write_requires_confirmation_and_consumes_it(self):
        client = SimpleNamespace(
            base_url="http://telemt",
            get_access_policy=AsyncMock(return_value={
                "revision": "source", "runtime": {"runtime_match": "publication"},
            }),
            patch_access_policy=AsyncMock(return_value={}),
        )
        server = SimpleNamespace(name="node")
        stored = {}

        async def update_data(**updates):
            stored.update(updates)

        state = SimpleNamespace(update_data=update_data, get_data=AsyncMock(return_value=stored))
        user = SimpleNamespace(id=1)
        message = SimpleNamespace(
            from_user=user, answer=AsyncMock(), answer_document=AsyncMock(),
            edit_reply_markup=AsyncMock(),
        )
        command = SimpleNamespace(args='policy-set {"user_max_tcp_conns_global_each": 12}')
        with patch("control_handlers.get_client", return_value=(client, server)):
            await cmd_api(message, command, state, None)
            client.patch_access_policy.assert_not_awaited()
            button = message.answer.call_args.kwargs["reply_markup"].inline_keyboard[0][0]
            callback = SimpleNamespace(
                data=button.callback_data, message=message, from_user=user, answer=AsyncMock(),
            )
            await cb_api_policy(callback, state, None)
            await cb_api_policy(callback, state, None)
        client.patch_access_policy.assert_awaited_once_with(
            {"user_max_tcp_conns_global_each": 12},
            if_match="source", if_runtime_match="publication",
        )


def test_lite_scheduler_registers_only_heartbeat():
    timer = MagicMock()
    with patch.object(scheduler, "AsyncIOScheduler", return_value=timer), patch.multiple(
        scheduler, _scheduler=None, _bot=None, _config=None,
    ):
        scheduler.setup(None, SimpleNamespace(lite_mode=True))
    assert [call.kwargs["id"] for call in timer.add_job.call_args_list] == ["heartbeat"]


def test_zero_counters_distinguish_missing_permit_timeouts_from_zero():
    line = t("fmt.zero.permit_timeouts", count="0")
    assert line not in format_zero_all({"core": {}})
    assert line in format_zero_all({"core": {"accept_permit_timeout_total": 0}})
    assert t("fmt.zero.permit_timeouts", count="1,234") in format_zero_all(
        {"core": {"accept_permit_timeout_total": 1234}}
    )
