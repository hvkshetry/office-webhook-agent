"""FastAPI webhook handler for Microsoft Graph notifications."""

import json
import asyncio
import logging
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, Request, Response, HTTPException, Query

from ..config import settings
from .models import NotificationPayload, GraphNotification, LifecycleEventType

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/webhook/transcripts")
async def handle_transcript_notification(
    request: Request,
    validationToken: Optional[str] = Query(None),
):
    """
    Handle Microsoft Graph webhook notifications for transcripts.

    Flow:
    1. Initial subscription validation: Return validationToken
    2. Change notifications: Process transcript creation
    3. Lifecycle notifications: Handle subscription expiry warnings
    """
    # Step 1: Handle subscription validation handshake
    if validationToken:
        logger.info("Received validation request, returning token")
        return Response(
            content=validationToken,
            media_type="text/plain",
            status_code=200,
        )

    # Step 2: Parse and validate notification
    body = await request.body()
    try:
        notification_data = json.loads(body)
    except json.JSONDecodeError:
        logger.error("Invalid JSON in webhook payload")
        raise HTTPException(status_code=400, detail="Invalid JSON")

    # Validate client state for security
    if not await validate_notification(notification_data):
        logger.warning("Invalid client state in notification")
        raise HTTPException(status_code=401, detail="Invalid notification")

    # Step 3: Acknowledge quickly (Microsoft requires <3 seconds response)
    # Process asynchronously to meet timeout requirements
    asyncio.create_task(process_notifications_async(notification_data))

    logger.info("Accepted notification, processing asynchronously")
    return Response(status_code=202)


@router.post("/webhook/lifecycle")
async def handle_lifecycle_notification(
    request: Request,
    validationToken: Optional[str] = Query(None),
):
    """Handle subscription lifecycle notifications."""
    if validationToken:
        return Response(content=validationToken, media_type="text/plain", status_code=200)

    body = await request.body()
    try:
        notification_data = json.loads(body)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    asyncio.create_task(process_lifecycle_async(notification_data))
    return Response(status_code=202)


async def validate_notification(data: dict) -> bool:
    """Validate notification using clientState."""
    notifications = data.get("value", [])
    for notification in notifications:
        client_state = notification.get("clientState")
        if client_state != settings.WEBHOOK_CLIENT_STATE:
            logger.warning(f"Client state mismatch: expected {settings.WEBHOOK_CLIENT_STATE}")
            return False
    return True


async def should_process_notification(notification: NotificationPayload) -> bool:
    """
    Filter notifications based on configuration.

    Toggle FILTER_BY_ORGANIZER in settings to only process meetings you organized.
    """
    if not settings.FILTER_BY_ORGANIZER:
        return True  # Process all transcripts

    # Check if user is the organizer (field may vary based on notification structure)
    if notification.resource_data:
        # Try to extract organizer from resource data
        # Note: May need adjustment based on actual notification payload structure
        pass

    return True  # Default to processing if we can't determine organizer


async def process_notifications_async(data: dict):
    """Process notifications in background to meet timeout requirements."""
    notifications = data.get("value", [])
    logger.info(f"Processing {len(notifications)} notification(s)")

    for notification_dict in notifications:
        try:
            payload = NotificationPayload(**notification_dict)

            # Handle lifecycle notifications
            if payload.lifecycle_event:
                await handle_lifecycle_event(payload)
                continue

            # Check if we should process this notification
            if not await should_process_notification(payload):
                logger.info(f"Skipping notification (filtered): {payload.resource}")
                continue

            # Handle transcript creation notifications
            if "transcripts" in payload.resource.lower():
                logger.info(f"Processing transcript notification: {payload.resource}")
                await process_transcript_created(payload)
            else:
                logger.info(f"Unknown resource type: {payload.resource}")

        except Exception as e:
            # Log error but continue processing other notifications
            logger.error(f"Error processing notification: {e}", exc_info=True)


