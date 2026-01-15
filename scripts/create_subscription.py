#!/usr/bin/env python3
"""Script to create a Microsoft Graph subscription for transcript notifications."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.subscriptions.manager import (
    create_transcript_subscription,
    list_subscriptions,
    delete_subscription,
)


async def main():
    """Create or recreate transcript subscription."""
    print("Transcript Webhook Agent - Subscription Manager")
    print("=" * 50)

    # Check existing subscriptions
    print("\nChecking existing subscriptions...")
    try:
        existing = await list_subscriptions()
        if existing:
            print(f"Found {len(existing)} existing transcript subscription(s):")
            for sub in existing:
                print(f"  - ID: {sub['id']}")
                print(f"    Resource: {sub['resource']}")
                print(f"    Expires: {sub['expiration']}")
                print()

            response = input("Delete existing and create new? [y/N]: ")
            if response.lower() == 'y':
                for sub in existing:
                    print(f"Deleting subscription {sub['id']}...")
                    await delete_subscription(sub['id'])
            else:
                print("Keeping existing subscriptions.")
                return
    except Exception as e:
        print(f"Error checking subscriptions: {e}")

    # Create new subscription
    print("\nCreating new transcript subscription...")
    try:
        result = await create_transcript_subscription()
        print("\n✅ Subscription created successfully!")
        print(f"   ID: {result['id']}")
        print(f"   Resource: {result['resource']}")
        print(f"   Expires: {result['expiration']}")
        print(f"   Webhook URL: {result.get('notification_url')}")
    except Exception as e:
        print(f"\n❌ Failed to create subscription: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
