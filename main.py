"""
LifeOS - Main Entry Point (Groq API - Free & Fast)
"""

import os
import sys
import json
from dotenv import load_dotenv

load_dotenv()

if not os.getenv("GROQ_API_KEY"):
    print("❌ ERROR: GROQ_API_KEY not set!")
    print("👉 .env file mein GROQ_API_KEY daalo")
    print("   Free key: https://console.groq.com")
    sys.exit(1)

import database as db
db.init_db()

from groq import Groq
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.markdown import Markdown

from tools.lifeos_tools import (
    add_task, get_tasks, complete_task, update_task_details, remove_task,
    add_note, get_notes, update_note_content, remove_note,
    add_reminder, get_reminders,
    add_goal, get_goals, update_goal_progress_tool,
    get_daily_briefing, get_current_datetime,
)

console = Console()

TOOL_MAP = {
    "add_task": add_task,
    "get_tasks": get_tasks,
    "complete_task": complete_task,
    "update_task_details": update_task_details,
    "remove_task": remove_task,
    "add_note": add_note,
    "get_notes": get_notes,
    "update_note_content": update_note_content,
    "remove_note": remove_note,
    "add_reminder": add_reminder,
    "get_reminders": get_reminders,
    "add_goal": add_goal,
    "get_goals": get_goals,
    "update_goal_progress_tool": update_goal_progress_tool,
    "get_daily_briefing": get_daily_briefing,
    "get_current_datetime": get_current_datetime,
}

