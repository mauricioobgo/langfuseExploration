.PHONY: eval-service news-app ingest install lock up down logs

install:
	uv sync

lock:
	uv lock

eval-service:
	uv run fastapi dev main.py --port 8000

news-app:
	uv run fastapi dev example_app/main.py --port 8001

ingest:
	uv run python -m example_app.ingest $(TOPICS)

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f eval-service example-app
