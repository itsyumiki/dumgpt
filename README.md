# DumGPT

hes just a dumgpt who just yaps. A Telegram bot (Telethon) that answers with whatever a tiny GPT-2 makes up. The model runs inside the bot (transformers + torch on cpu), no external API.

## Commands
`/gen`, `/generate` and `/ai` are the same command (also `/gen@botname` etc)
- `/gen some text` uses the text
- replying to a message with a bare `/gen` uses that message
- a bare `/gen` picks a random line from `config/starters.txt`

## Model
`MODEL_REPO` in `config/.env` (default `openai-community/gpt2`, the same gpt2 as ollama's `mapler/gpt2`).
It gets downloaded to `data/models/` the first time the bot starts (~550MB) and loaded from there afterwards.
The bot starts right away, `/gen` says it's still waking up until the model is ready.

## Layout
- `main.py` - entrypoint, auto-loads everything in `handlers/`
- `handlers/` - one file per feature, each exposes `async def register(bot, data)`; `dev.py` is the logger
- `config/` - `.env` (see `.env.example`), `commands.txt`, `starters.txt`, `agony.txt` (unused for now)
- `data/` - Telethon session, downloaded model, `bot.log` (gitignored)
- `legacy/` - old experiments and Modelfiles, not used by the bot (gitignored)

## Running
```
uv sync && uv run main.py
# or
docker compose up -d
```
