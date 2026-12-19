#!/usr/bin/env bash
# One-Time GCloud VM Bootstrapper for ArcNave (https://arcnave.in)
# Tested for Ubuntu 24.04/26.04 on GCloud GPU VM (arcnave-gpu).
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ARCNAAVE_USER="${SUDO_USER:-$USER}"
ARCNAAVE_HOME="$(eval echo "~$ARCNAAVE_USER")"

echo "================================================================="
echo "  ArcNave GCloud Production Setup (https://arcnave.in)"
echo "================================================================="

echo "[1/7] Installing system packages (Bubblewrap, OCR, PDF, LibreOffice, Caddy prerequisites)..."
sudo apt-get update -qq
sudo apt-get install -y --no-install-recommends \
  bubblewrap ca-certificates curl debian-keyring debian-archive-keyring apt-transport-https \
  fonts-noto-core fonts-noto-extra ghostscript git gnupg \
  libcairo2 libgl1 libglib2.0-0 libpango-1.0-0 libpangocairo-1.0-0 \
  libreoffice-calc libreoffice-core libreoffice-writer \
  pandoc poppler-utils python3 python3-pip python3-venv \
  qpdf ripgrep sqlite3 tesseract-ocr tesseract-ocr-tam unzip

echo "[2/7] Installing Caddy (automatic Let's Encrypt HTTPS for arcnave.in)..."
if ! command -v caddy >/dev/null 2>&1; then
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list >/dev/null
  sudo apt-get update -qq && sudo apt-get install -y caddy
fi

echo "[3/7] Installing Node.js 20 + PowerShell (pwsh) + Rust 1.99.1 + wasm-bindgen-cli 0.2.129..."
if ! command -v node >/dev/null 2>&1; then
  curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
  sudo apt-get install -y nodejs
fi
if ! command -v pwsh >/dev/null 2>&1; then
  source /etc/os-release
  curl -fsSL "https://packages.microsoft.com/config/ubuntu/${VERSION_ID}/packages-microsoft-prod.deb" -o /tmp/packages-microsoft-prod.deb
  sudo dpkg -i /tmp/packages-microsoft-prod.deb && rm -f /tmp/packages-microsoft-prod.deb
  sudo apt-get update -qq && sudo apt-get install -y powershell
fi
if ! command -v rustup >/dev/null 2>&1; then
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain 1.99.1
fi
export PATH="$HOME/.cargo/bin:$PATH"
rustup toolchain install 1.99.1 --component clippy --component rustfmt
rustup target add wasm32-unknown-unknown --toolchain 1.99.1
if ! wasm-bindgen --version 2>/dev/null | grep -q "0.2.129"; then
  cargo +1.99.1 install wasm-bindgen-cli --version 0.2.129 --locked
fi

echo "[4/7] Installing Python document/OCR packages..."
pip3 install --user --break-system-packages -r "$REPO_DIR/harness/specs/requirements-core.txt" \
  || pip3 install --user -r "$REPO_DIR/harness/specs/requirements-core.txt"

echo "[5/7] Installing OpenCode v2.6.4 runtime + ArcNave General Harness (Muse 1.5)..."
bash "$REPO_DIR/harness/sandbox/install.sh" --muse15

echo "[6/7] Preparing /etc/arcnave, /opt/arcnave, and /var/www/arcnave..."
sudo mkdir -p /etc/arcnave /opt/arcnave/workspace /opt/arcnave/models /var/www/arcnave
sudo chown -R "$ARCNAAVE_USER:$ARCNAAVE_USER" /opt/arcnave /var/www/arcnave
if [[ ! -f /etc/arcnave/arcnave.env ]]; then
  sudo cp "$REPO_DIR/deploy/gcloud/.env.example" /etc/arcnave/arcnave.env
  sudo chown "$ARCNAAVE_USER:$ARCNAAVE_USER" /etc/arcnave/arcnave.env
  chmod 600 /etc/arcnave/arcnave.env
  echo "  -> Created /etc/arcnave/arcnave.env (EDIT OPENCODE_SERVER_PASSWORD before starting!)"
fi
sudo cp "$REPO_DIR/deploy/gcloud/Caddyfile" /etc/caddy/Caddyfile

echo "[7/7] Installing systemd services (arcnave-llama, arcnave-server, arcnave-sync.timer)..."
for unit in arcnave-llama.service arcnave-server.service arcnave-sync.service arcnave-sync.timer; do
  sed \
    -e "s|__ARCNAAVE_USER__|$ARCNAAVE_USER|g" \
    -e "s|__ARCNAAVE_HOME__|$ARCNAAVE_HOME|g" \
    -e "s|__ARCNAAVE_REPO__|$REPO_DIR|g" \
    "$REPO_DIR/deploy/gcloud/systemd/$unit" | sudo tee "/etc/systemd/system/$unit" >/dev/null
done
sudo systemctl daemon-reload

chmod +x "$REPO_DIR/deploy/gcloud/"*.sh

echo ""
echo "[DONE] Next steps:"
echo "  1. Edit /etc/arcnave/arcnave.env and set a strong OPENCODE_SERVER_PASSWORD"
echo "  2. Point DNS A record for arcnave.in to this VM's external IP (open TCP 80 & 443 only)"
echo "  3. Build Web UI:  bash $REPO_DIR/deploy/gcloud/build-web.sh"
echo "  4. Enable services:"
echo "       sudo systemctl enable --now arcnave-llama arcnave-server arcnave-sync.timer caddy"
echo "  5. Open https://arcnave.in"
