"""
Workflow executor using Claude Code SDK.

Executes workflows by routing webhooks to slash commands inherited from your
Claude Code project directory (configured via CLAUDE_PROJECT_DIR):
- MCP servers (office-mcp, etc.)
- CLAUDE.md (system context)
- Slash commands (custom workflows)
"""

import logging
from typing import Dict, Any

from claude_code_sdk import query, ClaudeCodeOptions

from ..config import settings
from .system_prompt import get_webhook_prompt

logger = logging.getLogger(__name__)


async def execute_workflow(webhook_type: str, **params) -> Dict[str, Any]:
    """
    Execute a workflow by routing to the appropriate slash command.

    Args:
        webhook_type: One of "transcript", "email", "calendar"
        **params: Parameters for the webhook (meeting_id, email_id, etc.)

    Returns:
        Processing results with status and summary
    """
    logger.info(f"Starting {webhook_type} workflow with params: {list(params.keys())}")

    # Validate CLAUDE_PROJECT_DIR is configured
    if not settings.CLAUDE_PROJECT_DIR:
        raise RuntimeError(
            "CLAUDE_PROJECT_DIR not configured. "
            "Set it to your Claude Code project directory that contains "
            ".mcp.json, CLAUDE.md, and .claude/commands/"
        )

    try:
        prompt = get_webhook_prompt(webhook_type, **params)
        logger.info(f"Routing to slash command via Claude Code SDK")

        full_response = []
        async for message in query(
            prompt=prompt,
            options=ClaudeCodeOptions(
                model="sonnet",
                max_turns=settings.MAX_AGENT_ITERATIONS,
                permission_mode="bypassPermissions",
                cwd=settings.CLAUDE_PROJECT_DIR,  # Inherit MCP servers, slash commands, CLAUDE.md
            )
        ):
            if hasattr(message, 'content'):
                for block in message.content:
                    if hasattr(block, 'text'):
                        full_response.append(block.text)
                        logger.debug(f"Response chunk: {block.text[:100]}...")

        response_text = "\n".join(full_response)
        logger.info(f"{webhook_type} workflow completed")

        return {
            "status": "completed",
            "webhook_type": webhook_type,
            "summary": response_text,
        }

    except Exception as e:
        logger.error(f"Workflow error: {e}", exc_info=True)
        return {
            "status": "error",
            "webhook_type": webhook_type,
            "error": str(e),
        }


# Convenience functions for specific webhook types

async def process_transcript(meeting_id: str, transcript_id: str) -> Dict[str, Any]:
    """Process a meeting transcript via /meetingminutes."""
    return await execute_workflow("transcript", meeting_id=meeting_id, transcript_id=transcript_id)


async def process_email(email_id: str, sender: str = "", subject: str = "") -> Dict[str, Any]:
    """Process incoming email - analyze and draft response if needed."""
    return await execute_workflow("email", email_id=email_id, sender=sender, subject=subject)


async def process_calendar(event_id: str, subject: str = "", start_time: str = "") -> Dict[str, Any]:
    """Prepare briefing for upcoming meeting via /brief."""
    return await execute_workflow("calendar", event_id=event_id, subject=subject, start_time=start_time)
