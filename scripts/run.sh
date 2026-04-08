#!/bin/sh
set -e

# Defaults
PORT=${PORT:-8080}
SERVICE_TYPE=${SERVICE_TYPE:-backend}

echo "🚀 Starting service in mode: $SERVICE_TYPE on port $PORT..."

if [ "$SERVICE_TYPE" = "backend" ]; then
    # Run FastAPI / Uvicorn
    exec uvicorn main:app --host 0.0.0.0 --port "$PORT" --workers 1 --loop uvloop --log-level ${LOG_LEVEL:-info}

elif [ "$SERVICE_TYPE" = "frontend" ]; then
    # Run Streamlit
    # Streamlit uses --server.port to bind
    exec streamlit run streamlit_app.py --server.port "$PORT" --server.address 0.0.0.0

else
    echo "❌ ERROR: Unknown SERVICE_TYPE: $SERVICE_TYPE"
    exit 1
fi
