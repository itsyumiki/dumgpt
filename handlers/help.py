from telethon import events
import re

def register(bot):
    @bot.on(events.NewMessage(pattern=r"^/help(\s|$)"))
    async def help_handler(event):
        # if in pms
        if event.is_private:
            await event.reply(
f"""
meow meow mrow meow mrow nya mew mroww meow mauu miaw meow miau mrow nya

translation:
use me in a grp, not in pm aaaaaaaaaaaaaa
""",
parse_mode="markdown")
        # if in a group
        elif event.is_group:
            await event.reply("some dumbass used /help without botname and i am NOT having it")

        elif event.is_channel:
            await event.reply(
f"""
idk how tf you managed to add me into a chnl but i dont appeciate it, pls use me in a normal group wtf bro
""",
parse_mode="markdown")

    @bot.on(events.NewMessage(pattern=r"^/help@DumGPTbot(\s|$)"))
    async def help_handler(event):
        await event.reply(
f"""
da wise bot says
use /gen or /generate
to hear my wise gems

and use the power of frienship
for anything else

and if i do not answer your messages
comlpain to @eepy_cars about me

da wise bot out
(my visa ended)
""",
parse_mode="markdown")

    @bot.on(events.NewMessage(pattern=r"^/help@dumgptbot(\s|$)"))
    async def help_handler(event):
        await event.reply("sorry im in my villain arc, try rewriting the command"
        " with proper cases maybe?? yes im not lazy to make this BUT i am lazy to"
        " make it case insensitive and i dont care")
