"""Automatic subscription renewal scheduler."""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

from ..config import settings
from .manager import list_subscriptions, renew_subscription, create_transcript_subscription

logger = logging.getLogger(__name__)

# Global flag to control scheduler
_scheduler_running = False
_scheduler_task: Optional[asyncio.Task] = None


async def start_renewal_scheduler():
    """
    Start the automatic subscription renewal scheduler.

    Checks subscriptions periodically and renews them before expiry.
    """
    global _scheduler_running
    _scheduler_running = True

    # Check interval (check every 30 minutes)
    check_interval_seconds = 30 * 60

    logger.info("Starting subscription renewal scheduler")

    while _scheduler_running:
        try:
            await check_and_renew_subscriptions()
        except Exception as e:
            logger.error(f"Error in renewal scheduler: {e}", exc_info=True)

        # Wait before next check
        await asyncio.sleep(check_interval_seconds)


async def stop_renewal_scheduler():
    """Stop the renewal scheduler."""
    global _scheduler_running
    _scheduler_running = False
    logger.info("Stopping subscription renewal scheduler")


async def check_and_renew_subscriptions():
    """Check subscription status and renew if needed."""
    try:
        subscriptions = await list_subscriptions()

        if not subscriptions:
            logger.warning("No transcript subscriptions found, creating one...")
            await create_transcript_subscription()
            return

        for sub in subscriptions:
            try:
                expiration = datetime.fromisoformat(
                    sub["expiration"].replace("Z", "+00:00")
                )
                time_until_expiry = expiration - datetime.now(timezone.utc)
                buffer = timedelta(minutes=settings.SUBSCRIPTION_RENEWAL_BUFFER_MINUTES)

                if time_until_expiry < buffer:
                    logger.info(
                        f"Subscription {sub['id']} expires in {time_until_expiry}, renewing..."
                    )
                    await renew_subscription(sub["id"])
                else:
                    logger.debug(
                        f"Subscription {sub['id']} has {time_until_expiry} until expiry"
                    )
            except Exception as e:
                logger.error(f"Error processing subscription {sub.get('id')}: {e}")

    except Exception as e:
        logger.error(f"Error checking subscriptions: {e}", exc_info=True)
