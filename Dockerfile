# Exact dependency versions come from uv.lock.
FROM python:3.14.11-slim-trixie AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/srv/.venv/bin:$PATH"
WORKDIR /srv
RUN useradd --system --no-create-home app

FROM ghcr.io/astral-sh/uv:0.14.0-python3.14-trixie-slim AS dependencies
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

FROM dependencies AS test-dependencies
RUN uv sync --frozen

# Sibling of the runtime image: adds the test tools and tests, which are never deployed.
FROM base AS test
COPY --from=test-dependencies /srv/.venv .venv
COPY pyproject.toml alembic.ini ./
COPY migrations migrations
COPY app app
COPY tests tests
USER app
CMD ["pytest"]

FROM base AS runtime
COPY --from=dependencies /srv/.venv .venv
COPY alembic.ini ./
COPY migrations migrations
COPY app app
USER app
EXPOSE 8000
# The service writes its own request log: the default one would record search text.
CMD ["uvicorn", "app.main:create", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
