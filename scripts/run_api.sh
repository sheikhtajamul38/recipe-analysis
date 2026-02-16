#!/usr/bin/env bash
set -euo pipefail

# Use project-local data directory by default
export RECIPE_DATA_DIR="${RECIPE_DATA_DIR:-data}"

# Optional: where processed artifacts are saved
export RECIPE_PROCESSED_DIR="${RECIPE_PROCESSED_DIR:-data/processed}"

python -m uvicorn recipe_api.main:app --host 0.0.0.0 --port 8000 --reload
