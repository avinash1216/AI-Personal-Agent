"""
Calendar / schedule tools — registered as async ADK tools.
ADK handles async tool functions natively; no sync wrapper needed.
"""

import json
import logging
from datetime import datetime, timezone, timedelta

from db import firestore_client as db

logger = logging.getLogger(__name__)


async def create_event(
    user_id: str,
    title: str,
    start_datetime: str,
    end_datetime: str,
    description: str = "",
    location: str = "",
    attendees: str = "",
) -> str:
    """
    Create a new calendar event.

    Args:
        user_id: The user's unique identifier.
        title: Event title.
        start_datetime: Start date-time in ISO format YYYY-MM-DDTHH:MM:SS.
        end_datetime: End date-time in ISO format YYYY-MM-DDTHH:MM:SS.
        description: Optional event description.
        location: Optional location or meeting URL.
        attendees: Comma-separated list of attendee email addresses.

    Returns:
        JSON string with the created event details.
    """
    try:
        attendee_list = (
            [a.strip() for a in attendees.split(",") if a.strip()] if attendees else []
        )
        event = await db.create_event(
            user_id,
            {
                "title": title,
                "description": description,
                "start_datetime": start_datetime,
                "end_datetime": end_datetime,
                "location": location,
                "attendees": attendee_list,
            },
        )
        return json.dumps({"success": True, "event": event})
    except Exception as e:
        logger.exception("create_event failed")
        return json.dumps({"success": False, "error": str(e)})


async def list_events(
    user_id: str,
    date_from: str = "",
    date_to: str = "",
) -> str:
    """
    List calendar events for the user, optionally filtered by date range.

    Args:
        user_id: The user's unique identifier.
        date_from: Start of date range (ISO format). Leave empty to get all past events too.
        date_to: End of date range (ISO format). Leave empty for no upper bound.

    Returns:
        JSON string with a list of events.
    """
    try:
        events = await db.list_events(
            user_id,
            date_from=date_from or None,
            date_to=date_to or None,
        )
        return json.dumps({"success": True, "events": events, "count": len(events)})
    except Exception as e:
        logger.exception("list_events failed")
        return json.dumps({"success": False, "error": str(e)})


async def get_today_schedule(user_id: str) -> str:
    """
    Retrieve today's calendar events for the user.

    Args:
        user_id: The user's unique identifier.

    Returns:
        JSON string with today's events.
    """
    try:
        today = datetime.now(timezone.utc).date()
        date_from = f"{today}T00:00:00"
        date_to   = f"{today}T23:59:59"
        events = await db.list_events(user_id, date_from=date_from, date_to=date_to)
        return json.dumps(
            {
                "success": True,
                "date": str(today),
                "events": events,
                "count": len(events),
            }
        )
    except Exception as e:
        logger.exception("get_today_schedule failed")
        return json.dumps({"success": False, "error": str(e)})


async def get_upcoming_events(user_id: str, days: int = 7) -> str:
    """
    Get upcoming events for the next N days.

    Args:
        user_id: The user's unique identifier.
        days: Number of days ahead to look (default 7).

    Returns:
        JSON string with upcoming events.
    """
    try:
        now = datetime.now(timezone.utc)
        date_from = now.isoformat()
        date_to   = (now + timedelta(days=days)).isoformat()
        events = await db.list_events(user_id, date_from=date_from, date_to=date_to)
        return json.dumps(
            {
                "success": True,
                "events": events,
                "count": len(events),
                "days_ahead": days,
            }
        )
    except Exception as e:
        logger.exception("get_upcoming_events failed")
        return json.dumps({"success": False, "error": str(e)})


async def get_event(event_id: str) -> str:
    """
    Retrieve a single calendar event by its ID.

    Args:
        event_id: The event's unique identifier (UUID).

    Returns:
        JSON string with event details.
    """
    try:
        event = await db.get_event(event_id)
        if event:
            return json.dumps({"success": True, "event": event})
        return json.dumps({"success": False, "error": f"Event {event_id} not found"})
    except Exception as e:
        logger.exception("get_event failed")
        return json.dumps({"success": False, "error": str(e)})


async def update_event(
    event_id: str,
    title: str = "",
    description: str = "",
    start_datetime: str = "",
    end_datetime: str = "",
    location: str = "",
    attendees: str = "",
) -> str:
    """
    Update fields on an existing calendar event.

    Args:
        event_id: The event's unique identifier.
        title: New title (leave empty to keep current).
        description: New description.
        start_datetime: New start datetime ISO format.
        end_datetime: New end datetime ISO format.
        location: New location.
        attendees: New comma-separated attendee emails.

    Returns:
        JSON string with the updated event.
    """
    try:
        updates: dict = {}
        if title:          updates["title"]          = title
        if description:    updates["description"]    = description
        if start_datetime: updates["start_datetime"] = start_datetime
        if end_datetime:   updates["end_datetime"]   = end_datetime
        if location:       updates["location"]       = location
        if attendees:      updates["attendees"]      = [a.strip() for a in attendees.split(",") if a.strip()]

        event = await db.update_event(event_id, updates)
        if event:
            return json.dumps({"success": True, "event": event})
        return json.dumps({"success": False, "error": f"Event {event_id} not found"})
    except Exception as e:
        logger.exception("update_event failed")
        return json.dumps({"success": False, "error": str(e)})


async def delete_event(event_id: str) -> str:
    """
    Delete a calendar event permanently.

    Args:
        event_id: The event's unique identifier.

    Returns:
        JSON string confirming deletion.
    """
    try:
        deleted = await db.delete_event(event_id)
        if deleted:
            return json.dumps({"success": True, "message": f"Event {event_id} deleted."})
        return json.dumps({"success": False, "error": f"Event {event_id} not found"})
    except Exception as e:
        logger.exception("delete_event failed")
        return json.dumps({"success": False, "error": str(e)})