FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_HOST=0.0.0.0 \
    APP_PORT=8000

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
RUN pip install --no-cache-dir uv==0.11.14 \
  && uv sync --frozen --no-dev

COPY app ./app
COPY main.py ./

ENV PATH="/app/.venv/bin:${PATH}"

RUN useradd --create-home apiuser \
  && mkdir -p /app/.local_storage \
  && chown -R apiuser:apiuser /app
USER apiuser

EXPOSE ${APP_PORT}

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f\"http://127.0.0.1:{os.getenv('APP_PORT', '8000')}/health\", timeout=3)"

CMD ["sh", "-c", "uvicorn app.main:app --host ${APP_HOST:-0.0.0.0} --port ${APP_PORT:-8000} --workers 1"]
