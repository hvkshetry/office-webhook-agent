"""Application settings loaded from environment variables."""

import json
import logging
from pydantic_settings import BaseSettings
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)


def get_claude_credentials() -> str:
    """
    Get Anthropic API key from Claude Code CLI credentials.

    Uses Claude Max subscription via Claude Code CLI authentication
    stored in ~/.claude/.credentials.json.
    """
    credentials_path = Path.home() / ".claude" / ".credentials.json"

    if not credentials_path.exists():
        raise RuntimeError(
            "Claude Code CLI credentials not found.\n"
            "Please authenticate: npm install -g @anthropic-ai/claude-code && claude"
        )

    try:
        with open(credentials_path) as f:
            creds = json.load(f)

        oauth = creds.get("claudeAiOauth", {})
        access_token = oauth.get("accessToken")

        if not access_token:
            raise RuntimeError("No access token in Claude credentials")

        logger.info("Using Claude Code CLI credentials (Claude Max subscription)")
        return access_token

    except json.JSONDecodeError as e:
        raise RuntimeError(f"Invalid Claude credentials file: {e}")


class Settings(BaseSettings):
    """Configuration for the Transcript Webhook Agent."""

    # Microsoft Graph API
    GRAPH_TOKEN_PATH: Path = Path("/home/hvksh/.office-mcp-tokens.json")
    GRAPH_CLIENT_ID: str = ""
    GRAPH_CLIENT_SECRET: str = ""
    GRAPH_TENANT_ID: str = "common"
    USER_ID: str = "326d3b19-345b-440e-946d-f94e6fbf57f6"

    # Webhook Configuration
    WEBHOOK_URL: str = "https://webhook.puranwater.com/webhook/transcripts"
    WEBHOOK_LIFECYCLE_URL: str = "https://webhook.puranwater.com/webhook/lifecycle"
    WEBHOOK_CLIENT_STATE: str = "transcript-webhook-secret"
    WEBHOOK_PORT: int = 8000

    # Subscription Settings
    SUBSCRIPTION_EXPIRATION_MINUTES: int = 4230  # Max allowed by Graph API (~70 hours)
    SUBSCRIPTION_RENEWAL_BUFFER_MINUTES: int = 60  # Renew 1 hour before expiry

    # Filtering - toggle to only process meetings you organized
    FILTER_BY_ORGANIZER: bool = False
    ORGANIZER_USER_ID: str = "326d3b19-345b-440e-946d-f94e6fbf57f6"

    # Agent Settings
    MAX_AGENT_ITERATIONS: int = 20
    CLAUDE_MODEL: str = "claude-sonnet-4-5-20250929"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
