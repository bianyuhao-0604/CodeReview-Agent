#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/../apps/api"
uv run uvicorn code_review_agent.main:app --host 127.0.0.1 --port 8000 &
api_pid=$!
trap 'kill "$api_pid"' EXIT INT TERM
cd ../web
pnpm dev

