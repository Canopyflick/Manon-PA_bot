from utils.session_avatar import PA
from utils.goal_mode import goals_enabled

HELP_MESSAGE = (
        f'*Some options* {PA}\n\n'
        '*Generic* \n'
        '👋 /start - Hi!\n'
        '⏱️ <minutes>:<seconds> - Timer\n'
        '🛑 /stop or stop - Cancel timers in this chat\n'
        '🉑 /translate - 肏你妈\n'
        '🎲 /dice - 1-6\n'
        '✍️ /smarter - 4o instead of 4o-mini\n'
        '🤔 /pro - use sparingly (expensive) xx\n'
        '🗒️🚧 /profile - What I know about you\n'
        '💭🚧 /wow - Get inspired\n'
        '📊 /stats - Your goal statistics\n'
        'ℹ️ /version - Bot version info\n'
        '⚓ /btc\\_alert - View/set BTC price alert anchor\n'
        '🚪 /door - Last 7 front door readings\n'
        '🌡️ /sensors - Current readings, and which lights are on\n'
        "🏠 /home - Today's house story. Also /home week and /home month\n\n"
        '*Info about your goals*\n'
        f'| /today | /tomorrow | /24 | /overdue |\n'
        '/wassup \n\n'
        '*Library*\n'
        '📚 a link — save it for later\n'
        '📚 a link: note — save it with a note\n'
        '📚 a link:done — mark that one read\n'
        '/library — must-reads, then maybes\n'
        '/library 5 — the five most recent important ones\n\n'
        '*Trigger words*\n'
        '| gm | gn | emoji | pomodoro | koffie | stop | cancel | !test | usercontext | clearcontext | resolve | logger<number\\_of\\_lines> | errorlogs | transparant\\_on | transparant\\_off | seintjenatuurlijk | jobs |'
    )

if not goals_enabled():
    HELP_MESSAGE = "".join(
        line for line in HELP_MESSAGE.splitlines(keepends=True)
        if not any(s in line for s in ("/smarter", "/stats", "Info about your goals", "/today", "/wassup"))
    ).replace("| gm | gn | ", "| ").replace(" | resolve |", " |")
    HELP_MESSAGE += "\nGoals and reminders have moved to Joop."
