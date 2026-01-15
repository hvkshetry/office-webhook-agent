"""Microsoft Planner tool implementations."""

import logging
from typing import Dict, Any, List, Optional

from ..graph import get_graph_client
from .schemas import register_tool

logger = logging.getLogger(__name__)


@register_tool("list_planner_plans")
async def list_planner_plans() -> Dict[str, Any]:
    """
    List available Planner plans for the user.

    Returns:
        List of plans with IDs and titles
    """
    client = await get_graph_client()

    response = await client.get("/me/planner/plans")
    plans = response.get("value", [])

    return {
        "count": len(plans),
        "plans": [
            {
                "id": plan["id"],
                "title": plan.get("title"),
                "owner": plan.get("owner"),
                "created": plan.get("createdDateTime"),
            }
            for plan in plans
        ]
    }


@register_tool("create_planner_task")
async def create_planner_task(
    plan_id: str,
    title: str,
    due_datetime: Optional[str] = None,
    bucket_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Create a new task in Microsoft Planner.

    Note: Use assign_planner_task to assign the task after creation.
    This two-step approach avoids OData type errors.

    Args:
        plan_id: The Planner plan ID
        title: Task title/description
        due_datetime: Due date in ISO 8601 format
        bucket_id: Optional bucket ID within the plan

    Returns:
        Created task details including ID
    """
    client = await get_graph_client()

    task = {
        "planId": plan_id,
        "title": title,
    }

    if due_datetime:
        task["dueDateTime"] = due_datetime

    if bucket_id:
        task["bucketId"] = bucket_id

    logger.info(f"Creating task in plan {plan_id}: {title}")

    response = await client.post("/planner/tasks", task)

    return {
        "success": True,
        "task_id": response["id"],
        "title": response.get("title"),
        "plan_id": response.get("planId"),
        "due_datetime": response.get("dueDateTime"),
        "etag": response.get("@odata.etag"),  # Needed for updates
    }


@register_tool("assign_planner_task")
async def assign_planner_task(
    task_id: str,
    user_id: str,
) -> Dict[str, Any]:
    """
    Assign a Planner task to a user.

    Args:
        task_id: The task ID to assign
        user_id: User ID to assign the task to

    Returns:
        Updated task details
    """
    client = await get_graph_client()

    # Get current task to get etag
    task = await client.get(f"/planner/tasks/{task_id}")
    etag = task.get("@odata.etag")

    # Update assignments
    assignments = task.get("assignments", {})
    assignments[user_id] = {
        "@odata.type": "#microsoft.graph.plannerAssignment",
        "orderHint": " !"
    }

    logger.info(f"Assigning task {task_id} to user {user_id}")

    # Update task with assignments
    response = await client.patch(
        f"/planner/tasks/{task_id}",
        {"assignments": assignments},
        headers={"If-Match": etag} if etag else None
    )

    return {
        "success": True,
        "task_id": task_id,
        "assigned_to": user_id,
    }


@register_tool("lookup_user_id")
async def lookup_user_id(email: str) -> Dict[str, Any]:
    """
    Convert an email address to a Microsoft user ID.

    Args:
        email: User email address

    Returns:
        User ID and display name
    """
    client = await get_graph_client()

    # Search for user by email
    response = await client.get(
        "/users",
        params={"$filter": f"mail eq '{email}' or userPrincipalName eq '{email}'"}
    )

    users = response.get("value", [])

    if not users:
        return {
            "error": f"No user found with email: {email}",
            "email": email,
            "user_id": None,
        }

    user = users[0]
    return {
        "email": email,
        "user_id": user["id"],
        "display_name": user.get("displayName"),
        "user_principal_name": user.get("userPrincipalName"),
    }


async def get_plan_buckets(plan_id: str) -> Dict[str, Any]:
    """
    Get buckets for a plan.

    Args:
        plan_id: The plan ID

    Returns:
        List of buckets
    """
    client = await get_graph_client()

    response = await client.get(f"/planner/plans/{plan_id}/buckets")
    buckets = response.get("value", [])

    return {
        "plan_id": plan_id,
        "count": len(buckets),
        "buckets": [
            {
                "id": b["id"],
                "name": b.get("name"),
                "order_hint": b.get("orderHint"),
            }
            for b in buckets
        ]
    }
