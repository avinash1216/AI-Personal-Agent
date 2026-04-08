"""
Streamlit UI for the AI Personal Agent.
Connects to the FastAPI backend running on localhost:8080.
"""

import streamlit as st
import httpx
import json
from datetime import datetime, date, timedelta
from typing import Optional

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Personal Agent",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)

import os

# ── Constants ─────────────────────────────────────────────────────────────────
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8080")
API_BASE = f"{BACKEND_URL}/api/v1"
DEFAULT_USER = os.getenv("DEFAULT_USER", "user_001")

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* Global font — safe selector */
html, body { font-family: 'Inter', sans-serif; }

/* Hide ONLY the footer deploy button — nothing else */
footer { visibility: hidden; }

/* ── Sidebar ─────────────────────────────────────────────────────────────── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f0f1a 0%, #1a1a2e 100%) !important;
    border-right: 1px solid #2d2d4e !important;
}
/* Make sidebar text light */
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] div {
    color: #e0e0ff !important;
}
/* Ensure sidebar toggle arrow is always visible */
[data-testid="collapsedControl"],
button[kind="header"] {
    visibility: visible !important;
    display: flex !important;
    color: #e0e0ff !important;
}

/* ── Chat bubbles ─────────────────────────────────────────────────────────── */
.user-bubble {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 12px 18px;
    border-radius: 18px 18px 4px 18px;
    margin: 8px 0 8px 20%;
    max-width: 80%;
    float: right;
    clear: both;
    box-shadow: 0 4px 15px rgba(102,126,234,0.3);
    font-size: 0.95rem;
    line-height: 1.5;
}
.ai-bubble {
    background: #1e1e3a;
    color: #e0e0ff;
    border: 1px solid #2d2d4e;
    padding: 12px 18px;
    border-radius: 18px 18px 18px 4px;
    margin: 8px 20% 8px 0;
    max-width: 80%;
    float: left;
    clear: both;
    box-shadow: 0 4px 15px rgba(0,0,0,0.3);
    font-size: 0.95rem;
    line-height: 1.5;
}
.chat-container { padding: 10px 0; min-height: 60px; }
.clearfix { clear: both; }

