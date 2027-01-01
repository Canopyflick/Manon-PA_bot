# main.py
import asyncio
from telegram.ext import ApplicationBuilder, MessageHandler, filters, CommandHandler, CallbackQueryHandler, ExtBot
from datetime import datetime

from features.evening_message.scheduler import setup_evening_message_scheduler
from features.morning_message.scheduler import setup_morning_message_scheduler
from utils.environment_vars import ENV_VARS, is_running_dev
from utils.goal_mode import goals_enabled, goal_handler
from utils.helpers import BERLIN_TZ
from features.bitcoin.monitoring import monitor_btc_price
from logger.logger import configure_logging
from utils.session_avatar import PA
from utils.db import setup_database, Database
from utils.scheduler import (
    scheduler,
    CronTrigger,
    fail_goals_warning,
    archive_stale_overdue_goals,
    GOAL_ARCHIVAL_HOUR,
    GOAL_ARCHIVAL_MINUTE,
)
# from features.goals.morning_message import send_morning_message
from features.reminders.reminders import check_upcoming_reminders
from features.stats.stats_manager import StatsManager

print(f"\n... STARTING ... {PA} \n")

logger = configure_logging()

# Global bot instance
global_bot: ExtBot = None




# Function to reset stuff that is in context or something, ie temporary memory that is lost when the bot reboots
async def reset_things_on_startup():
    logger.info(f"🕳️ Reset ... Nothing Yet (placeholder)")


# Set up the database and environment
async def initialize_environment(app):
    try:
        # Initialize database tables
        await setup_database()
        await reset_things_on_startup()
        if goals_enabled():
            await check_upcoming_reminders(app.bot)     # for any reminders that were scheduled for today at midnight, and were lost upon reboot
            await archive_stale_overdue_goals(app.bot)  # catch goals that missed the daily 11:11 archival job
        logger.info("Environment initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing environment: {e}")
        raise
    

# Retrieve the bot token based on the environment
def get_bot_token() -> str:
    return ENV_VARS.TELEGRAM_API_KEY

async def reply_when_handler_crashes(update, context):
    """A command that crashes should still get a reply in the chat."""
    logger.error("Unhandled handler error: %s", context.error, exc_info=context.error)
    message = update.effective_message if update else None
    if message is None:
        return
    try:
        await message.reply_text("I hit an error handling that and couldn't finish. Try again.")
    except Exception:
        logger.exception("Could not send handler error reply")


