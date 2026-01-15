"""Teams meeting tool implementations."""

import logging
import re
from typing import Dict, Any, List, Optional

from ..graph import get_graph_client
from .schemas import register_tool

logger = logging.getLogger(__name__)


async def convert_thread_id_to_meeting_id(thread_id: str) -> str:
    """
    Convert a Teams thread ID to an online meeting ID.

    Thread IDs are in format: 19:meeting_ZWQxMjQ1OTUtNzY4ZC00Y2FmLTg4ZTQtYjRkNDIyY2NmZTZi@thread.v2
    """
    if not thread_id.startswith("19:meeting_"):
        # Already a meeting ID or unknown format
        return thread_id

    client = await get_graph_client()

    # Get chat details to find the join URL
    chat_response = await client.get(f"/chats/{thread_id}")

    online_meeting_info = chat_response.get("onlineMeetingInfo")
    if not online_meeting_info:
        raise ValueError(f"Chat {thread_id} does not have online meeting information")

    join_url = online_meeting_info.get("joinWebUrl")
    if not join_url:
        raise ValueError("No join URL found in online meeting info")

    # Look up the meeting by join URL
    # URL encode the join URL for the filter
    from urllib.parse import quote
    encoded_url = quote(join_url, safe="")

    meetings_response = await client.get(
        "/me/onlineMeetings",
        params={"$filter": f"joinWebUrl eq '{join_url}'"}
    )

    meetings = meetings_response.get("value", [])
    if not meetings:
        raise ValueError(f"No online meeting found for join URL: {join_url}")

    return meetings[0]["id"]


@register_tool("get_transcript")
async def get_transcript(meeting_id: str, transcript_id: str) -> Dict[str, Any]:
    """
    Retrieve transcript content for a meeting.

    Args:
        meeting_id: Online meeting ID or thread ID
        transcript_id: Transcript ID to retrieve

    Returns:
        Transcript content with metadata
    """
    client = await get_graph_client()

    # Convert thread ID if needed
    if meeting_id.startswith("19:meeting_"):
        logger.info(f"Converting thread ID to meeting ID: {meeting_id}")
        meeting_id = await convert_thread_id_to_meeting_id(meeting_id)

    logger.info(f"Retrieving transcript {transcript_id} for meeting {meeting_id}")

    # Get transcript metadata
    transcript_meta = await client.get(
        f"/me/onlineMeetings/{meeting_id}/transcripts/{transcript_id}"
    )

    # Get transcript content in VTT format
    content = await client.get(
        f"/me/onlineMeetings/{meeting_id}/transcripts/{transcript_id}/content",
        params={"$format": "text/vtt"}
    )

    # Parse VTT to readable format
    parsed_content = parse_vtt_transcript(content)

    return {
        "transcript_id": transcript_id,
        "meeting_id": meeting_id,
        "created": transcript_meta.get("createdDateTime"),
        "content": parsed_content,
        "raw_vtt": content[:500] + "..." if len(content) > 500 else content  # Include sample
    }


@register_tool("list_transcripts")
async def list_transcripts(meeting_id: str) -> Dict[str, Any]:
    """
    List available transcripts for a meeting.

    Args:
        meeting_id: Online meeting ID or thread ID

    Returns:
        List of transcript IDs and metadata
    """
    client = await get_graph_client()

    # Convert thread ID if needed
    if meeting_id.startswith("19:meeting_"):
        meeting_id = await convert_thread_id_to_meeting_id(meeting_id)

    response = await client.get(f"/me/onlineMeetings/{meeting_id}/transcripts")

    transcripts = response.get("value", [])
    return {
        "meeting_id": meeting_id,
        "count": len(transcripts),
        "transcripts": [
            {
                "id": t["id"],
                "created": t.get("createdDateTime"),
            }
            for t in transcripts
        ]
    }


@register_tool("get_meeting_participants")
async def get_meeting_participants(meeting_id: str) -> Dict[str, Any]:
    """
    Get meeting attendance report.

    Args:
        meeting_id: Online meeting ID or thread ID

    Returns:
        List of participants with join/leave times
    """
    client = await get_graph_client()

    # Convert thread ID if needed
    if meeting_id.startswith("19:meeting_"):
        meeting_id = await convert_thread_id_to_meeting_id(meeting_id)

    # Get attendance reports
    reports = await client.get(f"/me/onlineMeetings/{meeting_id}/attendanceReports")

    if not reports.get("value"):
        return {
            "meeting_id": meeting_id,
            "error": "No attendance reports found",
            "participants": []
        }

    # Get the most recent report
    latest_report = reports["value"][0]

    # Get attendee records
    records = await client.get(
        f"/me/onlineMeetings/{meeting_id}/attendanceReports/{latest_report['id']}/attendanceRecords"
    )

    participants = []
    for record in records.get("value", []):
        participants.append({
            "email": record.get("emailAddress"),
            "display_name": record.get("identity", {}).get("displayName"),
            "role": record.get("role", "attendee"),
            "join_time": record.get("joinDateTime"),
            "leave_time": record.get("leaveDateTime"),
            "total_attendance_seconds": record.get("totalAttendanceInSeconds"),
        })

    return {
        "meeting_id": meeting_id,
        "report_id": latest_report["id"],
        "meeting_start": latest_report.get("meetingStartDateTime"),
        "meeting_end": latest_report.get("meetingEndDateTime"),
        "count": len(participants),
        "participants": participants
    }


def parse_vtt_transcript(vtt_content: str) -> str:
    """
    Parse WebVTT format to readable text.

    Args:
        vtt_content: Raw VTT transcript content

    Returns:
        Human-readable transcript with speaker labels
    """
    lines = vtt_content.split('\n')
    output = []
    current_speaker = None
    current_text = []

    for line in lines:
        # Skip VTT header and empty lines
        if line == 'WEBVTT' or line.strip() == '':
            continue
        # Skip timestamp lines
        if '-->' in line:
            continue

        # Check for speaker tag
        if line.startswith('<v '):
            # Save previous speaker's text
            if current_speaker and current_text:
                output.append(f"**{current_speaker}**: {' '.join(current_text)}")
                current_text = []

            # Extract speaker name and text
            match = re.match(r'<v ([^>]+)>(.+)', line)
            if match:
                current_speaker = match.group(1)
                text = match.group(2).strip()
                if text and text != '</v>':
                    # Remove closing tag if present
                    text = re.sub(r'</v>$', '', text).strip()
                    if text:
                        current_text.append(text)
        elif current_speaker and line.strip():
            # Continuation of current speaker's text
            text = line.strip()
            text = re.sub(r'</v>$', '', text).strip()
            if text:
                current_text.append(text)

    # Add last speaker's text
    if current_speaker and current_text:
        output.append(f"**{current_speaker}**: {' '.join(current_text)}")

    return '\n\n'.join(output)