/* ── Cards ───────────────────────────────────────────────────────────────── */
.card {
    background: #1e1e3a;
    border: 1px solid #2d2d4e;
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 12px;
}
.card:hover { border-color: #667eea; }

/* ── Priority / status badges ────────────────────────────────────────────── */
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
.badge-high       { background:#ff4b4b22; color:#ff6b6b; border:1px solid #ff4b4b44; }
.badge-medium     { background:#ffa50022; color:#ffb347; border:1px solid #ffa50044; }
.badge-low        { background:#00c85322; color:#00e676; border:1px solid #00c85344; }
.badge-pending    { background:#667eea22; color:#667eea; border:1px solid #667eea44; }
.badge-completed  { background:#00c85322; color:#00e676; border:1px solid #00c85344; }
.badge-cancelled  { background:#ff4b4b22; color:#ff6b6b; border:1px solid #ff4b4b44; }
.badge-in_progress{ background:#ffa50022; color:#ffb347; border:1px solid #ffa50044; }

/* ── Section headers ────────────────────────────────────────────────────── */
.section-header { font-size:1.6rem; font-weight:700; color:#e0e0ff; margin-bottom:6px; }
.section-sub    { color:#8888aa; font-size:0.9rem; margin-bottom:24px; }

/* ── Metric boxes ───────────────────────────────────────────────────────── */
.metric-box {
    background: linear-gradient(135deg, #1e1e3a, #16213e);
    border: 1px solid #2d2d4e;
    border-radius: 12px;
    padding: 20px;
    text-align: center;
}
.metric-value { font-size:2rem; font-weight:700; color:#667eea; }
.metric-label { font-size:0.8rem; color:#8888aa; text-transform:uppercase; letter-spacing:1px; }

/* ── Note cards ─────────────────────────────────────────────────────────── */
.note-card {
    background: #1e1e3a;
    border: 1px solid #2d2d4e;
    border-radius: 12px;
    padding: 16px;
    height: 160px;
    overflow: hidden;
    position: relative;
    transition: all 0.2s;
}
.note-card:hover { border-color:#667eea; transform:translateY(-2px); box-shadow:0 8px 25px rgba(102,126,234,0.2); }
.note-title   { font-weight:600; color:#e0e0ff; margin-bottom:8px; font-size:0.95rem; }
.note-preview { color:#8888aa; font-size:0.82rem; line-height:1.5; }
.note-tags    { position:absolute; bottom:12px; left:16px; right:16px; }
.tag { display:inline-block; background:#667eea22; color:#667eea; border-radius:4px; padding:2px 8px; font-size:0.72rem; margin-right:4px; }
</style>
""", unsafe_allow_html=True)

# ── API helpers ───────────────────────────────────────────────────────────────

def api_get(path: str, params: dict = None):
    try:
        r = httpx.get(f"{API_BASE}{path}", params=params, timeout=15)
        return r.json() if r.status_code == 200 else None
    except Exception as e:
        st.error(f"API error: {e}")
        return None

def api_post(path: str, data: dict = None, params: dict = None):
    try:
        r = httpx.post(f"{API_BASE}{path}", json=data, params=params, timeout=30)
        return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None

def api_patch(path: str, data: dict, params: dict = None):
    try:
        r = httpx.patch(f"{API_BASE}{path}", json=data, params=params, timeout=15)
        return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None

def api_delete(path: str):
    try:
        r = httpx.delete(f"{API_BASE}{path}", timeout=15)
        return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None


# ── Session state init ────────────────────────────────────────────────────────

if "messages"    not in st.session_state: st.session_state.messages    = []
if "session_id"  not in st.session_state: st.session_state.session_id  = None
if "page"        not in st.session_state: st.session_state.page        = "💬 Chat"
if "user_id"     not in st.session_state: st.session_state.user_id     = DEFAULT_USER
if "view_note"   not in st.session_state: st.session_state.view_note   = None


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## 🤖 AI Personal Agent")
    st.markdown("---")

    # User ID
    user_id = st.text_input("👤 User ID", value=st.session_state.user_id, key="user_id_input")
    st.session_state.user_id = user_id
    st.markdown("---")

    # Navigation
    st.markdown("### Navigation")
    pages = ["💬 Chat", "✅ Tasks", "📅 Calendar", "📝 Notes"]
    for p in pages:
        if st.button(p, key=f"nav_{p}", use_container_width=True):
            st.session_state.page = p

    st.markdown("---")

    # Backend status
    health = api_get("/health")
    if health and health.get("status") == "ok":
        st.success("🟢 Backend connected")
    else:
        st.error("🔴 Backend offline\nStart: `python main.py`")

    st.markdown("---")
    st.markdown(
        "<div style='color:#555; font-size:0.75rem;'>Powered by Google ADK + Gemini</div>",
        unsafe_allow_html=True,
    )

page = st.session_state.page


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: CHAT
# ══════════════════════════════════════════════════════════════════════════════

if page == "💬 Chat":
    st.markdown('<div class="section-header">💬 Chat with your AI Agent</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Ask anything — create tasks, schedule events, save notes, or just ask what\'s on your plate.</div>', unsafe_allow_html=True)

    # Example prompts
    examples = [
        "What tasks are pending?",
        "Schedule a team standup tomorrow at 10am",
        "Add a high priority task: review Q4 report by Friday",
        "Save a note about the project discussion",
        "What do I have on my calendar today?",
    ]
    with st.expander("💡 Example prompts", expanded=False):
        cols = st.columns(2)
        for i, ex in enumerate(examples):
            if cols[i % 2].button(ex, key=f"ex_{i}", use_container_width=True):
                st.session_state._prefill = ex

    st.markdown("---")

    # Message history
    chat_html = '<div class="chat-container">'
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            chat_html += f'<div class="user-bubble">🧑 {msg["content"]}</div>'
        else:
            content = msg["content"].replace("\n", "<br>")
            chat_html += f'<div class="ai-bubble">🤖 {content}</div>'
    chat_html += '<div class="clearfix"></div></div>'
    st.markdown(chat_html, unsafe_allow_html=True)

    # Input row
    col_input, col_btn = st.columns([5, 1])
    prefill = st.session_state.pop("_prefill", "")
    with col_input:
        user_input = st.text_input(
            "Message", value=prefill,
            placeholder="Ask me to create a task, schedule an event, save a note…",
            label_visibility="collapsed", key="chat_input"
        )
    with col_btn:
        send = st.button("Send ➤", use_container_width=True, type="primary")

    if send and user_input.strip():
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.spinner("Thinking…"):
            resp = api_post("/chat", {
                "message": user_input,
                "user_id": st.session_state.user_id,
                "session_id": st.session_state.session_id,
            })
        if resp:
            st.session_state.session_id = resp.get("session_id")
            st.session_state.messages.append({"role": "assistant", "content": resp.get("response", "…")})
        st.rerun()

    if st.button("🗑️ Clear conversation", key="clear_chat"):
        st.session_state.messages = []
        st.session_state.session_id = None
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: TASKS
# ══════════════════════════════════════════════════════════════════════════════

elif page == "✅ Tasks":
    st.markdown('<div class="section-header">✅ Task Manager</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Create, track, and manage your to-do list.</div>', unsafe_allow_html=True)

    # Filters
    col_f1, col_f2, col_f3 = st.columns([2, 2, 1])
    with col_f1:
        status_filter = st.selectbox("Filter by status", ["All", "pending", "in_progress", "completed", "cancelled"], key="task_status_filter")
    with col_f2:
        priority_filter = st.selectbox("Filter by priority", ["All", "high", "medium", "low"], key="task_priority_filter")
    with col_f3:
        st.markdown("<br>", unsafe_allow_html=True)
        refresh = st.button("🔄 Refresh", use_container_width=True)

    params = {"user_id": st.session_state.user_id}
    if status_filter != "All":   params["status"]   = status_filter
    if priority_filter != "All": params["priority"] = priority_filter

    data = api_get("/tasks", params=params)
    tasks = data.get("data", []) if data else []

    # Metrics
    all_tasks = api_get("/tasks", {"user_id": st.session_state.user_id})
    all_t = all_tasks.get("data", []) if all_tasks else []

    m1, m2, m3, m4 = st.columns(4)
    def metric_box(col, val, label):
        col.markdown(f'<div class="metric-box"><div class="metric-value">{val}</div><div class="metric-label">{label}</div></div>', unsafe_allow_html=True)

    metric_box(m1, len(all_t), "Total")
    metric_box(m2, sum(1 for t in all_t if t.get("status") == "pending"), "Pending")
    metric_box(m3, sum(1 for t in all_t if t.get("status") == "in_progress"), "In Progress")
    metric_box(m4, sum(1 for t in all_t if t.get("status") == "completed"), "Done")
    st.markdown("<br>", unsafe_allow_html=True)

    # Create task
    with st.expander("➕ Create New Task", expanded=False):
        with st.form("create_task_form"):
            ct_title = st.text_input("Title *")
            ct_desc  = st.text_area("Description", height=80)
            ct_c1, ct_c2, ct_c3 = st.columns(3)
            ct_priority = ct_c1.selectbox("Priority", ["medium", "high", "low"])
            ct_due      = ct_c2.date_input("Due date (optional)", value=None)
            ct_tags     = ct_c3.text_input("Tags (comma-separated)")
            submitted   = st.form_submit_button("Create Task", type="primary")
            if submitted and ct_title:
                body = {
                    "title": ct_title,
                    "description": ct_desc,
                    "priority": ct_priority,
                    "due_date": str(ct_due) if ct_due else None,
                    "tags": [t.strip() for t in ct_tags.split(",") if t.strip()],
                }
                r = api_post("/tasks", body, params={"user_id": st.session_state.user_id})
                if r and r.get("success"):
                    st.success("✅ Task created!")
                    st.rerun()

    st.markdown("---")

    # Task list
    if not tasks:
        st.info("No tasks found. Create one above or ask the agent!")
    for task in tasks:
        pri   = task.get("priority", "medium")
        stat  = task.get("status", "pending")
        title = task.get("title", "Untitled")
        due   = task.get("due_date", "")
        tags  = task.get("tags", [])
        tid   = task.get("id")

        badge_pri  = f'<span class="badge badge-{pri}">{pri}</span>'
        badge_stat = f'<span class="badge badge-{stat}">{stat.replace("_"," ")}</span>'
        tag_html   = " ".join(f'<span class="tag">{t}</span>' for t in tags)
        due_html   = f"<span style='color:#8888aa; font-size:0.8rem'>📅 {due}</span>" if due else ""

        col_card, col_actions = st.columns([5, 2])
        with col_card:
            st.markdown(
                f'<div class="card">'
                f'<div style="font-weight:600; color:#e0e0ff; margin-bottom:6px">{title}</div>'
                f'{badge_pri} {badge_stat} {due_html}'
                f'<div style="margin-top:8px">{tag_html}</div>'
                f'<div style="color:#8888aa; font-size:0.82rem; margin-top:6px">{task.get("description","")[:120]}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        with col_actions:
            st.markdown("<br><br>", unsafe_allow_html=True)
            ac1, ac2 = st.columns(2)
            if stat != "completed":
                if ac1.button("✔ Done", key=f"done_{tid}", use_container_width=True):
                    api_patch(f"/tasks/{tid}", {"status": "completed"})
                    st.rerun()
            if ac2.button("🗑", key=f"del_{tid}", use_container_width=True):
                api_delete(f"/tasks/{tid}")
                st.rerun()
            new_status = st.selectbox(
                "Change status", ["pending", "in_progress", "completed", "cancelled"],
                index=["pending","in_progress","completed","cancelled"].index(stat),
                key=f"st_{tid}", label_visibility="collapsed"
            )
            if new_status != stat:
                api_patch(f"/tasks/{tid}", {"status": new_status})
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: CALENDAR
# ══════════════════════════════════════════════════════════════════════════════

elif page == "📅 Calendar":
    st.markdown('<div class="section-header">📅 Calendar</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Manage your schedule and upcoming events.</div>', unsafe_allow_html=True)

    # Date range filter
    cf1, cf2 = st.columns(2)
    date_from = cf1.date_input("From", value=date.today())
    date_to   = cf2.date_input("To",   value=date.today() + timedelta(days=30))

    params = {
        "user_id": st.session_state.user_id,
        "date_from": f"{date_from}T00:00:00",
        "date_to":   f"{date_to}T23:59:59",
    }
    data   = api_get("/events", params=params)
    events = data.get("data", []) if data else []

    # Today's count callout
    today_str = str(date.today())
    today_events = [e for e in events if e.get("start_datetime", "").startswith(today_str)]
    st.info(f"📌 You have **{len(today_events)}** event(s) today and **{len(events)}** event(s) in the selected range.")

    # Create event
    with st.expander("➕ Create New Event", expanded=False):
        with st.form("create_event_form"):
            ev_title = st.text_input("Event Title *")
            ev_desc  = st.text_area("Description", height=60)
            ec1, ec2 = st.columns(2)
            ev_date  = ec1.date_input("Date", value=date.today())
            ev_start_t = ec1.time_input("Start time", value=datetime.now().replace(minute=0, second=0).time())
            ev_end_t   = ec2.time_input("End time",   value=(datetime.now() + timedelta(hours=1)).replace(minute=0, second=0).time())
            ev_loc   = ec2.text_input("Location / URL")
            ev_att   = st.text_input("Attendees (comma-separated emails)")
            ev_submit = st.form_submit_button("Create Event", type="primary")
            if ev_submit and ev_title:
                body = {
                    "title": ev_title,
                    "description": ev_desc,
                    "start_datetime": f"{ev_date}T{ev_start_t}",
                    "end_datetime":   f"{ev_date}T{ev_end_t}",
                    "location": ev_loc,
                    "attendees": [a.strip() for a in ev_att.split(",") if a.strip()],
                }
                r = api_post("/events", body, params={"user_id": st.session_state.user_id})
                if r and r.get("success"):
                    st.success("📅 Event created!")
                    st.rerun()

    st.markdown("---")

    if not events:
        st.info("No events in this range. Create one above or ask the agent!")
    for ev in sorted(events, key=lambda x: x.get("start_datetime", "")):
        eid   = ev.get("id")
        start = ev.get("start_datetime", "")
        end   = ev.get("end_datetime", "")
        loc   = ev.get("location", "")
        att   = ev.get("attendees", [])

        # Parse & format time
        try:
            dt_start = datetime.fromisoformat(start)
            dt_end   = datetime.fromisoformat(end)
            time_str = f"{dt_start.strftime('%a %d %b')} · {dt_start.strftime('%H:%M')} – {dt_end.strftime('%H:%M')}"
        except Exception:
            time_str = f"{start} → {end}"

        col_ev, col_evdel = st.columns([6, 1])
        with col_ev:
            att_str = ", ".join(att) if att else "No attendees"
            st.markdown(
                f'<div class="card">'
                f'<div style="font-weight:600; color:#e0e0ff; font-size:1rem">{ev.get("title","Untitled")}</div>'
                f'<div style="color:#667eea; font-size:0.85rem; margin:4px 0">🕐 {time_str}</div>'
                f'{"<div style=color:#8888aa;font-size:0.83rem>📍 "+loc+"</div>" if loc else ""}'
                f'<div style="color:#8888aa; font-size:0.82rem">👥 {att_str}</div>'
                f'{"<div style=color:#aaaacc;font-size:0.83rem;margin-top:6px>"+ev.get("description","")[:100]+"</div>" if ev.get("description") else ""}'
                f'</div>',
                unsafe_allow_html=True,
            )
        with col_evdel:
            st.markdown("<br><br><br>", unsafe_allow_html=True)
            if st.button("🗑", key=f"evdel_{eid}", use_container_width=True):
                api_delete(f"/events/{eid}")
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: NOTES
# ══════════════════════════════════════════════════════════════════════════════

elif page == "📝 Notes":
    st.markdown('<div class="section-header">📝 Notes</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Capture ideas, meeting notes, and anything worth remembering.</div>', unsafe_allow_html=True)

    # Search
    search_q = st.text_input("🔍 Search notes", placeholder="Type a keyword…", key="notes_search")

    params = {"user_id": st.session_state.user_id}
    if search_q:
        params["search"] = search_q
    data  = api_get("/notes", params=params)
    notes = data.get("data", []) if data else []

    # Full note viewer
    if st.session_state.view_note:
        note = st.session_state.view_note
        st.markdown("---")
        st.markdown(f"### 📄 {note.get('title')}")
        tags_html = " ".join(f'<span class="tag">{t}</span>' for t in note.get("tags", []))
        st.markdown(tags_html, unsafe_allow_html=True)
        st.markdown(f"<div style='color:#8888aa; font-size:0.8rem; margin:8px 0'>Last updated: {note.get('updated_at','')}</div>", unsafe_allow_html=True)
        st.markdown(note.get("content", ""), unsafe_allow_html=False)
        if st.button("← Back to notes"):
            st.session_state.view_note = None
            st.rerun()
        st.markdown("---")

    # Create note
    with st.expander("➕ Create New Note", expanded=False):
        with st.form("create_note_form"):
            n_title   = st.text_input("Title *")
            n_content = st.text_area("Content *", height=150, placeholder="Write your note here…")
            n_tags    = st.text_input("Tags (comma-separated, e.g. meeting, project-x)")
            n_submit  = st.form_submit_button("Save Note", type="primary")
            if n_submit and n_title and n_content:
                body = {
                    "title": n_title,
                    "content": n_content,
                    "tags": [t.strip() for t in n_tags.split(",") if t.strip()],
                }
                r = api_post("/notes", body, params={"user_id": st.session_state.user_id})
                if r and r.get("success"):
                    st.success("📝 Note saved!")
                    st.rerun()

    notes_label = f'matching "{search_q}"' if search_q else "total"
    st.markdown(f"**{len(notes)} note(s)** {notes_label}")
    st.markdown("---")

    if not notes:
        st.info("No notes found. Create one above or ask the agent to save notes!")
    else:
        # 3-column grid
        cols = st.columns(3)
        for i, note in enumerate(notes):
            nid     = note.get("id")
            title   = note.get("title", "Untitled")
            content = note.get("content", "")
            tags    = note.get("tags", [])
            preview = content[:120] + ("…" if len(content) > 120 else "")
            tag_html = " ".join(f'<span class="tag">{t}</span>' for t in tags)

            with cols[i % 3]:
                st.markdown(
                    f'<div class="note-card">'
                    f'<div class="note-title">{title}</div>'
                    f'<div class="note-preview">{preview}</div>'
                    f'<div class="note-tags">{tag_html}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                bc1, bc2 = st.columns(2)
                if bc1.button("👁 View", key=f"view_{nid}", use_container_width=True):
                    full = api_get(f"/notes/{nid}")
                    if full and full.get("data"):
                        st.session_state.view_note = full["data"]
                        st.rerun()
                if bc2.button("🗑 Del", key=f"ndel_{nid}", use_container_width=True):
                    api_delete(f"/notes/{nid}")
                    st.rerun()
