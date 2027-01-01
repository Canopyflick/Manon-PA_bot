"""One reversible ownership switch shared by the bot and the work API."""
import os


def goals_enabled():
    # Keep old deployments working. A malformed explicit value must never restart writers.
    return os.getenv("MANON_GOALS_ENABLED", "true").strip().lower() == "true"


async def moved(update, context):
    notice = "Goals and reminders have moved to Joop. Please ask Joop there."
    if update.callback_query:
        await update.callback_query.answer(notice, show_alert=True)
    else:
        await update.effective_message.reply_text(notice)


def goal_handler(callback):
    return callback if goals_enabled() else moved
