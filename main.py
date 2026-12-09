from telethon import TelegramClient
from handlers import dev as dev
from dotenv import load_dotenv
from pathlib import Path
import importlib
import asyncio
import os

# python 3.14 stopped creating an event loop implicitly, and telethon grabs one
# when the client gets created (and for bot.start()), so make one up front
asyncio.set_event_loop(asyncio.new_event_loop())

# Project layout:
#   config/  -> .env, commands.txt, starters.txt, agony.txt
#   data/    -> telethon session, downloaded model, bot.log, etc (gitignored)
#   legacy/  -> old experiments, not used by the bot (gitignored)
BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = BASE_DIR / "config"

# Load environment variables
load_dotenv(CONFIG_DIR / ".env")


def resolve_dir(value, default):
    # relative paths in the env are relative to the project root
    path = Path(value) if value else default
    return path if path.is_absolute() else BASE_DIR / path


DATA_DIR = resolve_dir(os.getenv("DATA_FOLDER"), BASE_DIR / "data")

# Telethon stuff
api_id = int(os.getenv("API_ID"))
api_hash = os.getenv("API_HASH")
bot_token = os.getenv("BOT_TOKEN")

# some python shenanigans
data = {
    "log_modes":
    [
     os.getenv("LOG_CHANNEL", "false").lower() in ("true", "1", "yes"),
     os.getenv("LOG_STDOUT", "false").lower() in ("true", "1", "yes"),
     os.getenv("LOG_FILE", "false").lower() in ("true", "1", "yes")
    ],
    "log_channel_id": int(os.getenv("LOG_CHANNEL_ID")),
    "sudo_users": [int(x.strip()) for x in os.getenv("SUDO_USERS").split(',')],
    "model_repo": os.getenv("MODEL_REPO"),
    "config_folder": str(CONFIG_DIR),
    "data_folder": str(DATA_DIR),
    "dev_mode": os.getenv("DEV_MODE", "false").lower() in ("true", "1", "yes"),
    "stream_drafts": os.getenv("STREAM_DRAFTS", "false").lower() in ("true", "1", "yes")
}

# ensure blah blah
DATA_DIR.mkdir(parents=True, exist_ok=True)

# init bot
bot = TelegramClient(str(DATA_DIR / 'bot'), api_id, api_hash)
bot.start(bot_token=bot_token)

# import setup utils
from handlers.init import registercommands

# auto registerer for commands
modules = []
for filename in sorted(os.listdir(BASE_DIR / "handlers")):
    if filename.endswith(".py") and filename not in ["init.py"]:
        module_name = filename[:-3]  # removes the .py
        module = importlib.import_module(f"handlers.{module_name}")
        if hasattr(module, "register"):
            modules.append((module_name, module))

if __name__ == '__main__':
    print("Starting bot...")

    async def main():
        # need to register this manually first, otherwise it explodes
        await dev.register(bot, data)

        for module_name, module in modules:
            # and we hate this one
            if module_name == "dev":
                continue
            await module.register(bot, data)
            await dev.info("main", "handler", f"Loaded handler: {module_name}")
            print(f"Loaded handler: {module_name}")

        await registercommands(bot, data)

        # for logging bot startup
        await dev.info("main", "started", "Bot started successfully")
        await bot.run_until_disconnected()

    with bot:
        bot.loop.run_until_complete(main())