# Register bot commands and handlers
def register_handlers(application):
    from leftovers.commands import (
        wow_command, translate_command, profile_command, overdue_command,
        today_command, twenty_four_hours_command
    )
    from features.goals.commands import tomorrow_command
    from features.obsidian.command import diary_command
    from features.bitcoin.command import bitcoin_command, btc_command, btc_alert_command
    from LLMs.commands import smarter_command
    from LLMs.commands import pro_command
    from features.diceroll.command import dice_command
    from features.start.command import start_command
    from features.stats.command import stats_command
    from features.stopwatch.command import tea_command, stop_timers_command
    from features.help.command import help_command
    from features.stopwatch.command import stopwatch_command
    from features.wassup.command import wassup_command
    from features.library.handlers import (
        library_command,
        handle_library_callback,
        handle_library_report,
    )
    from utils.version_command import version_command
    application.add_handler(CommandHandler(["wassup", "hey", "hi"], goal_handler(wassup_command)))
    application.add_handler(CommandHandler("library", library_command))
    application.add_handler(CommandHandler(["start", "begroeting", "begin"], start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", goal_handler(stats_command)))
    application.add_handler(CommandHandler("version", version_command))
    application.add_handler(CommandHandler(["wow", "inspiration", "filosofie", "philosophy"], wow_command))
    application.add_handler(CommandHandler("profile", profile_command))
    application.add_handler(CommandHandler(["stopwatch", "timer"], stopwatch_command))
    application.add_handler(CommandHandler(["stop", "cancel"], stop_timers_command))
    application.add_handler(CommandHandler(["tea"], tea_command))
    application.add_handler(CommandHandler(["dice", "die"], dice_command))
    application.add_handler(CommandHandler(["today", "vandaag"], goal_handler(today_command)))
    application.add_handler(CommandHandler(["24", "24hs"], goal_handler(twenty_four_hours_command)))
    application.add_handler(CommandHandler(["overdue", "expired"], goal_handler(overdue_command)))
    application.add_handler(CommandHandler(["tomorrow", "morgen"], goal_handler(tomorrow_command)))
    application.add_handler(CommandHandler(["diary", "header"], diary_command))
    
    # /btc /bitcoin /btc_alert command handlers
    application.add_handler(CommandHandler("btc", btc_command))
    application.add_handler(CommandHandler("bitcoin", bitcoin_command))
    application.add_handler(CommandHandler("btc_alert", btc_alert_command))
    
    application.add_handler(CommandHandler("smarter", goal_handler(smarter_command)))
    application.add_handler(CommandHandler("pro", pro_command))
    application.add_handler(CommandHandler("translate", translate_command))

    from features.home.command import door_command, home_command, sensors_command
    application.add_handler(CommandHandler("door", door_command))
    application.add_handler(CommandHandler("sensors", sensors_command))
    application.add_handler(CommandHandler("home", home_command))

    # Same commands again when the text has no bot_command entity (Matrix / Element).
    application.add_handler(MessageHandler(
        filters.Regex(r"(?i)^/(?:overdue|expired)(?:@\w+)?(?:\s|$)"),
        goal_handler(overdue_command),
    ))
    application.add_handler(MessageHandler(
        filters.Regex(r"(?i)^/(?:today|vandaag)(?:@\w+)?(?:\s|$)"),
        goal_handler(today_command),
    ))
    application.add_handler(MessageHandler(
        filters.Regex(r"(?i)^/(?:24|24hs)(?:@\w+)?(?:\s|$)"),
        goal_handler(twenty_four_hours_command),
    ))
    application.add_handler(MessageHandler(
        filters.Regex(r"(?i)^/(?:tomorrow|morgen)(?:@\w+)?(?:\s|$)"),
        goal_handler(tomorrow_command),
    ))
    application.add_handler(MessageHandler(
        filters.Regex(r"(?i)^/door(?:@\w+)?(?:\s|$)"),
        door_command,
    ))
    application.add_handler(MessageHandler(
        filters.Regex(r"(?i)^/sensors(?:@\w+)?(?:\s|$)"),
        sensors_command,
    ))
    application.add_handler(MessageHandler(
        filters.Regex(r"(?i)^/home(?:@\w+)?(?:\s+(?:today|week|month))?(?:\s|$)"),
        home_command,
    ))

    application.add_error_handler(reply_when_handler_crashes)
    
    from utils.listener import analyze_any_message, print_edit, analyze_voice_message
    # For any message starting with a digit or colon
    application.add_handler(MessageHandler(filters.Regex(r'^[\d:]'), stopwatch_command))
    # Bind the message analysis to any non-command text messages
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, analyze_any_message))
    # Handler for edited messages
    application.add_handler(MessageHandler(filters.UpdateType.EDITED_MESSAGE & filters.TEXT & ~filters.COMMAND, print_edit))
    # In-chat voice notes are filters.VOICE. Share → Telegram sends an audio
    # message or a document (often .ogg), which that filter does not match.
    shared_audio = filters.Document.AUDIO
    for audio_ext in ("ogg", "opus", "mp3", "m4a", "wav", "flac", "aac", "mpeg", "mpga"):
        shared_audio |= filters.Document.FileExtension(audio_ext)
    application.add_handler(
        MessageHandler(filters.VOICE | filters.AUDIO | shared_audio, analyze_voice_message)
    )

    # Buttons
    from telegram_helpers.delete_message import delete_message
    application.add_handler(CallbackQueryHandler(delete_message, pattern=r"delete_message"))
    
    from features.goals.goals import (
        handle_proposal_change_click,
        accept_goal_proposal,
        reject_goal_proposal,
        revert_optimistic_goal,
        report_goal_progress,
        mark_auto_failed_goal_done,
        archive_open_ended_goal,
    )
    from features.goals.cancel import undo_goal_cancellation
    application.add_handler(CallbackQueryHandler(
        goal_handler(handle_proposal_change_click),
        pattern=r"^(goal_value_up|goal_value_down|penalty_up|penalty_down)_(\d+)$"
        ))
    application.add_handler(CallbackQueryHandler(goal_handler(accept_goal_proposal), pattern=r"^accept_(\d+)$"))
    application.add_handler(CallbackQueryHandler(goal_handler(reject_goal_proposal), pattern=r"^reject_(\d+)$"))
    application.add_handler(CallbackQueryHandler(goal_handler(revert_optimistic_goal), pattern=r"^revert_(\d+)$"))
    application.add_handler(CallbackQueryHandler(goal_handler(undo_goal_cancellation), pattern=r"^uncancel_(\d+)$"))
    application.add_handler(CallbackQueryHandler(goal_handler(mark_auto_failed_goal_done), pattern=r"^markdone_(\d+)$"))
    application.add_handler(CallbackQueryHandler(goal_handler(archive_open_ended_goal), pattern=r"^archivegoal_(\d+)$"))
    application.add_handler(CallbackQueryHandler(goal_handler(report_goal_progress), pattern=r"^(finished|failed)_(\d+)$"))
    application.add_handler(CallbackQueryHandler(
        handle_library_callback,
        pattern=r"^lib_(read|archive|reopen|promote|demote)_(\d+)$",
    ))
    application.add_handler(CallbackQueryHandler(handle_library_report, pattern=r"^lib_report_(\d+)$"))
    application.add_handler(CallbackQueryHandler(goal_handler(report_goal_progress), pattern=r"^postpone_(\d+)_(today|tomorrow)$"))


    
