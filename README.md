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

### Docker (recommended)
```
cp config/.env.example config/.env   # fill in BOT_TOKEN, API_ID, API_HASH, SUDO_USERS, LOG_CHANNEL_ID
docker compose up -d --build
docker compose logs -f
```
`config/` and `data/` are mounted into the container, so editing `config/.env`, `starters.txt` etc and restarting
(`docker compose restart`) is enough, no rebuild needed. The session, the downloaded model and the logs persist in `data/`.
`DATA_FOLDER` is forced to `/app/data` inside the container. Code changes need `docker compose up -d --build`.
On a linux host where your uid isn't 1000: `PUID=$(id -u) PGID=$(id -g) docker compose up -d --build`.

### Without docker
```
uv sync && uv run main.py
```