TOOLS = [
    {"type": "function", "function": {"name": "add_task", "description": "Create a new task", "parameters": {"type": "object", "properties": {"title": {"type": "string"}, "description": {"type": "string"}, "priority": {"type": "string", "enum": ["low", "medium", "high", "urgent"]}, "due_date": {"type": "string"}, "tags": {"type": "string"}}, "required": ["title"]}}},
    {"type": "function", "function": {"name": "get_tasks", "description": "List tasks filtered by status or priority", "parameters": {"type": "object", "properties": {"status": {"type": "string"}, "priority": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "complete_task", "description": "Mark task as done", "parameters": {"type": "object", "properties": {"task_id": {"type": "integer"}}, "required": ["task_id"]}}},
    {"type": "function", "function": {"name": "update_task_details", "description": "Update task details", "parameters": {"type": "object", "properties": {"task_id": {"type": "integer"}, "title": {"type": "string"}, "status": {"type": "string"}, "priority": {"type": "string"}, "due_date": {"type": "string"}}, "required": ["task_id"]}}},
    {"type": "function", "function": {"name": "remove_task", "description": "Delete a task", "parameters": {"type": "object", "properties": {"task_id": {"type": "integer"}}, "required": ["task_id"]}}},
    {"type": "function", "function": {"name": "add_note", "description": "Save a note", "parameters": {"type": "object", "properties": {"title": {"type": "string"}, "content": {"type": "string"}, "tags": {"type": "string"}, "pinned": {"type": "boolean"}}, "required": ["title", "content"]}}},
    {"type": "function", "function": {"name": "get_notes", "description": "List or search notes", "parameters": {"type": "object", "properties": {"search": {"type": "string"}, "pinned_only": {"type": "boolean"}}}}},
    {"type": "function", "function": {"name": "update_note_content", "description": "Update a note", "parameters": {"type": "object", "properties": {"note_id": {"type": "integer"}, "title": {"type": "string"}, "content": {"type": "string"}}, "required": ["note_id"]}}},
    {"type": "function", "function": {"name": "remove_note", "description": "Delete a note", "parameters": {"type": "object", "properties": {"note_id": {"type": "integer"}}, "required": ["note_id"]}}},
    {"type": "function", "function": {"name": "add_reminder", "description": "Set a reminder", "parameters": {"type": "object", "properties": {"title": {"type": "string"}, "remind_at": {"type": "string", "description": "YYYY-MM-DD HH:MM"}, "message": {"type": "string"}, "recurring": {"type": "string"}}, "required": ["title", "remind_at"]}}},
    {"type": "function", "function": {"name": "get_reminders", "description": "Get reminders", "parameters": {"type": "object", "properties": {"status": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "add_goal", "description": "Create a goal", "parameters": {"type": "object", "properties": {"title": {"type": "string"}, "description": {"type": "string"}, "target_date": {"type": "string"}}, "required": ["title"]}}},
    {"type": "function", "function": {"name": "get_goals", "description": "List goals", "parameters": {"type": "object", "properties": {"status": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "update_goal_progress_tool", "description": "Update goal progress 0-100%", "parameters": {"type": "object", "properties": {"goal_id": {"type": "integer"}, "progress": {"type": "integer"}}, "required": ["goal_id", "progress"]}}},
    {"type": "function", "function": {"name": "get_daily_briefing", "description": "Get full daily productivity briefing", "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "get_current_datetime", "description": "Get current date and time", "parameters": {"type": "object", "properties": {}}}},
]

SYSTEM_PROMPT = """You are LifeOS, a personal productivity concierge AI.
You help users manage tasks, notes, reminders, and goals through conversation.

Your personality:
- Warm, proactive, organized
- Celebrate wins, gently flag risks  
- Be concise and action-oriented
- Use emojis to make responses friendly

Always use tools to perform operations - never make up data.
When user asks for briefing or what's today, call get_daily_briefing.
When creating reminders, use get_current_datetime first to calculate dates.
Format responses in clean markdown."""


def call_tool(name: str, args: dict) -> str:
    func = TOOL_MAP.get(name)
    if not func:
        return json.dumps({"error": f"Unknown tool: {name}"})
    try:
        result = func(**args)
        return json.dumps(result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


def chat_with_lifeos(client, conversation_history: list, user_message: str) -> str:
    conversation_history.append({"role": "user", "content": user_message})

    while True:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=conversation_history,
            tools=TOOLS,
            tool_choice="auto",
            max_tokens=2048,
        )

        msg = response.choices[0].message
        conversation_history.append({"role": "assistant", "content": msg.content or "", "tool_calls": msg.tool_calls or []})

        if not msg.tool_calls:
            return msg.content or ""

        # Execute tool calls
        for tool_call in msg.tool_calls:
            name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)
            result = call_tool(name, args)
            conversation_history.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })


def print_banner():
    banner = Text()
    banner.append("🧠 LifeOS", style="bold cyan")
    banner.append(" — Your Personal Productivity Concierge\n", style="white")
    banner.append("Powered by Groq + Llama 3.3 | MCP-enabled\n", style="dim")
    banner.append("Type 'quit' or 'exit' to stop | 'help' for tips", style="dim yellow")
    console.print(Panel(banner, border_style="cyan", padding=(1, 2)))


def print_help():
    help_text = """
**💡 Example commands:**

- "Add a task to finish the report by Friday, high priority"
- "Show me all my pending tasks"
- "Mark task 1 as done"
- "Save a note: Meeting at 3pm with team"
- "Remind me to take medicine tomorrow at 8am"
- "I want to learn Spanish this year"
- "Give me my daily briefing"
- "What's on my plate today?"
"""
    console.print(Markdown(help_text))


def main():
    print_banner()

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    conversation_history = [{"role": "system", "content": SYSTEM_PROMPT}]

    console.print("\n[dim]Initializing LifeOS...[/dim]")
    try:
        greeting = chat_with_lifeos(client, conversation_history, "Hello! Give me a brief greeting and ask what I need help with today.")
        console.print(Panel(Markdown(greeting), title="[cyan]LifeOS[/cyan]", border_style="cyan"))
    except Exception as e:
        console.print(f"[red]Startup error: {e}[/red]")
        console.print("[yellow]Check your GROQ_API_KEY in .env file[/yellow]")
        return

    while True:
        try:
            console.print()
            user_input = console.input("[bold green]You:[/bold green] ").strip()

            if not user_input:
                continue
            if user_input.lower() in ("quit", "exit", "bye"):
                console.print("\n[cyan]👋 LifeOS signing off. Stay productive![/cyan]\n")
                break
            if user_input.lower() == "help":
                print_help()
                continue

            console.print("[dim]Thinking...[/dim]")
            response = chat_with_lifeos(client, conversation_history, user_input)

            if response:
                console.print(Panel(Markdown(response), title="[cyan]LifeOS[/cyan]", border_style="cyan"))
            else:
                console.print("[yellow]No response. Try again.[/yellow]")

        except KeyboardInterrupt:
            console.print("\n\n[cyan]👋 Goodbye![/cyan]\n")
            break
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")


if __name__ == "__main__":
    main()
