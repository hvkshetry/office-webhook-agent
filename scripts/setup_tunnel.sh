#!/bin/bash
# Cloudflare Tunnel Setup Script for Office Webhook Agent
# This creates a persistent tunnel with a custom subdomain

set -e

# Configuration - customize these for your setup
TUNNEL_NAME="${TUNNEL_NAME:-office-webhook}"
SUBDOMAIN="${TUNNEL_SUBDOMAIN:-webhook}"
DOMAIN="${TUNNEL_DOMAIN:-example.com}"
LOCAL_PORT="${WEBHOOK_PORT:-8000}"

echo "Office Webhook Agent - Cloudflare Tunnel Setup"
echo "==============================================="
echo ""
echo "Configuration:"
echo "  Tunnel Name: $TUNNEL_NAME"
echo "  Subdomain:   $SUBDOMAIN.$DOMAIN"
echo "  Local Port:  $LOCAL_PORT"
echo ""

# Check if cloudflared is installed
if ! command -v cloudflared &> /dev/null; then
    echo "cloudflared not found. Installing..."

    # Detect OS and install
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        curl -L https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -o cloudflared
        chmod +x cloudflared
        sudo mv cloudflared /usr/local/bin/
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        brew install cloudflare/cloudflare/cloudflared
    else
        echo "Please install cloudflared manually: https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/install-and-setup/installation/"
        exit 1
    fi
fi

echo "cloudflared version: $(cloudflared --version)"
echo ""

# Check if already logged in
if [ ! -f ~/.cloudflared/cert.pem ]; then
    echo "Step 1: Authenticate with Cloudflare"
    echo "This will open a browser window for authentication..."
    cloudflared tunnel login
else
    echo "Step 1: Already authenticated with Cloudflare ✓"
fi

echo ""

# Check if tunnel exists
if cloudflared tunnel list | grep -q "$TUNNEL_NAME"; then
    echo "Step 2: Tunnel '$TUNNEL_NAME' already exists ✓"
else
    echo "Step 2: Creating tunnel '$TUNNEL_NAME'..."
    cloudflared tunnel create "$TUNNEL_NAME"
fi

echo ""

# Get tunnel ID
TUNNEL_ID=$(cloudflared tunnel list | grep "$TUNNEL_NAME" | awk '{print $1}')
echo "Tunnel ID: $TUNNEL_ID"
echo ""

# Create DNS record
echo "Step 3: Setting up DNS routing..."
echo "Creating CNAME: $SUBDOMAIN.$DOMAIN -> $TUNNEL_ID.cfargotunnel.com"
cloudflared tunnel route dns "$TUNNEL_NAME" "$SUBDOMAIN.$DOMAIN" 2>/dev/null || echo "DNS route may already exist"

echo ""

# Create config file
CONFIG_FILE="$HOME/.cloudflared/config-$TUNNEL_NAME.yml"
echo "Step 4: Creating tunnel configuration..."
cat > "$CONFIG_FILE" << EOF
tunnel: $TUNNEL_ID
credentials-file: $HOME/.cloudflared/$TUNNEL_ID.json

ingress:
  - hostname: $SUBDOMAIN.$DOMAIN
    service: http://localhost:$LOCAL_PORT
  - service: http_status:404
EOF

echo "Configuration saved to: $CONFIG_FILE"
echo ""

echo "==============================================="
echo "Setup Complete!"
echo "==============================================="
echo ""
echo "Your webhook URL will be: https://$SUBDOMAIN.$DOMAIN/webhook/transcripts"
echo ""
echo "To start the tunnel, run:"
echo "  cloudflared tunnel --config $CONFIG_FILE run"
echo ""
echo "Or use the quick command:"
echo "  cloudflared tunnel run --url http://localhost:$LOCAL_PORT $TUNNEL_NAME"
echo ""
echo "For production, consider running as a service:"
echo "  sudo cloudflared service install --config $CONFIG_FILE"
echo ""
