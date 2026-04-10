from telethon import TelegramClient
import os
from dotenv import load_dotenv
import asyncio
import importlib

# Load environment variables
load_dotenv()

# Telethon stuff
api_id = int(os.getenv("API_ID"))
api_hash = os.getenv("API_HASH")
bot_token = os.getenv("BOT_TOKEN")

sudo_env = os.getenv('SUDO_USERS')
sudo_users = [int(x.strip()) for x in sudo_env.split(',')]

log_channel_id = int(os.getenv("LOG_CHANNEL_ID"))

# enable data folder
data_folder = os.getenv("DATA_FOLDER")
if data_folder and not os.path.exists(data_folder):
    os.makedirs(data_folder, exist_ok=True)

# init bot
bot = TelegramClient(f'{data_folder}/bot', api_id, api_hash)
bot.start(bot_token=bot_token)

# import setup utils
from handlers.init import registercommands, logstart

# auto registerer for commands
for filename in os.listdir("handlers"):
    if filename.endswith(".py") and filename not in ["init.py"]:
        module_name = filename[:-3]  # removes the .py
        module = importlib.import_module(f"handlers.{module_name}")
        if hasattr(module, "register"):
            module.register(bot, log_channel_id, sudo_users)
            print(f"Loaded handler: {module_name}")

if __name__ == '__main__':
    print("Starting bot...")

    async def main():
        await registercommands(bot)
        # for logging bot startup
        await logstart(bot, log_channel_id)
        await bot.run_until_disconnected()
    with bot:
        bot.loop.run_until_complete(main())
