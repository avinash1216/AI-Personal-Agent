# ══════════════════════════════════════════════════════════════════════════════
# Stage 1 — dependency builder
#   Compiles wheels in an isolated layer so the final image has no build tools.
# ══════════════════════════════════════════════════════════════════════════════
FROM python:3.11-slim AS builder

# System build deps (needed to compile some Python wheels)
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# Copy only the dependency manifest first — leverages Docker layer cache.
# Pip install only runs again when requirements.txt actually changes.
COPY requirements.txt .

RUN pip install --upgrade pip \
 && pip install --no-cache-dir --prefix=/install -r requirements.txt


# ══════════════════════════════════════════════════════════════════════════════
# Stage 2 — lean runtime image
# ══════════════════════════════════════════════════════════════════════════════
FROM python:3.11-slim AS runtime

# ── Security: run as non-root ─────────────────────────────────────────────────
RUN groupadd --gid 1001 appgroup \
 && useradd  --uid 1001 --gid appgroup --no-create-home appuser

# Copy compiled packages from builder
COPY --from=builder /install /usr/local

WORKDIR /app

# Copy application source
COPY --chown=appuser:appgroup . .

# ── Cloud Run environment defaults ────────────────────────────────────────────
# Cloud Run injects PORT automatically; default to 8080 for local testing.
ENV PORT=8080 \
    APP_PORT=8080 \
    APP_ENV=production \
    LOG_LEVEL=INFO \
    # Disable Python output buffering so logs appear immediately in Cloud Logging
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# ── App configuration ────────────────────────────────────────────────────────
ENV PORT=8080 \
    SERVICE_TYPE=backend \
    APP_ENV=production \
    PYTHONUNBUFFERED=1

EXPOSE 8080
USER appuser

# ── Dynamic Entrypoint ────────────────────────────────────────────────────────
# Bypassing external shell scripts entirely avoids Windows CRLF line-ending bugs.
CMD sh -c "if [ \"$SERVICE_TYPE\" = \"frontend\" ]; then \
             echo '🚀 Starting Frontend (Streamlit) on port '${PORT}; \
             exec streamlit run streamlit_app.py --server.port ${PORT} --server.address 0.0.0.0; \
           else \
             echo '🚀 Starting Backend (FastAPI) on port '${PORT}; \
             exec uvicorn main:app --host 0.0.0.0 --port ${PORT} --workers 1 --loop uvloop; \
           fi"
