"""
FastAPI route definitions.

Endpoints:
  POST   /chat                  — Main conversational AI endpoint
  POST   /sessions              — Create a new session
  GET    /sessions/{id}         — Get session details + history

  GET    /tasks                 — List tasks
  POST   /tasks                 — Create a task (direct, bypassing agent)
  GET    /tasks/{id}            — Get single task
  PATCH  /tasks/{id}            — Update task
  DELETE /tasks/{id}            — Delete task

  GET    /events                — List calendar events
  POST   /events                — Create event
  GET    /events/{id}           — Get single event
  PATCH  /events/{id}           — Update event
  DELETE /events/{id}           — Delete event

  GET    /notes                 — List notes
  POST   /notes                 — Create note
  GET    /notes/{id}            — Get single note
  PATCH  /notes/{id}            — Update note
  DELETE /notes/{id}            — Delete note

  GET    /health                — Health check
"""

import logging
from datetime import datetime, timezone
from typing import Optional, Any

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import JSONResponse

from models.schemas import (
    ChatRequest, ChatResponse,
    SessionCreate,
    TaskCreate, TaskUpdate,
    EventCreate, EventUpdate,
    NoteCreate, NoteUpdate,
    APIResponse,
)
from db import firestore_client as db

logger = logging.getLogger(__name__)

router = APIRouter()

# Module-level runner reference — assigned by main.py lifespan before first request
_runner: Any = None


# ── Dependency: agent runner (injected from app state) ───────────────────────

def get_runner(request):
    """Extract the ADK runner from app state."""
    return request.app.state.runner


# ══════════════════════════════════════════════════════════════════════════════
# HEALTH
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "AI Task Manager",
    }


