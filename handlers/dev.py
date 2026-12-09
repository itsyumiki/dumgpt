from telethon import functions, types
from datetime import datetime
from loguru import logger
import os
import sys

# global thingies idk
bot = None
data = None


async def register(_bot, _data):
    # need to export bot and data[] here so log() can use it
    global bot, data
    bot = _bot
    data = _data
    
    # Configure loguru for file and stdout logging
    if data["log_modes"][1] or data["log_modes"][2]:
        log_format = "<green>[{time:DD/MM/YYYY HH:mm:ss}]</green>[{name}][<level>{level: <8}</level>] {message}"
        
        # Only remove if we need to reconfigure (file logging needs special format)
        if data["log_modes"][2]:
            logger.remove()
            # Add stdout handler if enabled
            if data["log_modes"][1]:
                logger.add(sys.stdout, format=log_format, colorize=True)
            # Add file handler - plain format for files
            log_dir = data.get("data_folder", ".")
            log_file = os.path.join(log_dir, "bot.log")
            logger.add(log_file, format="[{time:DD/MM/YYYY HH:mm:ss}][{name}][{level}] {message}", rotation="500 MB", retention="10 days")
        elif data["log_modes"][1]:
            # Just add to stderr (default) with our format
            logger.remove()
            logger.add(sys.stderr, format=log_format, colorize=True)


async def _log_to_telegram(title: str, module_name: str, description: str, debug=None):
    """Send log message to Telegram channel"""
    if data["log_modes"][0]:
        now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        msg = (
            f"**#{title.upper()}**\n"
            f"**Time:** `{now}`\n"
            f"**Module:** `{module_name}`\n\n"
            f"**Details:** `{description}`\n\n"
            f"{f'**Debug:** `{debug}`' if debug else ''}"
        )
        await bot.send_message(data['log_channel_id'], msg)


async def _log(level: str, module_name: str, title: str, description: str, debug=None):
    """Internal logging function that handles all logging modes"""
    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    debug_str = f" \nDebug: {debug}" if debug else ""
    log_message = f"[{now}][{module_name}][{title.upper()}] {description}{debug_str}"
    
    # Telegram channel logging
    await _log_to_telegram(title, module_name, description, debug)
    
    # Stdout and file logging via loguru
    if data["log_modes"][1] or data["log_modes"][2]:
        getattr(logger, level)(log_message)


async def debug(module_name: str, title: str, description: str, debug=None):
    """Log at DEBUG level"""
    await _log("debug", module_name, title, description, debug)


async def info(module_name: str, title: str, description: str, debug=None):
    """Log at INFO level"""
    await _log("info", module_name, title, description, debug)


async def warning(module_name: str, title: str, description: str, debug=None):
    """Log at WARNING level"""
    await _log("warning", module_name, title, description, debug)


async def error(module_name: str, title: str, description: str, debug=None):
    """Log at ERROR level"""
    await _log("error", module_name, title, description, debug)


async def critical(module_name: str, title: str, description: str, debug=None):
    """Log at CRITICAL level"""
    await _log("critical", module_name, title, description, debug)
