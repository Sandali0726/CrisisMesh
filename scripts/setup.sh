#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[ -x .venv/bin/python ] || python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt -r backend/requirements-ai.txt
[ -e backend/.env ] || cp backend/.env.example backend/.env
[ -e frontend/.env.local ] || cp frontend/.env.example frontend/.env.local
(cd frontend && npm ci)
echo 'Fill local environment files; never commit secrets.'
