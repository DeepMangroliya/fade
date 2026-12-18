#!/usr/bin/env bash
# Start the API from the project folder, so settings read only this project's .env.
cd "$(dirname "$0")/.." || exit 1
exec .venv/bin/uvicorn scaffold.presentation.bootstrap.app:app --port 8000
