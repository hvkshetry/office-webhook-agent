#!/bin/bash
# Start script for Office Webhook Agent

set -e

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Office Webhook Agent"
echo "===================="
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

# Source .env to get variables
set -a
source .env
set +a

# Check for Claude Code CLI credentials (Claude Max subscription)
if [ ! -f ~/.claude/.credentials.json ]; then
    echo "❌ Claude Code CLI credentials not found."
    echo "   Please authenticate: npm install -g @anthropic-ai/claude-code && claude"
    exit 1
fi
echo "✓ Using Claude Code CLI credentials (Claude Max)"

# Check for office-mcp tokens
TOKEN_PATH="${GRAPH_TOKEN_PATH:-$HOME/.office-mcp-tokens.json}"
# Expand ~ if present
TOKEN_PATH="${TOKEN_PATH/#\~/$HOME}"
if [ ! -f "$TOKEN_PATH" ]; then
    echo "⚠️  Office-MCP tokens not found at $TOKEN_PATH"
    echo "   Please authenticate with office-mcp first."
    exit 1
fi
echo "✓ Office-MCP tokens found"

# Check for CLAUDE_PROJECT_DIR
if [ -z "$CLAUDE_PROJECT_DIR" ]; then
    echo "❌ CLAUDE_PROJECT_DIR not set in .env"
    echo "   Set it to your Claude Code project directory."
    exit 1
fi
if [ ! -d "$CLAUDE_PROJECT_DIR" ]; then
    echo "❌ CLAUDE_PROJECT_DIR does not exist: $CLAUDE_PROJECT_DIR"
    exit 1
fi
echo "✓ Claude project directory: $CLAUDE_PROJECT_DIR"

echo ""
echo "✓ Configuration looks good"
echo ""
echo "Starting server on port ${WEBHOOK_PORT:-8000}..."
echo "Webhook URL: ${WEBHOOK_URL:-not configured}"
echo ""
echo "To create the subscription, run in another terminal:"
echo "  python scripts/create_subscription.py"
echo ""
echo "To start Cloudflare Tunnel, run in another terminal:"
echo "  cloudflared tunnel run <your-tunnel-name>"
echo ""

uvicorn src.main:app --host 0.0.0.0 --port ${WEBHOOK_PORT:-8000}
