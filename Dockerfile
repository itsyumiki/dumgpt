# uv + python 3.14 in one image (debian trixie). Bump both numbers together with the uv in uv.lock.
FROM ghcr.io/astral-sh/uv:0.13.9-python3.14-trixie-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Install dependencies exactly as pinned in uv.lock (cached until pyproject.toml/uv.lock change).
# torch comes from the cpu-only index on linux, see [tool.uv.sources] in pyproject.toml,
# so no ~2GB of CUDA libs. The venv lives outside /app so the mounts can't hide it.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project --no-cache

# Run as a non-root user so files written into the mounted data/ aren't root-owned.
# Match your host user with PUID/PGID if it isn't 1000 (see docker-compose.yml).
ARG PUID=1000
ARG PGID=1000
RUN groupadd -g $PGID bot \
 && useradd -u $PUID -g $PGID -m -s /usr/sbin/nologin bot \
 && mkdir -p /app/config /app/data \
 && chown -R bot:bot /app

# App code. config/ and data/ are mounted at runtime (see docker-compose.yml),
# config/.env is excluded by .dockerignore so secrets never end up in the image.
COPY --chown=bot:bot main.py ./
COPY --chown=bot:bot handlers ./handlers
COPY --chown=bot:bot config ./config

USER bot
VOLUME ["/app/config", "/app/data"]

CMD ["python", "main.py"]
