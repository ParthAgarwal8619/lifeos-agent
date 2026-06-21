"""
LifeOS MCP Server
Exposes all LifeOS tools via the Model Context Protocol (MCP).
This allows any MCP-compatible client (Claude Desktop, etc.) to use LifeOS.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
import database as db
from tools.lifeos_tools import (
    add_task, get_tasks, complete_task, update_task_details, remove_task,
    add_note, get_notes, update_note_content, remove_note,
    add_reminder, get_reminders,
    add_goal, get_goals, update_goal_progress_tool,
    get_daily_briefing, get_current_datetime,
)

# Initialize database on startup
db.init_db()

server = Server("lifeos-mcp")


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    """List all available LifeOS tools."""
    return [
        types.Tool(
            name="lifeos_add_task",
            description="Create a new task in LifeOS",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Task title"},
                    "description": {"type": "string", "description": "Detailed description"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high", "urgent"]},
                    "due_date": {"type": "string", "description": "YYYY-MM-DD format"},
                    "tags": {"type": "string", "description": "Comma-separated tags"},
                },
                "required": ["title"],
            },
        ),
        types.Tool(
            name="lifeos_get_tasks",
            description="List tasks with optional status/priority filter",
            inputSchema={
                "type": "object",
                "properties": {
                    "status": {"type": "string", "enum": ["pending", "in_progress", "done", "cancelled", ""]},
                    "priority": {"type": "string", "enum": ["low", "medium", "high", "urgent", ""]},
                },
            },
        ),
        types.Tool(
            name="lifeos_complete_task",
            description="Mark a task as completed",
            inputSchema={
                "type": "object",
                "properties": {
                    "task_id": {"type": "integer", "description": "Task ID"},
                },
                "required": ["task_id"],
            },
        ),
        types.Tool(
            name="lifeos_add_note",
            description="Save a note",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "content": {"type": "string"},
                    "tags": {"type": "string"},
                    "pinned": {"type": "boolean"},
                },
                "required": ["title", "content"],
            },
        ),
        types.Tool(
            name="lifeos_get_notes",
            description="Search or list notes",
            inputSchema={
                "type": "object",
                "properties": {
                    "search": {"type": "string"},
                    "pinned_only": {"type": "boolean"},
                },
            },
        ),
        types.Tool(
            name="lifeos_add_reminder",
            description="Set a reminder",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "remind_at": {"type": "string", "description": "YYYY-MM-DD HH:MM"},
                    "message": {"type": "string"},
                    "recurring": {"type": "string", "enum": ["daily", "weekly", "monthly", ""]},
                },
                "required": ["title", "remind_at"],
            },
        ),
        types.Tool(
            name="lifeos_get_reminders",
            description="Get all reminders",
            inputSchema={
                "type": "object",
                "properties": {
                    "status": {"type": "string", "enum": ["active", "triggered", "dismissed"]},
                },
            },
        ),
        types.Tool(
            name="lifeos_add_goal",
            description="Create a goal to track",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "target_date": {"type": "string"},
                },
                "required": ["title"],
            },
        ),
        types.Tool(
            name="lifeos_update_goal_progress",
            description="Update goal progress (0-100%)",
            inputSchema={
                "type": "object",
                "properties": {
                    "goal_id": {"type": "integer"},
                    "progress": {"type": "integer", "minimum": 0, "maximum": 100},
                },
                "required": ["goal_id", "progress"],
            },
        ),
        types.Tool(
            name="lifeos_daily_briefing",
            description="Get a full daily productivity briefing",
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="lifeos_get_datetime",
            description="Get current date and time",
            inputSchema={"type": "object", "properties": {}},
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """Route tool calls to the appropriate handler."""
    try:
        if name == "lifeos_add_task":
            result = add_task(**arguments)
        elif name == "lifeos_get_tasks":
            result = get_tasks(**arguments)
        elif name == "lifeos_complete_task":
            result = complete_task(**arguments)
        elif name == "lifeos_add_note":
            result = add_note(**arguments)
        elif name == "lifeos_get_notes":
            result = get_notes(**arguments)
        elif name == "lifeos_add_reminder":
            result = add_reminder(**arguments)
        elif name == "lifeos_get_reminders":
            result = get_reminders(**arguments)
        elif name == "lifeos_add_goal":
            result = add_goal(**arguments)
        elif name == "lifeos_update_goal_progress":
            result = update_goal_progress_tool(**arguments)
        elif name == "lifeos_daily_briefing":
            result = get_daily_briefing()
        elif name == "lifeos_get_datetime":
            result = get_current_datetime()
        else:
            result = {"success": False, "error": f"Unknown tool: {name}"}

        return [types.TextContent(type="text", text=json.dumps(result, indent=2))]

    except Exception as e:
        return [types.TextContent(
            type="text",
            text=json.dumps({"success": False, "error": str(e)})
        )]


async def main():
    """Run the MCP server over stdio."""
    print("🚀 LifeOS MCP Server starting...", file=sys.stderr)
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
