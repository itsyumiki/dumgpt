import re


def bot_usernames(me):
    """Every username the bot currently answers to.

    me.username can be None (the bot may only have collectible usernames),
    the real ones then live in me.usernames. Inactive (old) names don't count."""
    names = []
    if me.username:
        names.append(me.username)
    for u in getattr(me, "usernames", None) or []:
        if u.active and u.username and u.username not in names:
            names.append(u.username)
    return names


def mention_group(names):
    """Regex alternation of the usernames, or None if there aren't any."""
    return "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) or None
