# Backend

This directory contains the FastAPI service, SQLAlchemy persistence layer, keyword-matching automation service, webhook controller, and Celery worker boundary.

Use the root `docker-compose.yml` for local development. The service creates tables on startup for this MVP; introduce Alembic migrations before production deployment.
