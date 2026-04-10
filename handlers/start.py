from telethon import events

def register(bot):
    @bot.on(events.NewMessage(pattern=r"^/start(\s|$)"))
    async def start_handler(event):
        # if in pms
        if event.is_private:
            await event.reply(
f"""
im a dum bot and i don like talking in pm much, plss try talkin w me in @eepy_cars instead
""",
parse_mode="markdown")
        # if in a group
        elif event.is_group:
            await event.reply(
f"""
every bot spams when they see /start, the wise bot (me!) yaps about being wise instead
""",
parse_mode="markdown")
        elif event.is_channel:
            await event.reply(
f"""
uhmmm what the fuck are you doing
""",
parse_mode="markdown")

    @bot.on(events.NewMessage(pattern=r"^/start@DumGPTbot(\s|$)"))
    async def start_handler(event):
        await event.reply("someone has called me, too bad im eepy rn")

    @bot.on(events.NewMessage(pattern=r"^/start@dumgptbot(\s|$)"))
    async def start_handler(event):
        await event.reply("some smartfuck wrote the whole command manually, congrats")
