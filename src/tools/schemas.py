"""Tool schemas for Claude Agent SDK."""

from typing import Dict, Any, List, Callable

# Tool schemas following Claude API format
TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "name": "get_transcript",
        "description": "Retrieve the full transcript content for a Teams meeting. Returns the transcript text with speaker names and timestamps.",
        "input_schema": {
            "type": "object",
            "properties": {
                "meeting_id": {
                    "type": "string",
                    "description": "The online meeting ID (format: MSo1N2Y5... or thread ID format 19:meeting_...@thread.v2)"
                },
                "transcript_id": {
                    "type": "string",
                    "description": "The transcript ID to retrieve"
                }
            },
            "required": ["meeting_id", "transcript_id"]
        }
    },
    {
        "name": "list_transcripts",
        "description": "List available transcripts for a Teams meeting",
        "input_schema": {
            "type": "object",
            "properties": {
                "meeting_id": {
                    "type": "string",
                    "description": "The online meeting ID"
                }
            },
            "required": ["meeting_id"]
        }
    },
    {
        "name": "get_meeting_participants",
        "description": "Get the list of participants/attendees from a Teams meeting attendance report",
        "input_schema": {
            "type": "object",
            "properties": {
                "meeting_id": {
                    "type": "string",
                    "description": "The online meeting ID"
                }
            },
            "required": ["meeting_id"]
        }
    },
    {
        "name": "get_calendar_event",
        "description": "Get calendar event details including attendees. Use this as a fallback to get attendee information when get_meeting_participants fails.",
        "input_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    "type": "string",
                    "description": "Calendar event ID (optional, search by date range if not provided)"
                },
                "start_datetime": {
                    "type": "string",
                    "description": "Start datetime to search for events (ISO 8601 format)"
                },
                "end_datetime": {
                    "type": "string",
                    "description": "End datetime to search for events (ISO 8601 format)"
                },
                "subject_contains": {
                    "type": "string",
                    "description": "Filter events containing this text in subject"
                }
            },
            "required": []
        }
    },
    {
        "name": "send_email",
        "description": "Send an email with meeting minutes to attendees. Supports HTML formatting.",
        "input_schema": {
            "type": "object",
            "properties": {
                "to": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of recipient email addresses"
                },
                "subject": {
                    "type": "string",
                    "description": "Email subject line"
                },
                "body": {
                    "type": "string",
                    "description": "Email body in HTML format"
                },
                "cc": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional CC recipients"
                }
            },
            "required": ["to", "subject", "body"]
        }
    },
    {
        "name": "list_planner_plans",
        "description": "List available Microsoft Planner plans for the user",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "create_planner_task",
        "description": "Create a new task in Microsoft Planner. Note: Create the task first, then use assign_planner_task to assign it.",
        "input_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "string",
                    "description": "The Planner plan ID"
                },
                "title": {
                    "type": "string",
                    "description": "Task title/description"
                },
                "due_datetime": {
                    "type": "string",
                    "description": "Due date in ISO 8601 format"
                },
                "bucket_id": {
                    "type": "string",
                    "description": "Optional bucket ID within the plan"
                }
            },
            "required": ["plan_id", "title"]
        }
    },
    {
        "name": "assign_planner_task",
        "description": "Assign a Planner task to a user",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {
                    "type": "string",
                    "description": "The task ID to assign"
                },
                "user_id": {
                    "type": "string",
                    "description": "User ID to assign the task to"
                }
            },
            "required": ["task_id", "user_id"]
        }
    },
    {
        "name": "lookup_user_id",
        "description": "Convert an email address to a Microsoft user ID for task assignment",
        "input_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "description": "User email address"
                }
            },
            "required": ["email"]
        }
    },
]

# Tool handler mapping - will be populated by the tools module
TOOL_HANDLERS: Dict[str, Callable] = {}


def register_tool(name: str):
    """Decorator to register a tool handler."""
    def decorator(func: Callable) -> Callable:
        TOOL_HANDLERS[name] = func
        return func
    return decorator
