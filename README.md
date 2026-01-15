# Office Webhook Agent

**Autocomplete for Office Work** — Just like GitHub Copilot transformed coding, this agent transforms knowledge work.

```
┌─────────────────────────────────────────────────────────────────────────┐
│  SWE + IDE Autocomplete          │  Office Worker + Webhook Agent      │
├──────────────────────────────────┼──────────────────────────────────────┤
│  Type code → suggestions appear  │  Meeting ends → minutes drafted     │
│  Commit → CI runs tests          │  Email arrives → response drafted   │
│  PR opened → linter checks       │  Calendar event → briefing prepared │
│  Review & approve suggestions    │  Review & approve drafts            │
└─────────────────────────────────────────────────────────────────────────┘
```

The human shifts from **doing** to **reviewing**. Same productivity pattern that made Copilot transformative for developers — now for everyone else.

## How It Works

```
Microsoft 365 Event  →  Webhook  →  Claude Agent  →  Completed Work
     (trigger)          (catch)      (execute)        (review)
```

1. **Something happens** in Microsoft 365 (meeting ends, email arrives, event approaches)
2. **Webhook fires** to this agent
3. **Claude executes** your custom workflow (slash command)
4. **You review** the completed work (meeting minutes, draft email, briefing)

## The DRY Architecture

Workflows are defined as **slash commands** in your Claude Code project — not hardcoded in Python:

```
your-claude-project/
├── .mcp.json                    # MCP servers (office-mcp, etc.)
├── CLAUDE.md                    # System context
└── .claude/commands/
    ├── meetingminutes.md        # "Meeting ends" workflow
    ├── email_responder.md       # "Email arrives" workflow
    └── brief.md                 # "Event approaching" workflow
```

**Edit a slash command → Changes apply on next webhook.** No code deployment.

This agent is just the webhook receiver and router. All the intelligence lives in your Claude Code project, which you can iterate on interactively.

## Supported Workflows

| Trigger | Slash Command | Output |
|---------|---------------|--------|
| Teams transcript ready | `/meetingminutes` | Email to attendees + Planner tasks |
| Email received | `/email_responder` | Draft response (not sent) |
| Calendar event soon | `/brief` | Briefing with context |

Add more by creating new slash commands and webhook subscriptions.

## Prerequisites

- **Python 3.11+**
- **Claude Max subscription** with Claude Code CLI authenticated
- **Microsoft 365** account with appropriate permissions
- **Azure AD App Registration** with Graph API permissions
- **office-mcp** for Microsoft 365 integration
- **Cloudflare Tunnel** (or similar) for public webhook URL

## Quick Start

### 1. Clone and Install

```bash
git clone https://github.com/your-username/office-webhook-agent.git
cd office-webhook-agent
python3 -m venv venv
source venv/bin/activate
pip install -e .
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env with your settings
```

Key settings:
- `CLAUDE_PROJECT_DIR` — Your Claude Code project with MCP servers and slash commands
- `WEBHOOK_URL` — Public URL for Microsoft Graph to send notifications
- `GRAPH_CLIENT_ID` / `GRAPH_CLIENT_SECRET` — Azure AD app credentials
- `USER_ID` — Your Microsoft 365 user ID

### 3. Set Up Webhook URL

```bash
# Configure your domain
export TUNNEL_DOMAIN=your-domain.com
export TUNNEL_SUBDOMAIN=webhook

./scripts/setup_tunnel.sh
```

### 4. Start the Agent

```bash
# Terminal 1: Start the webhook server
./start.sh

# Terminal 2: Start the tunnel
cloudflared tunnel run office-webhook

# Terminal 3: Create the subscription
python scripts/create_subscription.py
```

### 5. Test It

Schedule a Teams meeting with transcription enabled. When the meeting ends, the agent will:
1. Receive the transcript webhook
2. Execute your `/meetingminutes` slash command
3. Send meeting minutes to all attendees
4. Create Planner tasks for action items

You just review and approve.

## Production Deployment

### Systemd Service

```bash
# Copy and customize the service file
sudo cp office-webhook-agent.service.example /etc/systemd/system/office-webhook-agent.service
sudo nano /etc/systemd/system/office-webhook-agent.service  # Edit paths

# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable office-webhook-agent
sudo systemctl start office-webhook-agent
```

### Auto-Renewal

The agent automatically renews Microsoft Graph subscriptions before they expire (configurable buffer in `.env`).

## Adding New Workflows

1. **Create a slash command** in your Claude Code project:
   ```markdown
   <!-- .claude/commands/my_workflow.md -->
   ---
   description: "My custom workflow"
   ---

   Instructions for Claude to execute when triggered...
   ```

2. **Add subscription** in `src/subscriptions/manager.py` for the new resource type

3. **Add handler** in `src/webhook/handler.py` to route to your slash command

4. **Restart** the agent — that's it!

## Project Structure

```
office-webhook-agent/
├── src/
│   ├── main.py                 # FastAPI application
│   ├── config/settings.py      # Environment configuration
│   ├── webhook/handler.py      # Webhook routing
│   ├── agent/
│   │   ├── meeting_minutes.py  # Claude Code SDK executor
│   │   └── system_prompt.py    # Webhook → slash command routing
│   ├── subscriptions/          # Graph API subscription management
│   └── graph/                  # Authentication and API client
├── scripts/
│   ├── setup_tunnel.sh         # Cloudflare Tunnel setup
│   └── create_subscription.py  # Subscription management
├── .env.example                # Configuration template
└── office-webhook-agent.service.example  # Systemd template
```

## Security Considerations

- **bypassPermissions mode**: The agent runs with elevated permissions to execute workflows autonomously. Ensure your Claude Code project and slash commands are trusted.
- **Webhook validation**: Consider implementing `clientState` validation in production.
- **Token storage**: Graph API tokens are stored locally; ensure appropriate file permissions.

## Troubleshooting

### Webhook Not Receiving
1. Verify tunnel is running: `curl https://your-webhook-url/health`
2. Check subscription: `curl http://localhost:8000/status`
3. Review logs: `journalctl -u office-webhook-agent -f`

### Authentication Errors
1. Re-authenticate office-mcp
2. Check token file exists at `GRAPH_TOKEN_PATH`
3. Verify Azure AD app permissions

### Slash Command Not Found
1. Verify `CLAUDE_PROJECT_DIR` points to correct directory
2. Check slash command exists in `.claude/commands/`
3. Test command manually in Claude Code CLI

## License

MIT

---

*Built with [Claude Code SDK](https://github.com/anthropics/claude-code) and [office-mcp](https://github.com/your-username/office-mcp)*