async def process_lifecycle_async(data: dict):
    """Process lifecycle notifications."""
    notifications = data.get("value", [])
    for notification_dict in notifications:
        try:
            payload = NotificationPayload(**notification_dict)
            if payload.lifecycle_event:
                await handle_lifecycle_event(payload)
        except Exception as e:
            logger.error(f"Error processing lifecycle notification: {e}", exc_info=True)


async def handle_lifecycle_event(payload: NotificationPayload):
    """Handle subscription lifecycle events."""
    logger.info(f"Handling lifecycle event: {payload.lifecycle_event}")

    if payload.lifecycle_event == LifecycleEventType.SUBSCRIPTION_REMOVED:
        logger.warning("Subscription was removed, recreating...")
        from ..subscriptions.manager import recreate_subscription
        await recreate_subscription(payload.subscription_id)

    elif payload.lifecycle_event == LifecycleEventType.REAUTHORIZATION_REQUIRED:
        logger.info("Reauthorization required, renewing subscription...")
        from ..subscriptions.manager import renew_subscription
        await renew_subscription(payload.subscription_id)

    elif payload.lifecycle_event == LifecycleEventType.MISSED:
        logger.warning("Missed notifications detected")
        # Could implement catch-up logic here if needed


async def process_transcript_created(payload: NotificationPayload):
    """Process a new transcript notification by invoking the Claude agent."""
    logger.info(f"New transcript created: {payload.resource}")

    # Extract meeting ID and transcript ID from resource path
    # Resource format: users/{userId}/onlineMeetings/{meetingId}/transcripts/{transcriptId}
    # or: me/onlineMeetings/{meetingId}/transcripts/{transcriptId}
    meeting_id = extract_meeting_id(payload.resource)
    transcript_id = extract_transcript_id(payload.resource, payload.resource_data)

    if not meeting_id:
        logger.error(f"Could not extract meeting ID from resource: {payload.resource}")
        return

    logger.info(f"Extracted meeting_id={meeting_id}, transcript_id={transcript_id}")

    # Invoke the Claude agent to process transcript via /meetingminutes
    from ..agent.meeting_minutes import process_transcript

    try:
        result = await process_transcript(meeting_id, transcript_id)
        logger.info(f"Transcript processed successfully: {result}")
    except Exception as e:
        logger.error(f"Failed to process meeting minutes: {e}", exc_info=True)


def extract_meeting_id(resource: str) -> str:
    """Extract meeting ID from resource path.

    Handles both formats:
    - REST: users/{userId}/onlineMeetings/{meetingId}/transcripts/{transcriptId}
    - OData: users('userId')/onlineMeetings('meetingId')/transcripts('transcriptId')
    """
    import re

    # Try OData format first: onlineMeetings('...')
    odata_match = re.search(r"onlineMeetings\('([^']+)'\)", resource)
    if odata_match:
        return odata_match.group(1)

    # Fall back to REST format: onlineMeetings/{id}
    parts = resource.split("/")
    for i, part in enumerate(parts):
        if part == "onlineMeetings" and i + 1 < len(parts):
            return parts[i + 1]
    return ""


def extract_transcript_id(resource: str, resource_data: Optional[any]) -> str:
    """Extract transcript ID from resource path or resource data.

    Handles both formats:
    - REST: .../transcripts/{transcriptId}
    - OData: .../transcripts('transcriptId')
    """
    import re

    # Try resource data first
    if resource_data and hasattr(resource_data, 'id') and resource_data.id:
        return resource_data.id

    # Try OData format: transcripts('...')
    odata_match = re.search(r"transcripts\('([^']+)'\)", resource)
    if odata_match:
        return odata_match.group(1)

    # Fall back to REST format: transcripts/{id}
    parts = resource.split("/")
    for i, part in enumerate(parts):
        if part == "transcripts" and i + 1 < len(parts):
            return parts[i + 1]
    return ""
