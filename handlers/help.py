from telethon import events
from loguru import logger
from .names import bot_usernames, mention_group
from pathlib import Path
import re
import asyncio

DEFAULT_COMMANDS = {"start", "help", "gen", "generate", "ai"}

# misspellings of the bot's username that get yelled at (lowercase, add more here)
MISSPELLED_NAMES = {"dumbagent"}


def load_commands(config_folder):
    """The bot's command names from config/commands.txt (START=..., HELP=...), lowercased."""
    try:
        lines = (Path(config_folder) / "commands.txt").read_text(encoding="utf-8").splitlines()
    except OSError:
        return set(DEFAULT_COMMANDS)
    found = {l.split("=", 1)[0].strip().lower() for l in lines if "=" in l}
    return found or set(DEFAULT_COMMANDS)



async def register(bot, data):
    # the bot's real usernames, so renaming the bot doesn't break /help@name
    names = bot_usernames(await bot.get_me())
    alt = mention_group(names) or "(?!)"  # (?!) never matches
    if not names:
        logger.warning("help: couldn't work out the bot username, /help@name won't work")

    @bot.on(events.NewMessage(pattern=r"^/help(\s|$)"))
    async def help_handler(event):
        # if in pms
        if event.is_private:
            async with bot.action(event.chat_id, 'typing'):
                await event.reply(
f"""
meow meow mrow meow mrow nya mew mroww meow mauu miaw meow miau mrow nya
translation:
use me in a grp, not in pm aaaaaaaaaaaaaa

or if u wanna use me in pm, u can but i wont help u figure out that /gen or /generate helps u make yappings
""",
parse_mode="markdown")
        # if in a group
        elif event.is_group:
            async with bot.action(event.chat_id, 'typing'):
                await event.reply("some dumbass used /help without botname and i am NOT having it")
        elif event.is_channel:
            async with bot.action(event.chat_id, 'typing'):
                await event.reply(
f"""
idk how tf you managed to add me into a chnl but i dont appeciate it, pls use me in a normal group wtf bro
""",
parse_mode="markdown")

    @bot.on(events.NewMessage(pattern=rf"^/help@(?:{alt})(\s|$)"))
    async def help_cased_handler(event):
        async with bot.action(event.chat_id, 'typing'):
            await event.reply(
f"""
da wise bot says

use /gen or /generate
to hear my wise gems

and use the power of frienship
for anything else

and if i do not answer your messages
comlpain to @chatofcars about me

da wise bot out
(my visa ended)
""",
parse_mode="markdown")

    # commands that are mistyped or that we don't have. For anything aimed at this bot:
    #   misspelled name (/anything@dumbagent) -> yelling
    #   wrong username case (@dumAgent)     -> villain
    #   unknown command (/foo@dumagent)     -> idonno
    #   known command, wrong case (/HELP)   -> villain (also without @botname)
    # properly written ones are left to the real handlers (gen.py's pattern is
    # case sensitive on purpose so it doesn't also answer the wrong ones)
    known = load_commands(data["config_folder"])
    lower_names = {n.lower() for n in names}
    command_re = re.compile(r"^/(?P<cmd>\w+)(?:@(?P<target>\w+))?(?=\s|$)")
    VILLAIN = ("sorry im in my villain arc, try rewriting the command"
               " with proper cases maybe?? yes im not lazy to make this BUT i am lazy to"
               " make it case insensitive and i dont care")
    IDONNO = "idonno about that duh"
    YELL = "HOW DARE YOU MISSPELL MY NAME"

    @bot.on(events.NewMessage(pattern=command_re))
    async def stray_command_handler(event):
        cmd = event.pattern_match.group("cmd")
        target = event.pattern_match.group("target")
        if target is not None and target.lower() in MISSPELLED_NAMES:
            answer = YELL  # any command, name misspelled
        elif target is not None and target.lower() not in lower_names:
            return  # meant for another bot
        elif target is not None and target not in names:
            answer = VILLAIN  # right bot, username typed wrong
        elif cmd.lower() not in known:
            if target is None:
                return  # bare /whatever, no way to tell who it's for
            answer = IDONNO
        elif cmd != cmd.lower():
            answer = VILLAIN  # one of ours, wrong case
        else:
            return  # written properly, the real handlers take it
        async with bot.action(event.chat_id, 'typing'):
            await event.reply(answer)
