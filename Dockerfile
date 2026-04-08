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

# Expose the port (documentation only — Cloud Run uses PORT env var)
EXPOSE 8080

USER appuser

# ── Health check ──────────────────────────────────────────────────────────────
# Cloud Run also has its own liveness probe, but this gives local `docker run` visibility.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:${PORT}/health || exit 1

# ── Entrypoint ────────────────────────────────────────────────────────────────
# Use a unified entrypoint script so the same image can be backend or frontend
COPY --chown=appuser:appgroup scripts/run.sh /app/run.sh
RUN chmod +x /app/run.sh

ENTRYPOINT ["/app/run.sh"]
