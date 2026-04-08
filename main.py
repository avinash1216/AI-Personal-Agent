"""
main.py — FastAPI application entry point.

Starts the ADK runner with the orchestrator agent and wires it into
the FastAPI app. All agent interactions go through POST /chat.
"""

import logging
import os

from contextlib import asynccontextmanager

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

load_dotenv()

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)


# ── ADK imports ───────────────────────────────────────────────────────────────
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService

from agents.orchestrator import create_orchestrator
from api.routes import router
import api.routes as routes_module


# ── Lifespan: startup / shutdown ──────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting AI Task Manager …")

    # Build agent + runner
    orchestrator = create_orchestrator()
    session_service = InMemorySessionService()

    runner = Runner(
        agent=orchestrator,
        app_name="ai_task_manager",
        session_service=session_service,
    )

    # Make runner accessible to route handlers via module-level ref
    routes_module._runner = runner
    app.state.runner = runner

    logger.info("✅ ADK Runner initialised with orchestrator + 3 sub-agents")
    yield

    logger.info("👋 Shutting down …")


# ── App factory ───────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Task Manager",
        description=(
            "A multi-agent AI system for managing tasks, schedules, and notes. "
            "Powered by Google ADK + Gemini, backed by Firestore."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS — tighten in production
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Global exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled exception: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": "Internal server error", "detail": str(exc)},
        )

    @app.get("/health", tags=["system"])
    async def health():
        return {"status": "ok"}

    app.include_router(router, prefix="/api/v1")

    return app


app = create_app()





# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.getenv("APP_PORT", "8080"))
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=os.getenv("APP_ENV", "production") == "development",
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
    )