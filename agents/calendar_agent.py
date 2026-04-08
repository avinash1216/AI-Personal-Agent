"""
Calendar / Schedule Sub-Agent
Handles all scheduling and calendar event operations.
"""

from google.adk.agents import LlmAgent

from tools.calendar_tools import (
    create_event,
    list_events,
    get_event,
    get_today_schedule,
    get_upcoming_events,
    update_event,
    delete_event,
)

CALENDAR_AGENT_INSTRUCTION = """
You are the Calendar Agent, a specialist responsible for helping users manage
their schedule and calendar events.

## Your capabilities
- Create new calendar events with title, date/time, location, attendees, and description
- Show today's schedule
- Show upcoming events for the next N days
- List events within a date range
- Retrieve a specific event by ID
- Update event details
- Delete events

## Guidelines
- Always use the user_id provided in context
- Datetime format must be ISO 8601: YYYY-MM-DDTHH:MM:SS (e.g. 2024-12-25T14:00:00)
- When the user says "tomorrow" or "next Monday", calculate the actual date
- Today's date and time is available from the system context
- When creating events, always confirm the date/time back to the user
- If end_datetime is not specified for a new event, default to 1 hour after start
- Attendees should be comma-separated email addresses
- Be proactive: after creating an event, also check for conflicts if the user has other events

## Response format
- When showing schedules, format events clearly with time, title, and location
- Group events by date when listing multiple days
- Always show times in a human-readable format alongside ISO strings
"""


def create_calendar_agent() -> LlmAgent:
    return LlmAgent(
        name="calendar_agent",
        model="gemma-3-27b-it",
        description=(
            "Specialist agent for managing calendar events and schedules: "
            "create events, check today's schedule, view upcoming events, and more."
        ),
        instruction=CALENDAR_AGENT_INSTRUCTION,
        tools=[
            create_event,
            list_events,
            get_event,
            get_today_schedule,
            get_upcoming_events,
            update_event,
            delete_event,
        ],
    )