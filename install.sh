#!/bin/bash
# ═══════════════════════════════════════════════════════
#  One-liner install — paste this in your EC2 terminal:
#
#  curl -fsSL https://raw.githubusercontent.com/johnjeontk/my-agent-framework/main/install.sh | bash
# ═══════════════════════════════════════════════════════

set -e
GITHUB_REPO="johnjeontk/my-agent-framework"

echo ""
echo "🤖 Installing Dave Agent..."
echo ""

sudo apt-get update -y -qq
sudo apt-get install -y -qq git

cd "$HOME"
if [ -d "my-agent-framework" ]; then
    echo "📂 Existing project found — updating..."
    cd my-agent-framework
    git pull origin main 2>/dev/null || git pull origin master 2>/dev/null || true
else
    echo "📥 Cloning from GitHub..."
    git clone "https://github.com/$GITHUB_REPO.git"
    cd my-agent-framework
fi

chmod +x deploy.sh
./deploy.sh
