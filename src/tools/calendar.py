"""Calendar tool implementations."""

import logging
from typing import Dict, Any, List, Optional

from ..graph import get_graph_client
from .schemas import register_tool

logger = logging.getLogger(__name__)


@register_tool("get_calendar_event")
async def get_calendar_event(
    event_id: Optional[str] = None,
    start_datetime: Optional[str] = None,
    end_datetime: Optional[str] = None,
    subject_contains: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Get calendar event details.

    This is useful as a fallback to get attendee information when
    get_meeting_participants fails.

    Args:
        event_id: Specific event ID to retrieve
        start_datetime: Start of date range to search
        end_datetime: End of date range to search
        subject_contains: Filter by subject text

    Returns:
        Event details including attendees
    """
    client = await get_graph_client()

    if event_id:
        # Get specific event
        event = await client.get(f"/me/events/{event_id}")
        return format_event(event)

    # Search for events in date range
    params = {}
    if start_datetime and end_datetime:
        params["startDateTime"] = start_datetime
        params["endDateTime"] = end_datetime

    # Use calendarView for date range queries
    if start_datetime and end_datetime:
        response = await client.get(
            "/me/calendarView",
            params={
                "startDateTime": start_datetime,
                "endDateTime": end_datetime,
            }
        )
    else:
        response = await client.get("/me/events", params={"$top": 50})

    events = response.get("value", [])

    # Filter by subject if specified
    if subject_contains:
        subject_lower = subject_contains.lower()
        events = [
            e for e in events
            if subject_lower in e.get("subject", "").lower()
        ]

    if not events:
        return {
            "error": "No matching events found",
            "events": []
        }

    # Return formatted events
    return {
        "count": len(events),
        "events": [format_event(e) for e in events]
    }


def format_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """Format a calendar event response."""
    attendees = []
    for attendee in event.get("attendees", []):
        email_addr = attendee.get("emailAddress", {})
        attendees.append({
            "email": email_addr.get("address"),
            "name": email_addr.get("name"),
            "type": attendee.get("type"),
            "status": attendee.get("status", {}).get("response"),
        })

    organizer = event.get("organizer", {}).get("emailAddress", {})

    return {
        "id": event.get("id"),
        "subject": event.get("subject"),
        "start": event.get("start", {}).get("dateTime"),
        "end": event.get("end", {}).get("dateTime"),
        "location": event.get("location", {}).get("displayName"),
        "is_online_meeting": event.get("isOnlineMeeting"),
        "online_meeting_url": event.get("onlineMeeting", {}).get("joinUrl") if event.get("onlineMeeting") else None,
        "organizer": {
            "email": organizer.get("address"),
            "name": organizer.get("name"),
        },
        "attendees": attendees,
        "attendee_count": len(attendees),
    }
