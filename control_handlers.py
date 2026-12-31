"""Administrative Control API commands for the selected Telemt node."""

import json
from secrets import token_urlsafe

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.filters.command import CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from api_client import ApiError
from config import Config
from i18n import t
from session import get_client

router = Router()
_READ_COMMANDS = {
    "capabilities": "get_capabilities",
    "schema": "get_config_schema",
    "state": "get_config_state",
    "policy": "get_access_policy",
}


async def _send_json(message: Message, name: str, data: dict, caption: str):
    body = json.dumps(data, ensure_ascii=False, indent=2).encode()
    await message.answer_document(
        BufferedInputFile(body, filename=f"telemt-{name}.json"),
        caption=caption[:1024],
        parse_mode=None,
    )


def _api_error(error: ApiError) -> str:
    if error.status in (404, 405):
        return t("h.control.unsupported")
    if error.code in ("revision_conflict", "runtime_conflict"):
        return t("h.control.refresh")
    return str(error)[:3500]


@router.message(Command("api"), F.chat.type == "private")
async def cmd_api(message: Message, command: CommandObject, state: FSMContext, config: Config):
    action, _, args = (command.args or "").strip().partition(" ")
    args = args.strip()
    if action not in (*_READ_COMMANDS, "validate", "policy-set"):
        await message.answer(t("h.control.usage"), parse_mode=None)
        return
    if args and action in ("capabilities", "policy"):
        await message.answer(t("h.control.usage"), parse_mode=None)
        return

    patch = {}
    if action in ("validate", "policy-set"):
        try:
            patch = json.loads(args)
        except (ValueError, RecursionError):
            pass
        if not isinstance(patch, dict) or not patch:
            await message.answer(t("h.control.json_required"))
            return

    client, server = await get_client(message.from_user.id, config)
    try:
        if action in _READ_COMMANDS:
            method = getattr(client, _READ_COMMANDS[action])
            data = await method(args) if action == "state" else await method()
            if action == "schema" and args:
                prefix = (f"{args}.", f"{args}[]")
                fields = [
                    field for field in data.get("fields", [])
                    if field["path"] == args or field["path"].startswith(prefix)
                ]
                if not fields:
                    await message.answer(t("h.control.schema_no_match", path=args), parse_mode=None)
                    return
                data = {**data, "fields": fields}
        elif action == "validate":
            data = await client.validate_config(patch)
        else:
            policy = await client.get_access_policy()
            revision = policy.get("revision")
            runtime_match = (policy.get("runtime") or {}).get("runtime_match")
            if not revision or not runtime_match:
                await message.answer(t("h.control.refresh"))
                return
            token = token_urlsafe(12)
            await state.update_data(
                access_policy={
                    "token": token,
                    "server": server.name,
                    "url": client.base_url,
                    "revision": revision,
                    "runtime_match": runtime_match,
                    "patch": patch,
                }
            )
            keyboard = InlineKeyboardBuilder()
            keyboard.button(text=t("h.control.apply"), callback_data=f"api-policy:apply:{token}")
            keyboard.button(text=t("h.control.cancel"), callback_data=f"api-policy:cancel:{token}")
            await message.answer(
                t("h.control.confirm", server=server.name),
                reply_markup=keyboard.as_markup(),
                parse_mode=None,
            )
            return
    except ApiError as error:
        await message.answer(_api_error(error), parse_mode=None)
        return

    await _send_json(message, action, data, t("h.control.result", server=server.name))


@router.callback_query(F.data.startswith("api-policy:"), F.message.chat.type == "private")
async def cb_api_policy(cq: CallbackQuery, state: FSMContext, config: Config):
    _, action, token = cq.data.split(":", 2)
    if action not in ("apply", "cancel"):
        await cq.answer()
        return
    pending = (await state.get_data()).get("access_policy")
    if not pending or pending["token"] != token:
        await cq.answer(t("h.control.refresh"), show_alert=True)
        return

    await state.update_data(access_policy=None)
    await cq.message.edit_reply_markup(reply_markup=None)
    if action == "cancel":
        await cq.answer(t("h.control.cancelled"))
        return

    client, server = await get_client(cq.from_user.id, config)
    if (server.name, client.base_url) != (pending["server"], pending["url"]):
        await cq.answer(t("h.control.refresh"), show_alert=True)
        return

    await cq.answer()
    try:
        result = await client.patch_access_policy(
            pending["patch"], if_match=pending["revision"],
            if_runtime_match=pending["runtime_match"],
        )
    except ApiError as error:
        await cq.message.answer(_api_error(error), parse_mode=None)
        return
    await _send_json(cq.message, "policy", result, t("h.control.policy_saved", server=server.name))
