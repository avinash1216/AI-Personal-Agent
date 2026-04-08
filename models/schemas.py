from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime
from enum import Enum


class TaskStatus(str, Enum):
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"
    cancelled = "cancelled"


class TaskPriority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


# ── Task schemas ──────────────────────────────────────────────────────────────

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    priority: TaskPriority = TaskPriority.medium
    due_date: Optional[str] = None          # ISO date string  YYYY-MM-DD
    tags: List[str] = []


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    due_date: Optional[str] = None
    tags: Optional[List[str]] = None


class Task(BaseModel):
    id: str
    title: str
    description: str = ""
    priority: TaskPriority = TaskPriority.medium
    status: TaskStatus = TaskStatus.pending
    due_date: Optional[str] = None
    tags: List[str] = []
    user_id: str
    created_at: str
    updated_at: str


# ── Calendar event schemas ────────────────────────────────────────────────────

class EventCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    start_datetime: str         # ISO datetime  YYYY-MM-DDTHH:MM:SS
    end_datetime: str
    location: Optional[str] = ""
    attendees: List[str] = []


class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    start_datetime: Optional[str] = None
    end_datetime: Optional[str] = None
    location: Optional[str] = None
    attendees: Optional[List[str]] = None


class CalendarEvent(BaseModel):
    id: str
    title: str
    description: str = ""
    start_datetime: str
    end_datetime: str
    location: str = ""
    attendees: List[str] = []
    user_id: str
    created_at: str
    updated_at: str


# ── Note schemas ──────────────────────────────────────────────────────────────

class NoteCreate(BaseModel):
    title: str
    content: str
    tags: List[str] = []


class NoteUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    tags: Optional[List[str]] = None


class Note(BaseModel):
    id: str
    title: str
    content: str
    tags: List[str] = []
    user_id: str
    created_at: str
    updated_at: str


# ── Chat / session schemas ────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str           # "user" | "assistant"
    content: str
    timestamp: str


class ChatRequest(BaseModel):
    message: str
    user_id: str = "default_user"
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    session_id: str
    user_id: str
    timestamp: str


class SessionCreate(BaseModel):
    user_id: str


class Session(BaseModel):
    id: str
    user_id: str
    created_at: str
    messages: List[ChatMessage] = []


# ── Generic API response ──────────────────────────────────────────────────────

class APIResponse(BaseModel):
    success: bool
    data: Optional[Any] = None
    message: Optional[str] = None
    error: Optional[str] = None