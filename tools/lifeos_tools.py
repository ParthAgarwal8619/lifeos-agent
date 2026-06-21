"""
LifeOS Agent Tools
All tools used by the ADK agents - task, note, reminder, goal, and analytics tools.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import database as db
from datetime import datetime
from typing import Optional


# ══════════════════════════════════════════════════════════════════
# TASK TOOLS
# ══════════════════════════════════════════════════════════════════

def add_task(
    title: str,
    description: str = "",
    priority: str = "medium",
    due_date: str = "",
    tags: str = ""
) -> dict:
    """
    Create a new task in LifeOS.

    Args:
        title: The task title (required).
        description: Optional longer description of the task.
        priority: One of 'low', 'medium', 'high', 'urgent'. Default: 'medium'.
        due_date: Due date in YYYY-MM-DD format. Leave empty if no deadline.
        tags: Comma-separated tags e.g. 'work,urgent,project-x'.

    Returns:
        The created task as a dict with id, title, status, priority, etc.
    """
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    task = db.create_task(
        title=title,
        description=description,
        priority=priority,
        due_date=due_date if due_date else None,
        tags=tag_list
    )
    return {"success": True, "task": task, "message": f"✅ Task '{title}' created with ID {task['id']}"}


def get_tasks(status: str = "", priority: str = "") -> dict:
    """
    List all tasks, optionally filtered by status or priority.

    Args:
        status: Filter by status: 'pending', 'in_progress', 'done', 'cancelled'. Leave empty for all.
        priority: Filter by priority: 'low', 'medium', 'high', 'urgent'. Leave empty for all.

    Returns:
        List of tasks matching the filters.
    """
    tasks = db.list_tasks(
        status=status if status else None,
        priority=priority if priority else None
    )
    return {"success": True, "tasks": tasks, "count": len(tasks)}


def complete_task(task_id: int) -> dict:
    """
    Mark a task as done/completed.

    Args:
        task_id: The ID of the task to mark as complete.

    Returns:
        The updated task.
    """
    task = db.update_task(task_id, status="done")
    if not task:
        return {"success": False, "message": f"Task {task_id} not found"}
    return {"success": True, "task": task, "message": f"✅ Task '{task['title']}' marked as complete!"}


def update_task_details(task_id: int, title: str = "", status: str = "",
                        priority: str = "", due_date: str = "") -> dict:
    """
    Update a task's details.

    Args:
        task_id: The ID of the task to update.
        title: New title (optional).
        status: New status: 'pending', 'in_progress', 'done', 'cancelled' (optional).
        priority: New priority: 'low', 'medium', 'high', 'urgent' (optional).
        due_date: New due date in YYYY-MM-DD format (optional).

    Returns:
        The updated task.
    """
    kwargs = {}
    if title:
        kwargs["title"] = title
    if status:
        kwargs["status"] = status
    if priority:
        kwargs["priority"] = priority
    if due_date:
        kwargs["due_date"] = due_date
    task = db.update_task(task_id, **kwargs)
    if not task:
        return {"success": False, "message": f"Task {task_id} not found"}
    return {"success": True, "task": task, "message": f"✅ Task updated"}


def remove_task(task_id: int) -> dict:
    """
    Delete a task permanently.

    Args:
        task_id: The ID of the task to delete.

    Returns:
        Confirmation of deletion.
    """
    success = db.delete_task(task_id)
    if not success:
        return {"success": False, "message": f"Task {task_id} not found"}
    return {"success": True, "message": f"🗑️ Task {task_id} deleted"}


# ══════════════════════════════════════════════════════════════════
# NOTE TOOLS
# ══════════════════════════════════════════════════════════════════

def add_note(title: str, content: str, tags: str = "", pinned: bool = False) -> dict:
    """
    Create a new note in LifeOS.

    Args:
        title: The note title.
        content: The full note content/body.
        tags: Comma-separated tags e.g. 'ideas,meeting,personal'.
        pinned: Whether to pin this note to the top. Default: False.

    Returns:
        The created note.
    """
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    note = db.create_note(title=title, content=content, tags=tag_list, pinned=pinned)
    return {"success": True, "note": note, "message": f"📝 Note '{title}' saved with ID {note['id']}"}


def get_notes(search: str = "", pinned_only: bool = False) -> dict:
    """
    List notes, optionally searching by keyword or showing only pinned ones.

    Args:
        search: Search term to filter notes by title or content.
        pinned_only: If True, return only pinned notes.

    Returns:
        List of matching notes.
    """
    notes = db.list_notes(pinned_only=pinned_only, search=search if search else None)
    return {"success": True, "notes": notes, "count": len(notes)}


def update_note_content(note_id: int, title: str = "", content: str = "",
                        pinned: bool = None) -> dict:
    """
    Update a note's title or content.

    Args:
        note_id: The ID of the note to update.
        title: New title (optional).
        content: New content (optional).
        pinned: Pin or unpin the note (optional).

    Returns:
        The updated note.
    """
    kwargs = {}
    if title:
        kwargs["title"] = title
    if content:
        kwargs["content"] = content
    if pinned is not None:
        kwargs["pinned"] = pinned
    note = db.update_note(note_id, **kwargs)
    if not note:
        return {"success": False, "message": f"Note {note_id} not found"}
    return {"success": True, "note": note, "message": "📝 Note updated"}


def remove_note(note_id: int) -> dict:
    """
    Delete a note permanently.

    Args:
        note_id: The ID of the note to delete.

    Returns:
        Confirmation of deletion.
    """
    success = db.delete_note(note_id)
    if not success:
        return {"success": False, "message": f"Note {note_id} not found"}
    return {"success": True, "message": f"🗑️ Note {note_id} deleted"}


# ══════════════════════════════════════════════════════════════════
# REMINDER TOOLS
# ══════════════════════════════════════════════════════════════════

def add_reminder(title: str, remind_at: str, message: str = "",
                 recurring: str = "") -> dict:
    """
    Set a reminder in LifeOS.

    Args:
        title: Short title for the reminder.
        remind_at: Date and time in 'YYYY-MM-DD HH:MM' format e.g. '2026-07-01 09:00'.
        message: Optional longer message to show when reminder triggers.
        recurring: Recurrence pattern: 'daily', 'weekly', 'monthly', or leave empty for one-time.

    Returns:
        The created reminder.
    """
    reminder = db.create_reminder(
        title=title,
        remind_at=remind_at,
        message=message,
        recurring=recurring if recurring else None
    )
    return {"success": True, "reminder": reminder, "message": f"⏰ Reminder '{title}' set for {remind_at}"}


def get_reminders(status: str = "active") -> dict:
    """
    List all reminders.

    Args:
        status: Filter by status: 'active', 'triggered', 'dismissed'. Default: 'active'.

    Returns:
        List of reminders.
    """
    reminders = db.list_reminders(status=status)
    due = db.get_due_reminders()
    return {
        "success": True,
        "reminders": reminders,
        "due_now": due,
        "count": len(reminders)
    }


# ══════════════════════════════════════════════════════════════════
# GOAL TOOLS
# ══════════════════════════════════════════════════════════════════

def add_goal(title: str, description: str = "", target_date: str = "") -> dict:
    """
    Create a new goal to track in LifeOS.

    Args:
        title: The goal title e.g. 'Learn Python', 'Run 5km'.
        description: Detailed description of the goal.
        target_date: Target completion date in YYYY-MM-DD format.

    Returns:
        The created goal.
    """
    goal = db.create_goal(
        title=title,
        description=description,
        target_date=target_date if target_date else None
    )
    return {"success": True, "goal": goal, "message": f"🎯 Goal '{title}' created with ID {goal['id']}"}


def get_goals(status: str = "active") -> dict:
    """
    List all goals.

    Args:
        status: Filter by status: 'active', 'completed', 'paused'. Default: 'active'.

    Returns:
        List of goals.
    """
    goals = db.list_goals(status=status)
    return {"success": True, "goals": goals, "count": len(goals)}


def update_goal_progress_tool(goal_id: int, progress: int) -> dict:
    """
    Update the progress of a goal (0-100%).

    Args:
        goal_id: The ID of the goal to update.
        progress: Progress percentage from 0 to 100.

    Returns:
        The updated goal.
    """
    goal = db.update_goal_progress(goal_id, progress)
    if not goal:
        return {"success": False, "message": f"Goal {goal_id} not found"}
    msg = "🎉 Goal completed!" if progress >= 100 else f"📊 Progress updated to {progress}%"
    return {"success": True, "goal": goal, "message": msg}


# ══════════════════════════════════════════════════════════════════
# ANALYTICS & SMART TOOLS
# ══════════════════════════════════════════════════════════════════

def get_daily_briefing() -> dict:
    """
    Get a full productivity summary - your daily briefing.
    Shows tasks due today, active reminders, goal progress, and quick stats.

    Returns:
        A comprehensive daily briefing dict.
    """
    summary = db.get_productivity_summary()
    today = datetime.now().strftime("%Y-%m-%d")

    # Tasks due today
    conn = db.get_connection()
    due_today = conn.execute(
        "SELECT * FROM tasks WHERE due_date = ? AND status != 'done'",
        (today,)
    ).fetchall()
    overdue = conn.execute(
        "SELECT * FROM tasks WHERE due_date < ? AND status != 'done'",
        (today,)
    ).fetchall()
    conn.close()

    due_reminders = db.get_due_reminders()
    active_goals = db.list_goals(status="active")

    return {
        "success": True,
        "date": today,
        "summary": summary,
        "due_today": [db._row_to_dict(r) for r in due_today],
        "overdue_tasks": [db._row_to_dict(r) for r in overdue],
        "active_reminders_due": due_reminders,
        "goals": active_goals,
        "message": f"📅 Daily briefing for {today}"
    }


def get_current_datetime() -> dict:
    """
    Get the current date and time. Useful for scheduling and reminders.

    Returns:
        Current date, time, and day of week.
    """
    now = datetime.now()
    return {
        "success": True,
        "datetime": now.isoformat(),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M"),
        "day_of_week": now.strftime("%A"),
        "readable": now.strftime("%A, %B %d %Y at %I:%M %p")
    }


# Tool registry for ADK agents
ALL_TOOLS = [
    add_task, get_tasks, complete_task, update_task_details, remove_task,
    add_note, get_notes, update_note_content, remove_note,
    add_reminder, get_reminders,
    add_goal, get_goals, update_goal_progress_tool,
    get_daily_briefing, get_current_datetime,
]
