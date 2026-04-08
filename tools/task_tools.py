"""
Task tools — registered as async ADK tools.
ADK handles async tool functions natively; no sync wrapper needed.
"""

import json
import logging
from typing import Optional

from db import firestore_client as db

logger = logging.getLogger(__name__)


async def create_task(
    user_id: str,
    title: str,
    description: str = "",
    priority: str = "medium",
    due_date: Optional[str] = None,
    tags: str = "",
) -> str:
    """
    Create a new task for the user.

    Args:
        user_id: The user's unique identifier.
        title: Short, descriptive task title.
        description: Detailed description of the task.
        priority: Task priority — 'low', 'medium', or 'high'.
        due_date: Due date in YYYY-MM-DD format, or empty string if none.
        tags: Comma-separated list of tags (e.g. 'work,urgent').

    Returns:
        JSON string with the created task details including its ID.
    """
    try:
        tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
        task = await db.create_task(
            user_id,
            {
                "title": title,
                "description": description,
                "priority": priority,
                "due_date": due_date or None,
                "tags": tag_list,
            },
        )
        return json.dumps({"success": True, "task": task})
    except Exception as e:
        logger.exception("create_task failed")
        return json.dumps({"success": False, "error": str(e)})


async def list_tasks(
    user_id: str,
    status: str = "",
    priority: str = "",
) -> str:
    """
    List all tasks for the user, with optional status/priority filters.

    Args:
        user_id: The user's unique identifier.
        status: Filter by status — 'pending', 'in_progress', 'completed', or 'cancelled'. Leave empty for all.
        priority: Filter by priority — 'low', 'medium', or 'high'. Leave empty for all.

    Returns:
        JSON string with a list of tasks.
    """
    try:
        tasks = await db.list_tasks(
            user_id,
            status=status or None,
            priority=priority or None,
        )
        return json.dumps({"success": True, "tasks": tasks, "count": len(tasks)})
    except Exception as e:
        logger.exception("list_tasks failed")
        return json.dumps({"success": False, "error": str(e)})


async def get_task(task_id: str) -> str:
    """
    Retrieve a single task by its ID.

    Args:
        task_id: The task's unique identifier (UUID).

    Returns:
        JSON string with task details, or an error if not found.
    """
    try:
        task = await db.get_task(task_id)
        if task:
            return json.dumps({"success": True, "task": task})
        return json.dumps({"success": False, "error": f"Task {task_id} not found"})
    except Exception as e:
        logger.exception("get_task failed")
        return json.dumps({"success": False, "error": str(e)})


async def update_task(
    task_id: str,
    title: str = "",
    description: str = "",
    status: str = "",
    priority: str = "",
    due_date: str = "",
    tags: str = "",
) -> str:
    """
    Update one or more fields of an existing task.

    Args:
        task_id: The task's unique identifier.
        title: New title (leave empty to keep current).
        description: New description (leave empty to keep current).
        status: New status — 'pending', 'in_progress', 'completed', or 'cancelled'.
        priority: New priority — 'low', 'medium', or 'high'.
        due_date: New due date YYYY-MM-DD (leave empty to keep current).
        tags: New comma-separated tags (leave empty to keep current).

    Returns:
        JSON string with the updated task.
    """
    try:
        updates: dict = {}
        if title:       updates["title"]       = title
        if description: updates["description"] = description
        if status:      updates["status"]      = status
        if priority:    updates["priority"]    = priority
        if due_date:    updates["due_date"]    = due_date
        if tags:        updates["tags"]        = [t.strip() for t in tags.split(",") if t.strip()]

        task = await db.update_task(task_id, updates)
        if task:
            return json.dumps({"success": True, "task": task})
        return json.dumps({"success": False, "error": f"Task {task_id} not found"})
    except Exception as e:
        logger.exception("update_task failed")
        return json.dumps({"success": False, "error": str(e)})


async def delete_task(task_id: str) -> str:
    """
    Delete a task permanently.

    Args:
        task_id: The task's unique identifier.

    Returns:
        JSON string confirming deletion.
    """
    try:
        deleted = await db.delete_task(task_id)
        if deleted:
            return json.dumps({"success": True, "message": f"Task {task_id} deleted."})
        return json.dumps({"success": False, "error": f"Task {task_id} not found"})
    except Exception as e:
        logger.exception("delete_task failed")
        return json.dumps({"success": False, "error": str(e)})


async def mark_task_complete(task_id: str) -> str:
    """
    Convenience tool: mark a task as completed.

    Args:
        task_id: The task's unique identifier.

    Returns:
        JSON string with the updated task.
    """
    return await update_task(task_id, status="completed")