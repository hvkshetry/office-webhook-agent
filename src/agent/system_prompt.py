"""
Webhook routing prompts.

The agent inherits slash commands from ~/admin/.claude/commands/.
These prompts simply route webhooks to the appropriate slash command.
Workflow logic lives in the slash commands (DRY principle).
"""


def get_webhook_prompt(webhook_type: str, **kwargs) -> str:
    """
    Get prompt that routes webhook to appropriate slash command.

    Args:
        webhook_type: One of "transcript", "email", "calendar"
        **kwargs: Parameters to pass to the slash command

    Returns:
        Simple prompt directing agent to execute the slash command
    """
    if webhook_type == "transcript":
        return f"""A Teams meeting transcript is ready for processing.

Meeting ID: {kwargs.get('meeting_id', 'unknown')}
Transcript ID: {kwargs.get('transcript_id', 'unknown')}

Execute /meetingminutes to process this transcript into meeting minutes,
send email to attendees, and create Planner tasks for action items."""

    elif webhook_type == "email":
        return f"""A new email has arrived that may require attention.

Email ID: {kwargs.get('email_id', 'unknown')}
From: {kwargs.get('sender', 'Unknown')}
Subject: {kwargs.get('subject', 'No Subject')}

Analyze this email and determine if a response is needed. If so, draft a
professional response and save as draft for review. Do NOT send automatically."""

    elif webhook_type == "calendar":
        return f"""An upcoming calendar event requires preparation.

Event ID: {kwargs.get('event_id', 'unknown')}
Subject: {kwargs.get('subject', 'Meeting')}
Start Time: {kwargs.get('start_time', 'TBD')}

Execute /brief to prepare a briefing with relevant context from recent
emails and documents related to the attendees and topics."""

    else:
        raise ValueError(f"Unknown webhook type: {webhook_type}. "
                        f"Available: transcript, email, calendar")
