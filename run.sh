#!/bin/bash

echo "run the server in SHELL mode..."
FASTAPI_ENV=development uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
