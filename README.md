# Transcript Webhook Agent

A Claude Agent SDK application that automatically processes Teams meeting transcripts and creates comprehensive meeting minutes.

## Features

- **Automatic Transcript Processing**: Receives Microsoft Graph webhook notifications when new transcripts are created
- **Claude-Powered Analysis**: Uses Claude to analyze transcripts and extract key information
- **Email Distribution**: Sends formatted meeting minutes to all attendees
- **Task Creation**: Creates Microsoft Planner tasks for action items

## Architecture

```
Microsoft Graph API  →  FastAPI Webhook Server  →  Claude Agent SDK  →  Actions
   (Transcript)            (Receives)              (Orchestrates)       (Email, Tasks)
```

## Prerequisites

1. **Python 3.11+**
2. **Claude Max Subscription** OR **Anthropic API Key**
   - If you have Claude Max and use Claude Code CLI, no API key needed
   - Otherwise, get an API key from https://console.anthropic.com
3. **Microsoft Graph Authentication** - Uses existing office-mcp tokens
4. **Cloudflare Account** - For persistent webhook URLs

## Quick Start

### 1. Install Dependencies

```bash
cd /home/hvksh/admin/transcript-webhook-agent
pip install -e .
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

Required environment variables:
- `WEBHOOK_CLIENT_STATE` - Secret for webhook validation
- `GRAPH_TOKEN_PATH` - Path to office-mcp tokens (default: /home/hvksh/admin/.office-tokens/tokens.json)

Optional (if not using Claude Code CLI credentials):
- `ANTHROPIC_API_KEY` - Your Anthropic API key (not needed with Claude Max)

### 3. Set Up Cloudflare Tunnel

```bash
./scripts/setup_tunnel.sh
```

This creates a persistent tunnel at `https://webhook.puranwater.com`

### 4. Start the Server

```bash
# Development
uvicorn src.main:app --reload --port 8000

# Production
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

### 5. Start the Tunnel

In a separate terminal:
```bash
cloudflared tunnel run transcript-webhook
```

### 6. Create Subscription

```bash
python scripts/create_subscription.py
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API information |
| `/health` | GET | Health check |
| `/status` | GET | Subscription status |
| `/webhook/transcripts` | POST | Microsoft Graph webhook |
| `/webhook/lifecycle` | POST | Subscription lifecycle events |

## Configuration

### Filtering

To only process meetings you organized:
```env
FILTER_BY_ORGANIZER=true
```

### Claude Model

Default: `claude-sonnet-4-5-20250929`
```env
CLAUDE_MODEL=claude-sonnet-4-5-20250929
```

## Testing

```bash
# Start server first
uvicorn src.main:app --reload --port 8000

# Run tests
python scripts/test_webhook.py
```

## Project Structure

```
transcript-webhook-agent/
├── src/
│   ├── main.py              # FastAPI app entry
│   ├── config/              # Settings
│   ├── webhook/             # Webhook handlers
│   ├── subscriptions/       # Subscription management
│   ├── agent/               # Claude agent logic
│   ├── tools/               # Tool implementations
│   └── graph/               # Microsoft Graph client
├── scripts/
│   ├── setup_tunnel.sh      # Cloudflare Tunnel setup
│   ├── create_subscription.py
│   └── test_webhook.py
└── .env.example
```

## Troubleshooting

### Token Errors
The app reuses office-mcp tokens. If you get authentication errors:
1. Use the office-mcp `authenticate` tool
2. Verify tokens exist at the configured `GRAPH_TOKEN_PATH`

### Webhook Not Receiving
1. Verify Cloudflare Tunnel is running
2. Check subscription status: `curl http://localhost:8000/status`
3. Verify webhook URL in subscription matches tunnel URL

### Subscription Errors
- "Subscription must be created before transcription starts" - This is normal; new transcripts will be processed
- "lifecycleNotificationUrl required" - Already configured for subscriptions > 1 hour

## License

Private - Circle H2O LLC
