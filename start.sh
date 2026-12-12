#!/bin/sh
set -e
mkdir -p data
exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}
