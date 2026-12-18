FROM ghcr.io/astral-sh/uv:0.13.1 AS uv

FROM python:3.13.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PYTHON_DOWNLOADS=0 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --no-install-project --no-cache

RUN groupadd --system app && useradd --system --gid app --home-dir /app app
COPY --chown=app:app main.py config.py ./

USER app
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=7s --start-period=15s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=6)"

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
