-- Creates separate databases for Langfuse and the news app.
-- Runs automatically on first `docker compose up`.
SELECT 'CREATE DATABASE langfuse' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'langfuse')\gexec
SELECT 'CREATE DATABASE newsdb'   WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'newsdb')\gexec
