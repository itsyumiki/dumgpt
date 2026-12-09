from telethon import events
from loguru import logger
from .names import bot_usernames, mention_group
import asyncio
import re


async def register(bot, data):
    # the bot's real usernames, so renaming the bot doesn't break /start@name
    names = bot_usernames(await bot.get_me())
    alt = mention_group(names) or "(?!)"  # (?!) never matches
    if not names:
        logger.warning("start: couldn't work out the bot username, /start@name won't work")

    @bot.on(events.NewMessage(pattern=r"^/start(\s|$)"))
    async def start_handler(event):
        # if in pms
        if event.is_private:
            async with bot.action(event.chat_id, 'typing'):
                await event.reply(
f"""
send me anything and ill yap back at u (or use /gen if u wanna be fancy)

complaints and friens go in @chatofcars
""",
parse_mode="markdown")
        # if in a group
        elif event.is_group:
            async with bot.action(event.chat_id, 'typing'):
                await event.reply(
f"""
every bot spams when they see /start, the wise bot (me!) yaps about being wise instead
""",
parse_mode="markdown")
        elif event.is_channel:
            async with bot.action(event.chat_id, 'typing'):
                await event.reply(
f"""
uhmmm what the fuck are you doing
""",
parse_mode="markdown")

    @bot.on(events.NewMessage(pattern=rf"^/start@(?:{alt})(\s|$)"))
    async def start_cased_handler(event):
        async with bot.action(event.chat_id, 'typing'):
            await event.reply("some smartfuck wrote the whole command manually, congrats")
