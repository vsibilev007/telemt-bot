import re
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock
from xml.etree import ElementTree

from bot import setup_bot_menu
from handlers import cmd_help
from i18n import get_lang, set_lang, t


class HelpTests(IsolatedAsyncioTestCase):
    async def test_help_and_telegram_menu(self):
        self.addCleanup(set_lang, get_lang())
        common = {"menu", "status", "help", "api", "adduser", "find", "id"}
        full = {"alerts", "alert_log", "check", "reload", "reload_status"}
        for lang in ("ru", "en"):
            set_lang(lang)
            for lite in (False, True):
                with self.subTest(lang=lang, lite=lite):
                    config = SimpleNamespace(lite_mode=lite)
                    bot, message = AsyncMock(), AsyncMock()
                    await setup_bot_menu(bot, config)
                    await cmd_help(message, config)
                    commands = bot.set_my_commands.await_args.args[0]
                    names = {cmd.command for cmd in commands}
                    self.assertEqual(names, common if lite else common | full)
                    self.assertEqual(len(commands), len(names))
                    for cmd in commands:
                        self.assertEqual(cmd.description, t("cmd." + cmd.command))
                    message.answer.assert_awaited_once()
                    markup = message.answer.await_args.args[0]
                    root = ElementTree.fromstring(f"<root>{markup}</root>")
                    text = "".join(root.itertext())
                    self.assertLessEqual(len(text.encode("utf-16-le")) // 2, 4096)
                    documented = set(re.findall(r"^/(\w+)", text, re.MULTILINE))
                    contextual = {"start"} if lite else {"start", "skip"}
                    self.assertEqual(documented, names | contextual)
                    self.assertIn(t("h.control.usage"), text)
                    self.assertIn("/api schema server.client_mss_prefix", text)
                    self.assertIn("accept_permit_timeout_total", text)
                    if not lite:
                        self.assertIn("/reload_status 7", text)
                        self.assertIn("Middle-End", text)
