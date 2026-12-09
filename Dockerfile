FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies first so this layer stays cached until pyproject.toml changes.
# Deps are read straight from pyproject.toml, the project itself isn't pip-installed.
# cpu-only torch: the default linux wheel drags in ~2GB of CUDA libs we can't use.
COPY pyproject.toml ./
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml','rb'))['project']['dependencies']))" > /tmp/requirements.txt \
 && pip install --extra-index-url https://download.pytorch.org/whl/cpu -r /tmp/requirements.txt \
 && rm /tmp/requirements.txt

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
