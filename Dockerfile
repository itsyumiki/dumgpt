# uv + python 3.14 in one image (debian trixie). Bump both numbers together with the uv in uv.lock.
FROM ghcr.io/astral-sh/uv:0.13.9-python3.14-trixie-slim

# HOME=/tmp: the container can run as any uid (see docker-compose.yml), so make sure
# caches (huggingface, etc) always have a writable home.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    HOME=/tmp \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Install dependencies exactly as pinned in uv.lock (cached until pyproject.toml/uv.lock change).
# torch comes from the cpu-only index on linux, see [tool.uv.sources] in pyproject.toml,
# so no ~2GB of CUDA libs. The venv lives outside /app so the mounts can't hide it.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project --no-cache

# App code. config/ and data/ are mounted at runtime (see docker-compose.yml),
# config/.env is excluded by .dockerignore so secrets never end up in the image.
# There's no USER here on purpose: compose runs the container as PUID:PGID, so the
# uid can match whoever owns the mounted data/ without rebuilding the image.
COPY main.py ./
COPY handlers ./handlers
COPY config ./config
RUN mkdir -p /app/data

VOLUME ["/app/config", "/app/data"]

CMD ["python", "main.py"]
