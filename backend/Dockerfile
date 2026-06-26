# Backend image: Python 3.12 + uv. Build context is ./backend.
FROM python:3.12-slim

# uv: fast, deterministic dependency management. Pinned for reproducible builds.
COPY --from=ghcr.io/astral-sh/uv:0.5.11 /uv /bin/uv

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Install dependencies first (cached layer) using only the manifest(s).
# uv.lock is optional in the context: `--frozen` is used when it exists, else uv resolves.
COPY pyproject.toml uv.lock* ./
RUN if [ -f uv.lock ]; then uv sync --no-dev --frozen; else uv sync --no-dev; fi

# Then copy the application code.
COPY . .

# Run as a non-root user (least privilege).
RUN useradd --create-home --uid 10001 appuser \
    && chmod +x entrypoint.sh \
    && chown -R appuser:appuser /app /opt/venv
USER appuser

EXPOSE 8000
ENTRYPOINT ["./entrypoint.sh"]