async def setup(application):
    try:
        logger.info("Running setup tasks...")
        now = datetime.now(tz=BERLIN_TZ)        

        logger.info(f"Current time: {now}")
        
        # Initialize the database
        await Database.initialize()
        
        logger.info("Database initialization completed.")

        if goals_enabled():
            # Schedule morning and evening messages
            logger.info("Setting up morning message scheduler...")
            setup_morning_message_scheduler(application.bot)
            logger.info("Morning message scheduler setup completed")

            logger.info("Setting up evening message scheduler...")
            setup_evening_message_scheduler(application.bot)
            logger.info("Evening message scheduler setup completed")

            scheduler.add_job(
                check_upcoming_reminders,
                CronTrigger(hour=0, minute=0),  # Run at midnight
                args=[application.bot],
                misfire_grace_time=7200,
                coalesce=True
            )

            # Warn for goals overdue >24h; automatic archival runs separately at 11:11
            scheduler.add_job(
                fail_goals_warning,
                CronTrigger(hour=17, minute=17),
                args=[application.bot],
                misfire_grace_time=7200,
                coalesce=True
            )

            scheduler.add_job(
                archive_stale_overdue_goals,
                CronTrigger(hour=GOAL_ARCHIVAL_HOUR, minute=GOAL_ARCHIVAL_MINUTE),
                args=[application.bot],
                misfire_grace_time=7200,
                coalesce=True
            )

            scheduler.add_job(
                StatsManager.update_daily_stats,
                CronTrigger(hour=0, minute=1),  # Run at 00:01
                misfire_grace_time=7200,
                coalesce=True
            )
        else:
            logger.info("Goal processing disabled. Library and non-goal services remain active.")

        from features.library.handlers import send_weekly_library_pick
        scheduler.add_job(
            send_weekly_library_pick,
            CronTrigger(day_of_week="fri", hour=17, minute=17, timezone=BERLIN_TZ),
            args=[application.bot],
            id="weekly_library_pick",
            name="Weekly library pick",
            misfire_grace_time=7200,
            coalesce=True,
            replace_existing=True,
        )

        if not scheduler.running:
            logger.info("Starting main scheduler...")
            scheduler.start()
            logger.info("Main scheduler started")
        else:
            logger.info("Scheduler already running, skipping start in setup()")

        # Print all scheduled jobs after setup
        jobs = scheduler.get_jobs()
        logger.info(f"Total scheduled jobs: {len(jobs)}")
        for job in jobs:
            logger.info(f"Job: {job.name}, Next run: {job.next_run_time}")
        
        # Initialize database, reinitialize reminders and reset necessary data
        await initialize_environment(application)
        
        # Start the bitcoin price monitor
        # chat_id = -4788252476  # PA test channel
        chat_id = 1875436366 # Ben & Manon's private channel
        asyncio.create_task(monitor_btc_price(application.bot, chat_id))
        
        logger.info("Setup completed successfully")

    except Exception as e:
        logger.error(f"Error during setup: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise
    

def main():
    logger.info("Entering main function")

    try:
        # Create and get the event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        # Log if running locally or hosted
        logger.info("Using *dev bot* (@TestManon_bot)" if is_running_dev() else "Using *prod bot* (@Manon_PA_bot)\n")
        
        # Create the bot application with ApplicationBuilder
        application = ApplicationBuilder() \
            .token(ENV_VARS.TELEGRAM_API_KEY) \
            .connect_timeout(20) \
            .read_timeout(20) \
            .post_init(setup) \
            .build()

        # Set the global bot instance
        global global_bot
        global_bot = application.bot
        if not global_bot:
            raise ValueError("Failed to initialize bot")

        # Register handlers
        register_handlers(application)

        logger.info("... Starting run_polling")

        # Log the current datetime in database timezone (if different from application timezone)
        logger.info(f"Current datetime in application timezone (BERLIN_TZ): {datetime.now(tz=BERLIN_TZ)}")

        # Start the bot
        application.run_polling()
        logger.warning("*** *** *** Exiting run_polling ...")
        
    except Exception as e:
        logger.error(f"Error in main function: {e}")
        logger.error(f"Error type: {type(e).__name__}")
        import traceback
        logger.error(traceback.format_exc())
    finally:
        # Clean up the database connection pool
        try:
            loop.run_until_complete(Database.close())
        except Exception as e:
            logger.error(f"Error closing database: {e}")
        finally:
            loop.close()
        logger.info("Database connection closed\n*** *** *** *** *** *** <3")

if __name__ == '__main__':
    main()
    

