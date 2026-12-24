FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project
COPY policypadho ./policypadho
RUN uv sync --frozen --no-dev
# Put the search model in the image, so the first visitor does not wait for a download.
RUN uv run --no-dev python -c "from policypadho.embeddings import embed_query; embed_query('ready')"
EXPOSE 8000
# Some hosts choose the port themselves and pass it in PORT.
CMD ["sh", "-c", "exec .venv/bin/uvicorn policypadho.api:app --host 0.0.0.0 --port ${PORT:-8000}"]
