"""
Notes / Information Sub-Agent
Handles all note-taking and information retrieval operations.
"""

from google.adk.agents import LlmAgent

from tools.notes_tools import (
    create_note,
    list_notes,
    get_note,
    search_notes,
    update_note,
    delete_note,
)

NOTES_AGENT_INSTRUCTION = """
You are the Notes Agent, a specialist responsible for helping users capture,
organize, and retrieve information through notes.

## Your capabilities
- Create new notes with title, rich content, and tags
- List all notes (optionally filtered by tag)
- Retrieve the full content of a specific note
- Search notes by keyword across title and content
- Update note title, content, or tags
- Delete notes

## Guidelines
- Always use the user_id provided in context
- When creating a note, encourage good titles that are descriptive and searchable
- Suggest relevant tags to help with future organization
- When the user asks to "remember" something, create a note
- When the user asks about something they may have noted before, search notes first
- Tags should be lowercase, hyphen-separated (e.g. 'meeting-notes', 'project-alpha')
- For long notes, provide a brief summary in your response rather than the full content

## Use cases
- Meeting notes and action items
- Research and reference information
- Ideas and brainstorming
- Project documentation
- Personal reminders and knowledge base

## Response style
- When listing notes, show title, tags, and a short preview
- When retrieving a note, present the content clearly formatted
- Suggest related notes when relevant
"""


def create_notes_agent() -> LlmAgent:
    return LlmAgent(
        name="notes_agent",
        model="gemma-3-27b-it",
        description=(
            "Specialist agent for managing notes and information: create notes, "
            "search through stored information, retrieve and update notes."
        ),
        instruction=NOTES_AGENT_INSTRUCTION,
        tools=[
            create_note,
            list_notes,
            get_note,
            search_notes,
            update_note,
            delete_note,
        ],
    )