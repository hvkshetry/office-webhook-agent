#!/usr/bin/env python3
"""Script to test the webhook endpoint with a sample notification."""

import asyncio
import json
import sys
from pathlib import Path

import httpx

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings


# Sample notification payload (similar to what Microsoft Graph sends)
SAMPLE_NOTIFICATION = {
    "value": [
        {
            "subscriptionId": "test-subscription-id",
            "subscriptionExpirationDateTime": "2026-01-15T00:00:00Z",
            "changeType": "created",
            "resource": f"users/{settings.USER_ID}/onlineMeetings/test-meeting-id/transcripts/test-transcript-id",
            "resourceData": {
                "id": "test-transcript-id",
                "@odata.type": "#microsoft.graph.callTranscript",
            },
            "clientState": settings.WEBHOOK_CLIENT_STATE,
            "tenantId": "test-tenant-id",
        }
    ]
}


async def test_validation():
    """Test the webhook validation handshake."""
    print("Testing webhook validation...")

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"http://localhost:{settings.WEBHOOK_PORT}/webhook/transcripts",
            params={"validationToken": "test-validation-token"}
        )

        if response.status_code == 200 and response.text == "test-validation-token":
            print("✅ Validation handshake works!")
        else:
            print(f"❌ Validation failed: {response.status_code} - {response.text}")


async def test_notification():
    """Test sending a sample notification."""
    print("\nTesting notification handling...")

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"http://localhost:{settings.WEBHOOK_PORT}/webhook/transcripts",
            json=SAMPLE_NOTIFICATION,
        )

        if response.status_code == 202:
            print("✅ Notification accepted (202)!")
            print("   Check server logs for processing output.")
        else:
            print(f"❌ Notification failed: {response.status_code} - {response.text}")


async def test_health():
    """Test the health endpoint."""
    print("\nTesting health endpoint...")

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"http://localhost:{settings.WEBHOOK_PORT}/health"
        )

        if response.status_code == 200:
            print("✅ Health check passed!")
            print(f"   Response: {response.json()}")
        else:
            print(f"❌ Health check failed: {response.status_code}")


async def main():
    """Run all tests."""
    print("Transcript Webhook Agent - Test Suite")
    print("=" * 50)
    print(f"Testing against: http://localhost:{settings.WEBHOOK_PORT}")
    print()

    try:
        await test_health()
        await test_validation()
        await test_notification()
    except httpx.ConnectError:
        print("\n❌ Could not connect to server!")
        print("   Make sure the server is running:")
        print("   uvicorn src.main:app --reload --port 8000")


if __name__ == "__main__":
    asyncio.run(main())
