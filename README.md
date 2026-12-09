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
Compose pulls the prebuilt multi-arch (amd64 + arm64) image from GHCR, there's nothing to build:
```
cp config/.env.example config/.env   # fill in BOT_TOKEN, API_ID, API_HASH, SUDO_USERS, LOG_CHANNEL_ID
docker compose up -d
docker compose logs -f
```
Update to the newest release with `docker compose pull && docker compose up -d`.

`config/` and `data/` are mounted into the container, so editing `config/.env`, `starters.txt` etc and `docker compose restart` is enough. The session, the downloaded model and the logs persist in `data/`. `DATA_FOLDER` is forced to `/app/data` inside the container.

The container runs as `1000:1000` by default, so `data/` has to be writable by that uid (`chown -R 1000:1000 data`). To run as someone else (root, or whoever owns the folder) set `PUID`/`PGID`, inline or in a `.env` next to `docker-compose.yml`: `PUID=$(id -u) PGID=$(id -g) docker compose up -d`.

Build it yourself instead (to test local changes):
```
docker compose -f docker-compose.yml -f docker-compose.build.yml up -d --build
```

### Releases and image tags
Every push to `main` builds the image and pushes it to GHCR (see `.github/workflows/docker.yml`):

| tag | what |
|---|---|
| `edge`, `sha-<commit>` | latest commit on `main` |
| `X.Y.Z`, `X.Y`, `latest` | the version in `pyproject.toml` |

Bumping `version` in `pyproject.toml` and pushing to `main` cuts a release: a `vX.Y.Z` git tag, a GitHub release and the versioned image tags. Pushes that don't change the version only update `edge` (`latest` stays on the last release). PRs just test-build. Use another tag with `DUMGPT_TAG=edge` in a `.env` next to `docker-compose.yml`. Plain docker works too:
```
docker run -d --name dumgpt --restart unless-stopped \
  -v "$PWD/config:/app/config" -v "$PWD/data:/app/data" \
  ghcr.io/itsyumiki/dumgpt:latest
```

### Without docker
```
uv sync && uv run main.py
```
