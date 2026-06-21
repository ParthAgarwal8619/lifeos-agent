"""
LifeOS Tests
Tests for database, tools, and agent behavior.
Run: python tests/test_lifeos.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Use a test database
os.environ["DB_PATH"] = "./test_lifeos.db"

import database as db
from tools.lifeos_tools import (
    add_task, get_tasks, complete_task, update_task_details, remove_task,
    add_note, get_notes, update_note_content,
    add_reminder, get_reminders,
    add_goal, get_goals, update_goal_progress_tool,
    get_daily_briefing, get_current_datetime,
)


def test_separator(name: str):
    print(f"\n{'─'*50}")
    print(f"  TEST: {name}")
    print(f"{'─'*50}")


def assert_true(condition, message):
    if condition:
        print(f"  ✅ PASS: {message}")
    else:
        print(f"  ❌ FAIL: {message}")
        raise AssertionError(message)


def run_all_tests():
    print("\n🧪 LifeOS Test Suite")
    print("=" * 50)

    # Initialize fresh test DB
    db.init_db()

    # ── DATETIME TOOL ──────────────────────────────
    test_separator("get_current_datetime")
    dt = get_current_datetime()
    assert_true(dt["success"], "get_current_datetime succeeds")
    assert_true("date" in dt, "Response has date field")
    assert_true("day_of_week" in dt, "Response has day_of_week")
    print(f"  ℹ️  Current time: {dt['readable']}")

    # ── TASKS ──────────────────────────────────────
    test_separator("Task CRUD")

    # Create
    result = add_task("Write project report", "Detailed report for Q3", "high", "2026-07-05", "work,report")
    assert_true(result["success"], "Task created successfully")
    task_id = result["task"]["id"]
    assert_true(result["task"]["title"] == "Write project report", "Task title correct")
    assert_true(result["task"]["priority"] == "high", "Task priority correct")
    assert_true(result["task"]["tags"] == ["work", "report"], "Task tags parsed correctly")
    print(f"  ℹ️  Created task ID: {task_id}")

    # List
    result = get_tasks()
    assert_true(result["success"], "get_tasks succeeds")
    assert_true(result["count"] >= 1, "At least 1 task returned")

    # Update
    result = update_task_details(task_id, status="in_progress")
    assert_true(result["success"], "Task status updated")
    assert_true(result["task"]["status"] == "in_progress", "Status is in_progress")

    # Complete
    result = complete_task(task_id)
    assert_true(result["success"], "Task completed")
    assert_true(result["task"]["status"] == "done", "Task status is done")

    # Filter
    result = get_tasks(status="done")
    assert_true(result["count"] >= 1, "Filter by done returns results")

    # Delete
    result = remove_task(task_id)
    assert_true(result["success"], "Task deleted")

    # ── NOTES ──────────────────────────────────────
    test_separator("Notes CRUD")

    result = add_note("Meeting Notes", "Q3 targets: increase revenue by 20%", "meeting,q3", True)
    assert_true(result["success"], "Note created")
    note_id = result["note"]["id"]
    assert_true(result["note"]["pinned"] == 1, "Note is pinned")

    result = get_notes(pinned_only=True)
    assert_true(result["count"] >= 1, "Pinned notes returned")

    result = get_notes(search="revenue")
    assert_true(result["count"] >= 1, "Search finds note by content")

    result = update_note_content(note_id, title="Updated Meeting Notes")
    assert_true(result["success"], "Note updated")
    assert_true(result["note"]["title"] == "Updated Meeting Notes", "Title updated")

    # ── REMINDERS ─────────────────────────────────
    test_separator("Reminders")

    result = add_reminder("Team standup", "2026-07-01 09:00", "Daily team sync", "daily")
    assert_true(result["success"], "Reminder created")
    assert_true(result["reminder"]["recurring"] == "daily", "Recurring set correctly")

    result = get_reminders("active")
    assert_true(result["success"], "Reminders listed")
    assert_true(result["count"] >= 1, "At least 1 active reminder")

    # ── GOALS ─────────────────────────────────────
    test_separator("Goals")

    result = add_goal("Learn Spanish", "Reach B2 level", "2026-12-31")
    assert_true(result["success"], "Goal created")
    goal_id = result["goal"]["id"]

    result = update_goal_progress_tool(goal_id, 25)
    assert_true(result["success"], "Goal progress updated")
    assert_true(result["goal"]["progress"] == 25, "Progress is 25%")

    result = update_goal_progress_tool(goal_id, 100)
    assert_true(result["goal"]["status"] == "completed", "Goal auto-completed at 100%")

    result = get_goals(status="completed")
    assert_true(result["count"] >= 1, "Completed goals returned")

    # ── DAILY BRIEFING ────────────────────────────
    test_separator("Daily Briefing")

    # Add some data first
    add_task("Prepare slides", priority="urgent", due_date="2026-06-21")
    add_task("Review PR", priority="medium")

    result = get_daily_briefing()
    assert_true(result["success"], "Daily briefing succeeds")
    assert_true("summary" in result, "Briefing has summary")
    assert_true("date" in result, "Briefing has date")
    print(f"  ℹ️  Summary: {result['summary']}")

    # ── CLEANUP ───────────────────────────────────
    print("\n🧹 Cleaning up test database...")
    import os
    if os.path.exists("./test_lifeos.db"):
        os.remove("./test_lifeos.db")
        print("  ✅ Test DB removed")

    print("\n" + "=" * 50)
    print("🎉 ALL TESTS PASSED!")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    run_all_tests()
