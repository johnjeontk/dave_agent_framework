#!/bin/bash
# ═══════════════════════════════════════════════════════════
#  Dave Agent — AWS EC2 Ubuntu One-Click Install
# ═══════════════════════════════════════════════════════════
#
#  git clone https://github.com/johnjeontk/my-agent-framework.git
#  cd my-agent-framework && chmod +x deploy.sh && ./deploy.sh
#
#  Supports: Ubuntu 22.04 / 24.04 LTS
# ═══════════════════════════════════════════════════════════

set -e

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

step() { echo -e "\n${BLUE}▶ $1${NC}"; }
ok()   { echo -e "  ${GREEN}✅ $1${NC}"; }
warn() { echo -e "  ${YELLOW}⚠️  $1${NC}"; }

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║                                                      ║"
echo "║   🤖 Dave Agent — One-Click Install            ║"
echo "║   GitHub → EC2 Ubuntu → Ready to run!                ║"
echo "║                                                      ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

# ── 1. System packages ─────────────────────────────
step "[1/6] Installing system packages..."
sudo apt-get update -y -qq
sudo apt-get install -y -qq python3 python3-pip python3-venv git curl
ok "$(python3 --version 2>&1)"

# ── 2. Virtual environment ─────────────────────────
step "[2/6] Creating Python virtual environment..."
[ ! -d "venv" ] && python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip -q
ok "venv: $(which python)"

# ── 3. Python packages ─────────────────────────────
step "[3/6] Installing Python packages..."
pip install -r requirements.txt -q
ok "Packages installed"

# ── 4. Directories ─────────────────────────────────
step "[4/6] Creating work directories..."
mkdir -p workspace/reports workspace/data logs memory/storage task_queue/storage
ok "Directories ready"

# ── 5. API key ─────────────────────────────────────
step "[5/6] Configuring API key..."

SKIP=false

if [ -n "$AGENT_API_KEY" ]; then
    API_KEY="$AGENT_API_KEY"
    PROVIDER="${AGENT_PROVIDER:-anthropic}"
    MODEL="${AGENT_MODEL:-claude-sonnet-4-20250514}"
    ok "API key found in environment variable"
elif [ -f "config/settings.yaml" ]; then
    EXISTING=$(grep "api_key" config/settings.yaml | head -1 | awk '{print $2}' | tr -d '"')
    if [ "$EXISTING" != "YOUR_API_KEY_HERE" ] && [ -n "$EXISTING" ]; then
        ok "Existing API key found — keeping it"
        SKIP=true
    fi
fi

if [ "$SKIP" != "true" ] && [ -z "$API_KEY" ]; then
    echo ""
    echo "  ┌────────────────────────────────────────┐"
    echo "  │  Select your LLM provider              │"
    echo "  │                                        │"
    echo "  │  1) Anthropic (Claude) ← recommended   │"
    echo "  │  2) OpenAI (GPT)                       │"
    echo "  └────────────────────────────────────────┘"
    echo ""
    read -p "  Choice (1 or 2, default=1): " choice
    choice=${choice:-1}

    if [ "$choice" = "2" ]; then
        PROVIDER="openai"; MODEL="gpt-4o"
        read -p "  OpenAI API Key: " API_KEY
    else
        PROVIDER="anthropic"; MODEL="claude-sonnet-4-20250514"
        read -p "  Anthropic API Key: " API_KEY
    fi
fi

if [ "$SKIP" != "true" ]; then
    cat > config/settings.yaml << YAML
llm:
  provider: "$PROVIDER"
  api_key: "$API_KEY"
  model: "$MODEL"

workspace:
  base_dir: "./workspace"
  reports_dir: "./workspace/reports"
  data_dir: "./workspace/data"

agents:
  researcher:
    enabled: true
    description: "Web search and information gathering"
    max_search_results: 10
  writer:
    enabled: true
    description: "Document writing"
    default_language: "en"
  reviewer:
    enabled: true
    description: "Document review and quality control"

task_queue:
  max_concurrent_tasks: 3
  check_interval_seconds: 5

logging:
  level: "INFO"
  file: "./logs/agent.log"
YAML
    ok "Config saved: $PROVIDER / $MODEL"
fi

# ── 6. systemd service ────────────────────────────
step "[6/6] Registering system service..."

sudo tee /etc/systemd/system/daveagent.service > /dev/null << SERVICE
[Unit]
Description=Dave Agent
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$PROJECT_DIR
Environment=PATH=$PROJECT_DIR/venv/bin:/usr/bin:/bin
ExecStart=$PROJECT_DIR/venv/bin/python -m gateway.server
Restart=on-failure
RestartSec=10
StandardOutput=append:$PROJECT_DIR/logs/service.log
StandardError=append:$PROJECT_DIR/logs/service_error.log

[Install]
WantedBy=multi-user.target
SERVICE

sudo systemctl daemon-reload
sudo systemctl enable daveagent -q 2>/dev/null
ok "Service registered"

# ── Done ───────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║   🎉 Installation Complete!                          ║"
echo "╠══════════════════════════════════════════════════════╣"
echo "║                                                      ║"
echo "║   🌐 Web Dashboard (recommended):                    ║"
echo "║     source venv/bin/activate                         ║"
echo "║     python web_server.py                             ║"
echo "║     → Open http://<YOUR_EC2_IP>:8080 in browser      ║"
echo "║                                                      ║"
echo "║   ⌨️  CLI mode:                                       ║"
echo "║     source venv/bin/activate                         ║"
echo "║     python -m gateway.server                         ║"
echo "║                                                      ║"
echo "║   🧪 Demo (no API key needed):                       ║"
echo "║     source venv/bin/activate && python demo.py       ║"
echo "║                                                      ║"
echo "║   ⚠️  IMPORTANT: Open port 8080 in your EC2          ║"
echo "║      Security Group for web access!                  ║"
echo "║                                                      ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""

echo "How do you want to run it?"
echo "  1) Web Dashboard (browser) ← recommended"
echo "  2) CLI mode (terminal)"
echo "  3) Don't start now"
echo ""
read -p "Choice (1/2/3, default=1): " run_mode
run_mode=${run_mode:-1}

if [ "$run_mode" = "1" ]; then
    echo -e "\n🌐 Starting web dashboard on port 8080...\n"
    python web_server.py
elif [ "$run_mode" = "2" ]; then
    echo -e "\n⌨️  Starting CLI mode...\n"
    python -m gateway.server
fi
