"""
LifeOS Database Layer
Handles all persistence using SQLite - no external DB needed.
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional
import os

DB_PATH = os.getenv("DB_PATH", "./lifeos.db")


def get_connection() -> sqlite3.Connection:
    """Get a database connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")  # Better concurrent access
    return conn


def init_db():
    """Initialize all database tables."""
    conn = get_connection()
    cursor = conn.cursor()

    # Tasks table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'pending',  -- pending, in_progress, done, cancelled
            priority TEXT DEFAULT 'medium', -- low, medium, high, urgent
            due_date TEXT,
            tags TEXT DEFAULT '[]',         -- JSON array
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        )
    """)

    # Notes table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            tags TEXT DEFAULT '[]',
            pinned INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        )
    """)

    # Reminders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            message TEXT,
            remind_at TEXT NOT NULL,
            recurring TEXT,  -- null, daily, weekly, monthly
            status TEXT DEFAULT 'active',  -- active, triggered, dismissed
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)

    # Goals table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            target_date TEXT,
            progress INTEGER DEFAULT 0,  -- 0-100
            status TEXT DEFAULT 'active', -- active, completed, paused
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        )
    """)

    # Activity log for smart suggestions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            entity_type TEXT,
            entity_id INTEGER,
            details TEXT,
            logged_at TEXT DEFAULT (datetime('now'))
        )
    """)

    conn.commit()
    conn.close()
    print("✅ Database initialized successfully")


# ─── TASK OPERATIONS ────────────────────────────────────────────────────────

def create_task(title: str, description: str = "", priority: str = "medium",
                due_date: str = None, tags: list = None) -> dict:
    conn = get_connection()
    tags_json = json.dumps(tags or [])
    cursor = conn.execute(
        """INSERT INTO tasks (title, description, priority, due_date, tags)
           VALUES (?, ?, ?, ?, ?)""",
        (title, description, priority, due_date, tags_json)
    )
    task_id = cursor.lastrowid
    conn.commit()
    log_activity(conn, "create_task", "task", task_id, f"Created task: {title}")
    conn.close()
    return get_task(task_id)


def get_task(task_id: int) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    return _row_to_dict(row) if row else None


def list_tasks(status: str = None, priority: str = None) -> list:
    conn = get_connection()
    query = "SELECT * FROM tasks WHERE 1=1"
    params = []
    if status:
        query += " AND status = ?"
        params.append(status)
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    query += " ORDER BY CASE priority WHEN 'urgent' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END, created_at DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [_row_to_dict(r) for r in rows]


def update_task(task_id: int, **kwargs) -> Optional[dict]:
    conn = get_connection()
    allowed = {"title", "description", "status", "priority", "due_date", "tags"}
    updates = {k: v for k, v in kwargs.items() if k in allowed}
    if "tags" in updates:
        updates["tags"] = json.dumps(updates["tags"])
    updates["updated_at"] = datetime.now().isoformat()
    if not updates:
        return get_task(task_id)
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    conn.execute(f"UPDATE tasks SET {set_clause} WHERE id = ?",
                 list(updates.values()) + [task_id])
    conn.commit()
    log_activity(conn, "update_task", "task", task_id, str(kwargs))
    conn.close()
    return get_task(task_id)


def delete_task(task_id: int) -> bool:
    conn = get_connection()
    result = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    return result.rowcount > 0


# ─── NOTE OPERATIONS ─────────────────────────────────────────────────────────

def create_note(title: str, content: str, tags: list = None, pinned: bool = False) -> dict:
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO notes (title, content, tags, pinned) VALUES (?, ?, ?, ?)",
        (title, content, json.dumps(tags or []), int(pinned))
    )
    note_id = cursor.lastrowid
    conn.commit()
    log_activity(conn, "create_note", "note", note_id, f"Created note: {title}")
    conn.close()
    return get_note(note_id)


def get_note(note_id: int) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    conn.close()
    return _row_to_dict(row) if row else None


def list_notes(pinned_only: bool = False, search: str = None) -> list:
    conn = get_connection()
    query = "SELECT * FROM notes WHERE 1=1"
    params = []
    if pinned_only:
        query += " AND pinned = 1"
    if search:
        query += " AND (title LIKE ? OR content LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])
    query += " ORDER BY pinned DESC, updated_at DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [_row_to_dict(r) for r in rows]


