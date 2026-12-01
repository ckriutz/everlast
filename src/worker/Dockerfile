FROM ghcr.io/astral-sh/uv:latest AS uv

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONPATH="/app/src" \
    PATH="/app/.venv/bin:$PATH"

COPY --from=uv /uv /uvx /usr/local/bin/

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev

COPY src/everlast_config.py ./src/
COPY src/worker/worker.py ./src/worker/
COPY src/worker/agents ./src/worker/agents
COPY src/worker/tasks ./src/worker/tasks
COPY src/worker/tools ./src/worker/tools

CMD ["python", "-m", "worker.worker"]
