"""Microsoft Graph subscription management for transcript notifications."""

import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional

from ..config import settings
from ..graph import get_graph_client

logger = logging.getLogger(__name__)


async def create_transcript_subscription() -> Dict[str, Any]:
    """
    Create a subscription for transcript notifications.

    Returns:
        Subscription details including ID and expiration
    """
    client = await get_graph_client()

    # Calculate expiration (max 4230 minutes for most resources)
    expiration = datetime.now(timezone.utc) + timedelta(
        minutes=settings.SUBSCRIPTION_EXPIRATION_MINUTES
    )

    # Resource path for user-level transcript notifications
    resource = f"users/{settings.USER_ID}/onlineMeetings/getAllTranscripts"

    subscription_payload = {
        "changeType": "created",
        "notificationUrl": settings.WEBHOOK_URL,
        "resource": resource,
        "expirationDateTime": expiration.isoformat().replace("+00:00", "Z"),
        "clientState": settings.WEBHOOK_CLIENT_STATE,
        "latestSupportedTlsVersion": "v1_2",
    }

    # Add lifecycle notification URL if expiration > 1 hour
    if settings.SUBSCRIPTION_EXPIRATION_MINUTES > 60:
        subscription_payload["lifecycleNotificationUrl"] = settings.WEBHOOK_LIFECYCLE_URL

    logger.info(f"Creating transcript subscription for resource: {resource}")

    response = await client.post("/subscriptions", subscription_payload)

    result = {
        "id": response["id"],
        "resource": response["resource"],
        "expiration": response["expirationDateTime"],
        "notification_url": response.get("notificationUrl"),
    }

    logger.info(f"Created subscription {result['id']}, expires {result['expiration']}")
    return result


async def renew_subscription(subscription_id: str) -> Dict[str, Any]:
    """
    Renew an existing subscription before it expires.

    Args:
        subscription_id: The subscription ID to renew

    Returns:
        Updated subscription details
    """
    client = await get_graph_client()

    expiration = datetime.now(timezone.utc) + timedelta(
        minutes=settings.SUBSCRIPTION_EXPIRATION_MINUTES
    )

    logger.info(f"Renewing subscription {subscription_id}")

    response = await client.patch(
        f"/subscriptions/{subscription_id}",
        {"expirationDateTime": expiration.isoformat().replace("+00:00", "Z")},
    )

    result = {
        "id": subscription_id,
        "new_expiration": response.get("expirationDateTime"),
    }

    logger.info(f"Renewed subscription {subscription_id}, new expiration: {result['new_expiration']}")
    return result


async def delete_subscription(subscription_id: str) -> bool:
    """
    Delete a subscription.

    Args:
        subscription_id: The subscription ID to delete

    Returns:
        True if deleted successfully
    """
    client = await get_graph_client()

    logger.info(f"Deleting subscription {subscription_id}")
    await client.delete(f"/subscriptions/{subscription_id}")

    logger.info(f"Deleted subscription {subscription_id}")
    return True


async def list_subscriptions() -> List[Dict[str, Any]]:
    """
    List all active subscriptions.

    Returns:
        List of subscription details
    """
    client = await get_graph_client()

    response = await client.get("/subscriptions")
    subscriptions = response.get("value", [])

    # Filter to only transcript subscriptions
    transcript_subscriptions = [
        {
            "id": sub["id"],
            "resource": sub["resource"],
            "change_type": sub["changeType"],
            "expiration": sub["expirationDateTime"],
            "notification_url": sub.get("notificationUrl"),
        }
        for sub in subscriptions
        if "transcripts" in sub.get("resource", "").lower()
    ]

    logger.info(f"Found {len(transcript_subscriptions)} transcript subscription(s)")
    return transcript_subscriptions


async def recreate_subscription(old_subscription_id: str) -> Dict[str, Any]:
    """
    Recreate a subscription that was removed.

    Args:
        old_subscription_id: The old subscription ID (will be deleted if exists)

    Returns:
        New subscription details
    """
    # Try to delete old subscription if it exists
    try:
        await delete_subscription(old_subscription_id)
    except Exception as e:
        logger.debug(f"Could not delete old subscription {old_subscription_id}: {e}")

    # Create new subscription
    return await create_transcript_subscription()


async def get_subscription_status() -> Optional[Dict[str, Any]]:
    """
    Get the current transcript subscription status.

    Returns:
        Subscription details if found, None otherwise
    """
    subscriptions = await list_subscriptions()
    if subscriptions:
        return subscriptions[0]
    return None


async def ensure_subscription_exists() -> Dict[str, Any]:
    """
    Ensure a transcript subscription exists, creating one if needed.

    Returns:
        Current subscription details
    """
    subscriptions = await list_subscriptions()

    if subscriptions:
        sub = subscriptions[0]
        # Check if subscription is about to expire
        expiration = datetime.fromisoformat(sub["expiration"].replace("Z", "+00:00"))
        time_until_expiry = expiration - datetime.now(timezone.utc)

        if time_until_expiry < timedelta(minutes=settings.SUBSCRIPTION_RENEWAL_BUFFER_MINUTES):
            logger.info("Subscription expiring soon, renewing...")
            await renew_subscription(sub["id"])
            return await get_subscription_status()

        return sub

    # No subscription found, create one
    logger.info("No transcript subscription found, creating...")
    return await create_transcript_subscription()
