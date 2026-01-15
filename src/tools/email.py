"""Email tool implementations."""

import logging
from typing import Dict, Any, List, Optional

from ..graph import get_graph_client
from .schemas import register_tool

logger = logging.getLogger(__name__)


@register_tool("send_email")
async def send_email(
    to: List[str],
    subject: str,
    body: str,
    cc: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Send an email via Microsoft Graph.

    Args:
        to: List of recipient email addresses
        subject: Email subject line
        body: Email body in HTML format
        cc: Optional list of CC recipients

    Returns:
        Result indicating success/failure
    """
    client = await get_graph_client()

    # Format recipients
    to_recipients = [
        {"emailAddress": {"address": email}}
        for email in to
    ]

    cc_recipients = []
    if cc:
        cc_recipients = [
            {"emailAddress": {"address": email}}
            for email in cc
        ]

    # Wrap body in HTML structure if not already
    if not body.strip().lower().startswith("<html"):
        body = f"<html><body>{body}</body></html>"

    message = {
        "message": {
            "subject": subject,
            "body": {
                "contentType": "HTML",
                "content": body,
            },
            "toRecipients": to_recipients,
        }
    }

    if cc_recipients:
        message["message"]["ccRecipients"] = cc_recipients

    logger.info(f"Sending email to {len(to)} recipient(s): {subject}")

    await client.post("/me/sendMail", message)

    return {
        "success": True,
        "recipients": to,
        "cc": cc or [],
        "subject": subject,
    }


async def create_draft_email(
    to: List[str],
    subject: str,
    body: str,
    cc: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Create a draft email.

    Args:
        to: List of recipient email addresses
        subject: Email subject line
        body: Email body in HTML format
        cc: Optional list of CC recipients

    Returns:
        Draft message details including ID
    """
    client = await get_graph_client()

    to_recipients = [
        {"emailAddress": {"address": email}}
        for email in to
    ]

    cc_recipients = []
    if cc:
        cc_recipients = [
            {"emailAddress": {"address": email}}
            for email in cc
        ]

    if not body.strip().lower().startswith("<html"):
        body = f"<html><body>{body}</body></html>"

    draft = {
        "subject": subject,
        "body": {
            "contentType": "HTML",
            "content": body,
        },
        "toRecipients": to_recipients,
    }

    if cc_recipients:
        draft["ccRecipients"] = cc_recipients

    response = await client.post("/me/messages", draft)

    return {
        "success": True,
        "draft_id": response["id"],
        "subject": subject,
        "recipients": to,
    }