def update_note(note_id: int, **kwargs) -> Optional[dict]:
    conn = get_connection()
    allowed = {"title", "content", "tags", "pinned"}
    updates = {k: v for k, v in kwargs.items() if k in allowed}
    if "tags" in updates:
        updates["tags"] = json.dumps(updates["tags"])
    if "pinned" in updates:
        updates["pinned"] = int(updates["pinned"])
    updates["updated_at"] = datetime.now().isoformat()
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    conn.execute(f"UPDATE notes SET {set_clause} WHERE id = ?",
                 list(updates.values()) + [note_id])
    conn.commit()
    conn.close()
    return get_note(note_id)


def delete_note(note_id: int) -> bool:
    conn = get_connection()
    result = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.commit()
    conn.close()
    return result.rowcount > 0


# ─── REMINDER OPERATIONS ─────────────────────────────────────────────────────

def create_reminder(title: str, remind_at: str, message: str = "",
                    recurring: str = None) -> dict:
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO reminders (title, message, remind_at, recurring) VALUES (?, ?, ?, ?)",
        (title, message, remind_at, recurring)
    )
    rem_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return get_reminder(rem_id)


def get_reminder(reminder_id: int) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM reminders WHERE id = ?", (reminder_id,)).fetchone()
    conn.close()
    return _row_to_dict(row) if row else None


def list_reminders(status: str = "active") -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM reminders WHERE status = ? ORDER BY remind_at ASC",
        (status,)
    ).fetchall()
    conn.close()
    return [_row_to_dict(r) for r in rows]


def get_due_reminders() -> list:
    """Get reminders that are due now or overdue."""
    conn = get_connection()
    now = datetime.now().isoformat()
    rows = conn.execute(
        "SELECT * FROM reminders WHERE status = 'active' AND remind_at <= ?",
        (now,)
    ).fetchall()
    conn.close()
    return [_row_to_dict(r) for r in rows]


# ─── GOAL OPERATIONS ─────────────────────────────────────────────────────────

def create_goal(title: str, description: str = "", target_date: str = None) -> dict:
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO goals (title, description, target_date) VALUES (?, ?, ?)",
        (title, description, target_date)
    )
    goal_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return get_goal(goal_id)


def get_goal(goal_id: int) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM goals WHERE id = ?", (goal_id,)).fetchone()
    conn.close()
    return _row_to_dict(row) if row else None


def list_goals(status: str = "active") -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM goals WHERE status = ? ORDER BY target_date ASC",
        (status,)
    ).fetchall()
    conn.close()
    return [_row_to_dict(r) for r in rows]


def update_goal_progress(goal_id: int, progress: int) -> Optional[dict]:
    conn = get_connection()
    status = "completed" if progress >= 100 else "active"
    conn.execute(
        "UPDATE goals SET progress = ?, status = ?, updated_at = ? WHERE id = ?",
        (min(100, max(0, progress)), status, datetime.now().isoformat(), goal_id)
    )
    conn.commit()
    conn.close()
    return get_goal(goal_id)


# ─── ANALYTICS ───────────────────────────────────────────────────────────────

def get_productivity_summary() -> dict:
    """Return a summary of productivity stats."""
    conn = get_connection()

    tasks = conn.execute("SELECT status, COUNT(*) as count FROM tasks GROUP BY status").fetchall()
    task_stats = {row["status"]: row["count"] for row in tasks}

    overdue = conn.execute(
        "SELECT COUNT(*) as c FROM tasks WHERE status != 'done' AND due_date < date('now')"
    ).fetchone()["c"]

    notes_count = conn.execute("SELECT COUNT(*) as c FROM notes").fetchone()["c"]
    active_goals = conn.execute(
        "SELECT COUNT(*) as c FROM goals WHERE status = 'active'"
    ).fetchone()["c"]
    avg_progress = conn.execute(
        "SELECT AVG(progress) as a FROM goals WHERE status = 'active'"
    ).fetchone()["a"] or 0

    conn.close()
    return {
        "tasks": task_stats,
        "overdue_tasks": overdue,
        "total_notes": notes_count,
        "active_goals": active_goals,
        "avg_goal_progress": round(avg_progress, 1),
        "generated_at": datetime.now().isoformat()
    }


# ─── HELPERS ─────────────────────────────────────────────────────────────────

def log_activity(conn, action: str, entity_type: str = None,
                 entity_id: int = None, details: str = None):
    conn.execute(
        "INSERT INTO activity_log (action, entity_type, entity_id, details) VALUES (?, ?, ?, ?)",
        (action, entity_type, entity_id, details)
    )
    conn.commit()


def _row_to_dict(row) -> dict:
    if row is None:
        return None
    d = dict(row)
    # Parse JSON fields
    for field in ("tags",):
        if field in d and isinstance(d[field], str):
            try:
                d[field] = json.loads(d[field])
            except (json.JSONDecodeError, TypeError):
                d[field] = []
    return d


if __name__ == "__main__":
    init_db()
