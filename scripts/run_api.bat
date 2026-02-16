@echo off

REM Use project-local data directory by default
if "%RECIPE_DATA_DIR%"=="" (
    set RECIPE_DATA_DIR=data
)

REM Optional: where processed artifacts are saved
if "%RECIPE_PROCESSED_DIR%"=="" (
    set RECIPE_PROCESSED_DIR=data\processed
)

python -m uvicorn recipe_api.main:app --host 0.0.0.0 --port 8000 --reload
