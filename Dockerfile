FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv

FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76 AS build
COPY --from=uv /uv /bin/
WORKDIR /app
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never FASTEMBED_CACHE_PATH=/models
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project
COPY src src
RUN uv sync --locked --no-dev --no-editable
# Search models are part of the image, so a cold start downloads nothing.
RUN .venv/bin/python -c "from reglens.embeddings import warm_up; warm_up()"

FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
RUN useradd --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /app/.venv .venv
COPY --from=build /models /models
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 FASTEMBED_CACHE_PATH=/models HF_HUB_OFFLINE=1
USER app
# Cloud Run sets PORT. Settings and keys arrive as environment variables, never in the image.
CMD ["sh", "-c", "exec uvicorn reglens.api:app --host 0.0.0.0 --port ${PORT:-8080}"]