# ══════════════════════════════════════════════════════════════════════════════
# CHAT (main agent endpoint)
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(body: ChatRequest):
    """
    Send a message to the AI orchestrator and receive a response.
    Manages session context automatically.
    """
    from google.genai.types import Content, Part

    # Grab runner injected at startup
    runner = _runner  # module-level reference set by main.py lifespan

    try:
        APP_NAME = "ai_task_manager"
        session_id = body.session_id

        # ── Ensure an ADK session exists (InMemorySessionService is the source of truth) ──
        if session_id:
            # Try to retrieve the existing ADK session
            adk_session = await runner.session_service.get_session(
                app_name=APP_NAME,
                user_id=body.user_id,
                session_id=session_id,
            )
            if adk_session is None:
                # Server was restarted — InMemorySessionService lost the session.
                # Create a fresh ADK session (new ID) so the runner is happy.
                adk_session = await runner.session_service.create_session(
                    app_name=APP_NAME,
                    user_id=body.user_id,
                )
                session_id = adk_session.id
                # Create matching Firestore record for the new session ID
                await db.create_session_with_id(session_id, body.user_id)
        else:
            # Brand-new conversation — let ADK create the session and own the ID
            adk_session = await runner.session_service.create_session(
                app_name=APP_NAME,
                user_id=body.user_id,
            )
            session_id = adk_session.id
            await db.create_session_with_id(session_id, body.user_id)

        # Persist user message to Firestore
        await db.append_message(session_id, "user", body.message)

        # Enrich message with user context
        enriched_message = (
            f"[Context: user_id='{body.user_id}', session_id='{session_id}']\n\n{body.message}"
        )

        # runner.run_async() is an async generator — iterate to find the final response
        final_response = ""
        async for event in runner.run_async(
            user_id=body.user_id,
            session_id=session_id,
            new_message=Content(role="user", parts=[Part(text=enriched_message)]),
        ):
            if event.is_final_response():
                if event.content and event.content.parts:
                    final_response = event.content.parts[0].text
                break

        if not final_response:
            final_response = "I processed your request but didn't generate a response. Please try again."

        # Persist assistant response
        await db.append_message(session_id, "assistant", final_response)

        return ChatResponse(
            response=final_response,
            session_id=session_id,
            user_id=body.user_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    except Exception as e:
        logger.exception("Chat endpoint error")
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════════════
# SESSIONS
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/sessions", tags=["Sessions"])
async def create_session(body: SessionCreate):
    session = await db.create_session(body.user_id)
    return APIResponse(success=True, data=session)


@router.get("/sessions/{session_id}", tags=["Sessions"])
async def get_session(session_id: str):
    session = await db.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return APIResponse(success=True, data=session)


# ══════════════════════════════════════════════════════════════════════════════
# TASKS  (direct REST — no agent)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/tasks", tags=["Tasks"])
async def list_tasks(
    user_id: str = Query(..., description="User ID"),
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
):
    tasks = await db.list_tasks(user_id, status=status, priority=priority)
    return APIResponse(success=True, data=tasks)


@router.post("/tasks", tags=["Tasks"])
async def create_task(body: TaskCreate, user_id: str = Query(...)):
    task = await db.create_task(user_id, body.model_dump())
    return APIResponse(success=True, data=task, message="Task created")


@router.get("/tasks/{task_id}", tags=["Tasks"])
async def get_task(task_id: str):
    task = await db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return APIResponse(success=True, data=task)


@router.patch("/tasks/{task_id}", tags=["Tasks"])
async def update_task(task_id: str, body: TaskUpdate):
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    task = await db.update_task(task_id, updates)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return APIResponse(success=True, data=task, message="Task updated")


@router.delete("/tasks/{task_id}", tags=["Tasks"])
async def delete_task(task_id: str):
    deleted = await db.delete_task(task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")
    return APIResponse(success=True, message="Task deleted")


# ══════════════════════════════════════════════════════════════════════════════
# EVENTS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/events", tags=["Events"])
async def list_events(
    user_id: str = Query(...),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
):
    events = await db.list_events(user_id, date_from=date_from, date_to=date_to)
    return APIResponse(success=True, data=events)


@router.post("/events", tags=["Events"])
async def create_event(body: EventCreate, user_id: str = Query(...)):
    event = await db.create_event(user_id, body.model_dump())
    return APIResponse(success=True, data=event, message="Event created")


@router.get("/events/{event_id}", tags=["Events"])
async def get_event(event_id: str):
    event = await db.get_event(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return APIResponse(success=True, data=event)


@router.patch("/events/{event_id}", tags=["Events"])
async def update_event(event_id: str, body: EventUpdate):
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    event = await db.update_event(event_id, updates)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return APIResponse(success=True, data=event, message="Event updated")


@router.delete("/events/{event_id}", tags=["Events"])
async def delete_event(event_id: str):
    deleted = await db.delete_event(event_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Event not found")
    return APIResponse(success=True, message="Event deleted")


# ══════════════════════════════════════════════════════════════════════════════
# NOTES
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/notes", tags=["Notes"])
async def list_notes(
    user_id: str = Query(...),
    tag: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
):
    if search:
        notes = await db.search_notes(user_id, search)
    else:
        notes = await db.list_notes(user_id, tag=tag)
    return APIResponse(success=True, data=notes)


@router.post("/notes", tags=["Notes"])
async def create_note(body: NoteCreate, user_id: str = Query(...)):
    note = await db.create_note(user_id, body.model_dump())
    return APIResponse(success=True, data=note, message="Note created")


@router.get("/notes/{note_id}", tags=["Notes"])
async def get_note(note_id: str):
    note = await db.get_note(note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return APIResponse(success=True, data=note)


@router.patch("/notes/{note_id}", tags=["Notes"])
async def update_note(note_id: str, body: NoteUpdate):
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    note = await db.update_note(note_id, updates)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return APIResponse(success=True, data=note, message="Note updated")


@router.delete("/notes/{note_id}", tags=["Notes"])
async def delete_note(note_id: str):
    deleted = await db.delete_note(note_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Note not found")
    return APIResponse(success=True, message="Note deleted")