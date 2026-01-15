"""Main FastAPI application entry point."""

import logging
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import settings
from .webhook import webhook_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management."""
    logger.info("Starting Transcript Webhook Agent...")
    logger.info(f"Webhook URL: {settings.WEBHOOK_URL}")
    logger.info(f"Filter by organizer: {settings.FILTER_BY_ORGANIZER}")

    # Start subscription renewal scheduler
    from .subscriptions.scheduler import start_renewal_scheduler, stop_renewal_scheduler

    renewal_task = asyncio.create_task(start_renewal_scheduler())

    yield

    # Shutdown
    logger.info("Shutting down Transcript Webhook Agent...")
    await stop_renewal_scheduler()
    renewal_task.cancel()
    try:
        await renewal_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="Transcript Webhook Agent",
    description="Claude Agent SDK app that processes Teams meeting transcripts automatically",
    version="1.0.0",
    lifespan=lifespan,
)

# Include webhook router
app.include_router(webhook_router)


@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "Transcript Webhook Agent",
        "description": "Automatically processes Teams meeting transcripts and creates meeting minutes",
        "webhook_endpoint": "/webhook/transcripts",
        "lifecycle_endpoint": "/webhook/lifecycle",
        "documentation": "/docs",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {
        "status": "healthy",
        "webhook_url": settings.WEBHOOK_URL,
        "filter_by_organizer": settings.FILTER_BY_ORGANIZER,
    }


@app.get("/status")
async def status():
    """Get current subscription and agent status."""
    from .subscriptions.manager import list_subscriptions

    try:
        subscriptions = await list_subscriptions()
        return {
            "status": "operational",
            "subscriptions": subscriptions,
            "settings": {
                "webhook_url": settings.WEBHOOK_URL,
                "filter_by_organizer": settings.FILTER_BY_ORGANIZER,
                "claude_model": settings.CLAUDE_MODEL,
            },
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=settings.WEBHOOK_PORT,
        reload=True,
    )
