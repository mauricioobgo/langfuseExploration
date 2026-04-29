# Single image used by both eval-service and example-app.
# CMD is overridden per service in docker-compose.yml.
FROM python:3.12-slim

WORKDIR /app

# Install uv from the official distroless image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Install dependencies first (cached layer - only re-runs when pyproject.toml/uv.lock change)
COPY pyproject.toml uv.lock* ./
RUN uv sync --frozen --no-dev

# Copy project source
COPY . .

# Default command: eval service.
# Override in docker-compose.yml for example-app and ingest profiles.
CMD ["uv", "run", "fastapi", "dev", "main.py", "--host", "0.0.0.0", "--port", "8000"]
