# FRIDAY backend image (D-89): the API, and the one-off loader (same image, different command).
# Built by infra/docker-compose.yml; see the README "Docker" section.
#
# Layout inside the container mirrors the repo, so friday.config's REPO_ROOT (/app) finds everything:
#   /app/backend   code (baked in)          /app/.env     mounted read-only, the only source of secrets
#   /app/data      mounted read-only        /app/traces   mounted from the repo's traces/ (git-ignored)
#   /models        named volume: Hugging Face models, downloaded on first start and kept

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/models \
    TOKENIZERS_PARALLELISM=false

WORKDIR /app/backend

# dependencies first: this layer is reused until pyproject.toml / uv.lock change
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project

COPY friday ./friday
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev

ENV PATH=/app/backend/.venv/bin:$PATH

RUN useradd --create-home --uid 1000 friday \
    && mkdir -p /models /app/traces /app/data \
    && chown friday:friday /models /app/traces
USER friday

EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=600s --retries=5 \
    CMD python -c "import json,sys,urllib.request; sys.exit(0 if json.load(urllib.request.urlopen('http://127.0.0.1:8000/api/health'))['ok'] else 1)"

CMD ["uvicorn", "friday.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
