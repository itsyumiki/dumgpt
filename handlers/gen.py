from telethon import events
import re
import asyncio
def register(bot, log_channel_id=None, sudo_users=None):
    @bot.on(events.NewMessage(pattern="/gen"))
    async def help_handler(event):
        await event.reply("not worky yet, come back tmrw ig")
