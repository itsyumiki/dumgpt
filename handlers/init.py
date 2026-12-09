from telethon import functions, types
from datetime import datetime
import os
from . import dev as dev


# register bot commands from config/commands.txt on bot launch
async def registercommands(bot, data):
    # Read the commands from the file
    commands = []
    commands_file = os.path.join(data['config_folder'], 'commands.txt')
    with open(commands_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and '=' in line:
                command, description = line.split('=', 1)
                commands.append(types.BotCommand(
                    command=command.lower(),
                    description=description
                ))
#                if data['dev_mode']:
    await bot(functions.bots.SetBotCommandsRequest(
        scope=types.BotCommandScopeDefault(),
        lang_code='en',
        commands=commands
    ))
    print("Registered bot commands.")


# send bot startup message to log channel
async def logstart(bot, data):
    try:
        now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        msg = (
            f"**#STARTED**\n"
            f"**Time:** `{now}`\n\n"
            f"**Mode:** `{'dev' if data['dev_mode'] else 'prod'}`\n"
            f"**Model:** `{data['model_repo']}`\n\n"
            f"**Data:** `{data}`"
        )
        await bot.send_message(data['log_channel_id'], msg)
        print("Startup message has been sent.")
    except Exception as e:
        print(f"Failed to send startup message: {e}")
