from telethon import events
import asyncio

def register(bot, typing_delay, log_channel_id=None, sudo_users=None):
    @bot.on(events.ChatAction)
    async def addchat_handler(event):
        bot_me = await bot.get_me()
        if (event.user_added or event.user_joined) and not event.action_message:
            if bot_me.id in event.user_ids:
                # Send welcome message based on chat type
                if event.is_group:
                    async with bot.action(event.chat_id, 'typing'):
                        await event.reply("heya all how yall doin")
                    await asyncio.sleep(typing_delay)
                    await bot.action(event.chat_id, 'cancel')
                elif event.is_channel:
                    async with bot.action(event.chat_id, 'typing'):
                        await event.reply("This is a placeholder text for when the bot is added in channels.")
                    await asyncio.sleep(typing_delay)
                    await bot.action(event.chat_id, 'cancel')
