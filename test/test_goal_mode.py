"""Run with python -m unittest test.test_goal_mode in a disposable bot image."""
import os
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, patch

from utils.goal_mode import goals_enabled, moved


class GoalMode(IsolatedAsyncioTestCase):
    def setUp(self):
        env = patch.dict(os.environ, {
            "ENV_MODE": "dev", "BEN_ID": "1", "TELEGRAM_API_KEY": "1:test",
            "OPENAI_API_KEY": "test", "OPENROUTER_API_KEY": "test", "MANON_GOALS_ENABLED": "false",
        })
        env.start()
        self.addCleanup(env.stop)
        import main
        self.bot = main

    def handlers(self):
        app = MagicMock()
        self.bot.register_handlers(app)
        return [call.args[0] for call in app.add_handler.call_args_list]

    async def test_commands_and_old_buttons(self):
        from telegram.ext import CommandHandler, CallbackQueryHandler, MessageHandler
        handlers = self.handlers()
        commands = {c: h.callback for h in handlers if isinstance(h, CommandHandler) for c in h.commands}
        for c in ("stats", "today", "morgen", "wassup", "24hs", "expired", "smarter"):
            self.assertIs(commands[c], moved)
        for c in ("library", "stopwatch", "btc", "btc_alert", "door", "home", "translate", "diary", "pro"):
            self.assertIsNot(commands[c], moved)
        self.assertEqual(sum(isinstance(h, MessageHandler) and h.callback is moved for h in handlers), 4)
        buttons = [h for h in handlers if isinstance(h, CallbackQueryHandler)]
        for h in buttons:
            if "lib_" in h.pattern.pattern or "delete_message" in h.pattern.pattern:
                self.assertIsNot(h.callback, moved)
            else:
                self.assertIs(h.callback, moved)
        query = AsyncMock()
        await moved(SimpleNamespace(callback_query=query), None)
        query.answer.assert_awaited_once()
        del os.environ["MANON_GOALS_ENABLED"]
        self.assertTrue(goals_enabled())
        self.assertFalse(any(h.callback is moved for h in self.handlers()))
        os.environ["MANON_GOALS_ENABLED"] = "typo"
        self.assertFalse(goals_enabled())

    async def test_no_startup_catchup_or_goal_jobs(self):
        main = self.bot
        scheduler = MagicMock(running=False)
        app = MagicMock()
        monitor = AsyncMock()
        with patch.multiple(main, scheduler=scheduler, setup_database=AsyncMock(),
                            monitor_btc_price=monitor, setup_morning_message_scheduler=MagicMock(),
                            setup_evening_message_scheduler=MagicMock(), check_upcoming_reminders=AsyncMock(),
                            archive_stale_overdue_goals=AsyncMock()), patch.object(main.Database, "initialize", AsyncMock()):
            await main.setup(app)
            scheduler.start.assert_called_once()
            scheduler.add_job.assert_called_once()
            self.assertEqual(scheduler.add_job.call_args.kwargs["id"], "weekly_library_pick")
            monitor.assert_called_once()
            main.setup_morning_message_scheduler.assert_not_called()
            main.setup_evening_message_scheduler.assert_not_called()
            main.check_upcoming_reminders.assert_not_awaited()
            main.archive_stale_overdue_goals.assert_not_awaited()
            os.environ["MANON_GOALS_ENABLED"] = "true"
            await main.setup(app)
            main.setup_morning_message_scheduler.assert_called_once()
            main.setup_evening_message_scheduler.assert_called_once()
            main.check_upcoming_reminders.assert_awaited_once()
            main.archive_stale_overdue_goals.assert_awaited_once()
            self.assertEqual(scheduler.add_job.call_count, 6)

    async def test_requests_and_agent_tools(self):
        from features.agent.tools import create_agent_tools
        from LLMs import orchestration
        from utils.triggers import handle_preset_triggers
        update = MagicMock(callback_query=None)
        reply = update.effective_message.reply_text = AsyncMock()
        with patch.object(orchestration, "get_user_message", return_value="request"), patch.multiple(
                orchestration, reminder_setting=AsyncMock(), handle_goal_classification=AsyncMock()):
            for name in ("Goals", "Reminders"):
                await orchestration.process_classification_result(update, None, dict(
                    user_message_language="English", classification=name))
            orchestration.handle_goal_classification.assert_not_awaited()
            orchestration.reminder_setting.assert_not_awaited()
        for word in ("gm", "gn", "resolve", "dailystats"):
            self.assertTrue(await handle_preset_triggers(update, None, word))
        self.assertEqual(reply.await_count, 6)
        self.assertEqual({t.name for t in create_agent_tools(1, 1)}, {"get_weather_tool", "get_btc_price_tool"})

    async def test_api_cannot_open(self):
        from api import server
        with patch.object(server.Database, "initialize", AsyncMock()) as connect:
            await server.serve()
            connect.assert_not_awaited()
            with self.assertRaises(RuntimeError):
                server.create_app()
