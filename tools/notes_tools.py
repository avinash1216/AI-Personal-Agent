"""
Notes / information management tools — registered as async ADK tools.
ADK handles async tool functions natively; no sync wrapper needed.
"""

import json
import logging

from db import firestore_client as db

logger = logging.getLogger(__name__)


async def create_note(
    user_id: str,
    title: str,
    content: str,
    tags: str = "",
) -> str:
    """
    Create a new note and save it for the user.

    Args:
        user_id: The user's unique identifier.
        title: Note title / subject.
        content: The full note content / body text.
        tags: Comma-separated tags for categorization (e.g. 'meeting,project-x').

    Returns:
        JSON string with the created note including its ID.
    """
    try:
        tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
        note = await db.create_note(
            user_id,
            {"title": title, "content": content, "tags": tag_list},
        )
        return json.dumps({"success": True, "note": note})
    except Exception as e:
        logger.exception("create_note failed")
        return json.dumps({"success": False, "error": str(e)})


async def list_notes(user_id: str, tag: str = "") -> str:
    """
    List all notes for the user, optionally filtered by tag.

    Args:
        user_id: The user's unique identifier.
        tag: Filter notes by a specific tag. Leave empty for all notes.

    Returns:
        JSON string with a list of notes (without full content for brevity).
    """
    try:
        notes = await db.list_notes(user_id, tag=tag or None)
        summaries = [
            {
                "id": n["id"],
                "title": n["title"],
                "tags": n.get("tags", []),
                "updated_at": n.get("updated_at"),
                "preview": n.get("content", "")[:120] + ("…" if len(n.get("content", "")) > 120 else ""),
            }
            for n in notes
        ]
        return json.dumps({"success": True, "notes": summaries, "count": len(summaries)})
    except Exception as e:
        logger.exception("list_notes failed")
        return json.dumps({"success": False, "error": str(e)})


async def get_note(note_id: str) -> str:
    """
    Retrieve the full content of a note by its ID.

    Args:
        note_id: The note's unique identifier (UUID).

    Returns:
        JSON string with the full note content.
    """
    try:
        note = await db.get_note(note_id)
        if note:
            return json.dumps({"success": True, "note": note})
        return json.dumps({"success": False, "error": f"Note {note_id} not found"})
    except Exception as e:
        logger.exception("get_note failed")
        return json.dumps({"success": False, "error": str(e)})


async def search_notes(user_id: str, keyword: str) -> str:
    """
    Search notes by keyword across title and content.

    Args:
        user_id: The user's unique identifier.
        keyword: Search keyword or phrase to look for.

    Returns:
        JSON string with matching notes.
    """
    try:
        notes = await db.search_notes(user_id, keyword)
        return json.dumps({"success": True, "notes": notes, "count": len(notes), "keyword": keyword})
    except Exception as e:
        logger.exception("search_notes failed")
        return json.dumps({"success": False, "error": str(e)})


async def update_note(
    note_id: str,
    title: str = "",
    content: str = "",
    tags: str = "",
) -> str:
    """
    Update an existing note's title, content, or tags.

    Args:
        note_id: The note's unique identifier.
        title: New title (leave empty to keep current).
        content: New content (leave empty to keep current).
        tags: New comma-separated tags (leave empty to keep current).

    Returns:
        JSON string with the updated note.
    """
    try:
        updates: dict = {}
        if title:   updates["title"]   = title
        if content: updates["content"] = content
        if tags:    updates["tags"]    = [t.strip() for t in tags.split(",") if t.strip()]

        note = await db.update_note(note_id, updates)
        if note:
            return json.dumps({"success": True, "note": note})
        return json.dumps({"success": False, "error": f"Note {note_id} not found"})
    except Exception as e:
        logger.exception("update_note failed")
        return json.dumps({"success": False, "error": str(e)})


async def delete_note(note_id: str) -> str:
    """
    Delete a note permanently.

    Args:
        note_id: The note's unique identifier.

    Returns:
        JSON string confirming deletion.
    """
    try:
        deleted = await db.delete_note(note_id)
        if deleted:
            return json.dumps({"success": True, "message": f"Note {note_id} deleted."})
        return json.dumps({"success": False, "error": f"Note {note_id} not found"})
    except Exception as e:
        logger.exception("delete_note failed")
        return json.dumps({"success": False, "error": str(e)})