#!/bin/bash
# Start script for Transcript Webhook Agent

set -e

cd /home/hvksh/admin/transcript-webhook-agent

echo "Transcript Webhook Agent"
echo "========================"
echo ""

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✓ Virtual environment activated"
else
    echo "❌ Virtual environment not found. Run: python3 -m venv venv && source venv/bin/activate && pip install -e ."
    exit 1
fi

# Check for .env file
if [ ! -f .env ]; then
    echo "⚠️  No .env file found. Creating from example..."
    cp .env.example .env
    echo "Please edit .env with your settings before running again."
    exit 1
fi

# Check for Claude Code CLI credentials (Claude Max subscription)
if [ ! -f ~/.claude/.credentials.json ]; then
    echo "❌ Claude Code CLI credentials not found."
    echo "   Please authenticate: npm install -g @anthropic-ai/claude-code && claude"
    exit 1
fi
echo "✓ Using Claude Code CLI credentials (Claude Max)"

# Check for office-mcp tokens
if [ ! -f "${GRAPH_TOKEN_PATH:-/home/hvksh/.office-mcp-tokens.json}" ]; then
    echo "⚠️  Office-MCP tokens not found."
    echo "   Please authenticate with office-mcp first."
    exit 1
fi

echo "✓ Configuration looks good"
echo ""
echo "Starting server on port ${WEBHOOK_PORT:-8000}..."
echo "Webhook URL: ${WEBHOOK_URL:-https://webhook.puranwater.com/webhook/transcripts}"
echo ""
echo "To create the subscription, run in another terminal:"
echo "  python scripts/create_subscription.py"
echo ""
echo "To start Cloudflare Tunnel, run in another terminal:"
echo "  cloudflared tunnel run transcript-webhook"
echo ""

uvicorn src.main:app --host 0.0.0.0 --port ${WEBHOOK_PORT:-8000}
