"""
Firestore client — thin wrapper around the Google Cloud Firestore SDK.
All collections are scoped under a user_id so the same Firestore database
can serve multiple users without any row-level-security complexity.
"""

import os
import uuid
import logging
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

logger = logging.getLogger(__name__)

# ── Singleton client ──────────────────────────────────────────────────────────

_client: Optional[firestore.AsyncClient] = None


def get_client() -> firestore.AsyncClient:
    global _client
    if _client is None:
        project = os.getenv("GOOGLE_CLOUD_PROJECT")
        database = os.getenv("FIRESTORE_DATABASE", "(default)")
        _client = firestore.AsyncClient(project=project, database=database)
    return _client


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_id() -> str:
    return str(uuid.uuid4())


# ── Helper ────────────────────────────────────────────────────────────────────

async def _get_doc(collection: str, doc_id: str) -> Optional[Dict[str, Any]]:
    db = get_client()
    ref = db.collection(collection).document(doc_id)
    snap = await ref.get()
    if snap.exists:
        return {"id": snap.id, **snap.to_dict()}
    return None


async def _list_docs(
    collection: str,
    filters: Optional[List[tuple]] = None,
    order_by: Optional[str] = None,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    db = get_client()
    query = db.collection(collection)
    if filters:
        for field, op, value in filters:
            query = query.where(filter=FieldFilter(field, op, value))
    # NOTE: Do NOT add order_by to the Firestore query when combined with
    # equality/range filters — that requires a composite index for every
    # field combination. Sort client-side instead.
    query = query.limit(limit)
    docs = []
    async for snap in query.stream():
        docs.append({"id": snap.id, **snap.to_dict()})
    # Client-side sort (stable, handles missing fields gracefully)
    if order_by:
        docs.sort(key=lambda d: d.get(order_by) or "", reverse=False)
    return docs


# ══════════════════════════════════════════════════════════════════════════════
# TASKS
# ══════════════════════════════════════════════════════════════════════════════

async def create_task(user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
    db = get_client()
    task_id = _new_id()
    now = _now()
    doc = {
        "user_id": user_id,
        "title": data.get("title", "Untitled"),
        "description": data.get("description", ""),
        "priority": data.get("priority", "medium"),
        "status": "pending",
        "due_date": data.get("due_date"),
        "tags": data.get("tags", []),
        "created_at": now,
        "updated_at": now,
    }
    await db.collection("tasks").document(task_id).set(doc)
    return {"id": task_id, **doc}


async def get_task(task_id: str) -> Optional[Dict[str, Any]]:
    return await _get_doc("tasks", task_id)


async def list_tasks(
    user_id: str,
    status: Optional[str] = None,
    priority: Optional[str] = None,
) -> List[Dict[str, Any]]:
    filters = [("user_id", "==", user_id)]
    if status:
        filters.append(("status", "==", status))
    if priority:
        filters.append(("priority", "==", priority))
    return await _list_docs("tasks", filters=filters, order_by="created_at")


async def update_task(task_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    db = get_client()
    ref = db.collection("tasks").document(task_id)
    snap = await ref.get()
    if not snap.exists:
        return None
    data["updated_at"] = _now()
    # Remove None values so we don't overwrite existing fields with null
    clean = {k: v for k, v in data.items() if v is not None}
    await ref.update(clean)
    updated = await ref.get()
    return {"id": updated.id, **updated.to_dict()}


async def delete_task(task_id: str) -> bool:
    db = get_client()
    ref = db.collection("tasks").document(task_id)
    snap = await ref.get()
    if not snap.exists:
        return False
    await ref.delete()
    return True


# ══════════════════════════════════════════════════════════════════════════════
# CALENDAR EVENTS
# ══════════════════════════════════════════════════════════════════════════════

async def create_event(user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
    db = get_client()
    event_id = _new_id()
    now = _now()
    doc = {
        "user_id": user_id,
        "title": data.get("title", "Untitled Event"),
        "description": data.get("description", ""),
        "start_datetime": data.get("start_datetime"),
        "end_datetime": data.get("end_datetime"),
        "location": data.get("location", ""),
        "attendees": data.get("attendees", []),
        "created_at": now,
        "updated_at": now,
    }
    await db.collection("events").document(event_id).set(doc)
    return {"id": event_id, **doc}


async def get_event(event_id: str) -> Optional[Dict[str, Any]]:
    return await _get_doc("events", event_id)


async def list_events(
    user_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> List[Dict[str, Any]]:
    filters = [("user_id", "==", user_id)]
    if date_from:
        filters.append(("start_datetime", ">=", date_from))
    if date_to:
        filters.append(("start_datetime", "<=", date_to))
    return await _list_docs("events", filters=filters, order_by="start_datetime")


async def update_event(event_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    db = get_client()
    ref = db.collection("events").document(event_id)
    snap = await ref.get()
    if not snap.exists:
        return None
    data["updated_at"] = _now()
    clean = {k: v for k, v in data.items() if v is not None}
    await ref.update(clean)
    updated = await ref.get()
    return {"id": updated.id, **updated.to_dict()}


async def delete_event(event_id: str) -> bool:
    db = get_client()
    ref = db.collection("events").document(event_id)
    snap = await ref.get()
    if not snap.exists:
        return False
    await ref.delete()
    return True


# ══════════════════════════════════════════════════════════════════════════════
# NOTES
# ══════════════════════════════════════════════════════════════════════════════

async def create_note(user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
    db = get_client()
    note_id = _new_id()
    now = _now()
    doc = {
        "user_id": user_id,
        "title": data.get("title", "Untitled Note"),
        "content": data.get("content", ""),
        "tags": data.get("tags", []),
        "created_at": now,
        "updated_at": now,
    }
    await db.collection("notes").document(note_id).set(doc)
    return {"id": note_id, **doc}


async def get_note(note_id: str) -> Optional[Dict[str, Any]]:
    return await _get_doc("notes", note_id)


async def list_notes(user_id: str, tag: Optional[str] = None) -> List[Dict[str, Any]]:
    filters = [("user_id", "==", user_id)]
    if tag:
        filters.append(("tags", "array_contains", tag))
    return await _list_docs("notes", filters=filters, order_by="updated_at")


async def search_notes(user_id: str, keyword: str) -> List[Dict[str, Any]]:
    """Simple keyword search across title and content (client-side filter)."""
    all_notes = await list_notes(user_id)
    keyword_lower = keyword.lower()
    return [
        n for n in all_notes
        if keyword_lower in n.get("title", "").lower()
        or keyword_lower in n.get("content", "").lower()
    ]


async def update_note(note_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    db = get_client()
    ref = db.collection("notes").document(note_id)
    snap = await ref.get()
    if not snap.exists:
        return None
    data["updated_at"] = _now()
    clean = {k: v for k, v in data.items() if v is not None}
    await ref.update(clean)
    updated = await ref.get()
    return {"id": updated.id, **updated.to_dict()}


async def delete_note(note_id: str) -> bool:
    db = get_client()
    ref = db.collection("notes").document(note_id)
    snap = await ref.get()
    if not snap.exists:
        return False
    await ref.delete()
    return True


# ══════════════════════════════════════════════════════════════════════════════
# SESSIONS  (conversation history)
# ══════════════════════════════════════════════════════════════════════════════

async def create_session(user_id: str) -> Dict[str, Any]:
    db = get_client()
    session_id = _new_id()
    now = _now()
    doc = {
        "user_id": user_id,
        "created_at": now,
        "updated_at": now,
        "messages": [],
    }
    await db.collection("sessions").document(session_id).set(doc)
    return {"id": session_id, **doc}


async def create_session_with_id(session_id: str, user_id: str) -> Dict[str, Any]:
    """Create a Firestore session record using a caller-provided ID (e.g. ADK session ID)."""
    db = get_client()
    now = _now()
    doc = {
        "user_id": user_id,
        "created_at": now,
        "updated_at": now,
        "messages": [],
    }
    await db.collection("sessions").document(session_id).set(doc)
    return {"id": session_id, **doc}


async def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    return await _get_doc("sessions", session_id)


async def append_message(session_id: str, role: str, content: str) -> None:
    db = get_client()
    ref = db.collection("sessions").document(session_id)
    message = {"role": role, "content": content, "timestamp": _now()}
    await ref.update(
        {
            "messages": firestore.ArrayUnion([message]),
            "updated_at": _now(),
        }
    )