# ArcNave General Harness & Per-Session Sandbox

Clean, portable, domain-neutral OpenCode V2 harness for document intelligence, PDF/OCR/tabular verification, office authoring, and data analysis, with **strict per-session sandbox isolation** so chats never share files or link into each other.

---

## Windows One-Click Setup (Sandbox + OpenCode V2 Harness + UI)

This bundle includes a complete Windows one-click installer (**Option A**) and an official Inno Setup 6 single-`.exe` installer builder (**Option C**):

1. **Unzip** this bundle anywhere on Windows (for example `C:\ArcNave-Harness\`).
2. **Double-click `Install-ArcNave-Windows.bat`** — it automatically:
   - Checks/installs **WSL2 Ubuntu** (official Microsoft Linux runtime on Windows so full **Bubblewrap per-session sandboxing** works identically to Linux).
   - Installs all OCR (Tamil + English), PDF, LibreOffice, Python packages, and **official OpenCode V2 CLI & Server** (`https://opencode.ai/v2/install`).
   - Installs all harness settings, plugins, and skills, configures your model provider (vLLM Gemma 4 or Adaption Labs), and optionally installs the official **ArcNave Desktop App**.
   - Creates a **Desktop shortcut** and **Start Menu** entry.
3. **Double-click `Start-ArcNave-UI.bat`** (or the Desktop shortcut) anytime to start the sandboxed server and open the **ArcNave Web UI** directly in Chrome/Edge (workspace folder: `Documents\ArcNave-Workspace`).
4. **Stop anytime:** double-click `Stop-ArcNave-UI.bat`.

### Build a Single `.exe` Setup File on Windows (Inno Setup 6)

To package everything into one distributable Windows `.exe` (`ArcNave-General-Harness-Setup.exe`):

1. Install free [Inno Setup 6](https://jrsoftware.org/isinfo.php) on Windows.
2. Double-click `windows\inno-setup\Build-Exe-Installer.bat` (compiles `windows\inno-setup\ArcNave-General-Harness.iss`).
3. Your single `.exe` installer will appear in `windows\inno-setup\output\ArcNave-General-Harness-Setup.exe`.

---


## Folder Structure

```text
arcnave-harness/
├── Install-ArcNave-Windows.bat                    # Windows double-click installer (WSL2 sandbox + OpenCode V2 + UI)
├── Start-ArcNave-UI.bat                  # Windows double-click launcher (opens ArcNave Web UI)
├── Stop-ArcNave-UI.bat                   # Stops the background sandboxed OpenCode server
├── README.md                              # Complete setup, settings, sandbox & verification guide
├── config/
│   ├── AGENTS.md                          # Core verification rules & response guidelines
│   ├── opencode.muse15.jsonc              # Meta Muse Glimmer 1.5 30B (GCloud / local llama-server)
│   ├── opencode.jsonc                     # Default OpenCode V2 settings (Self-hosted vLLM Gemma 4)
│   └── opencode.adaption.example.jsonc    # Alternative settings for Adaption Labs hosted API
├── plugins/
│   └── session-sandbox/
│       └── index.ts                       # Official OpenCode V2 per-session Bubblewrap isolation plugin
├── sandbox/
│   ├── install.sh                         # One-command installer into ~/.config/opencode/
│   ├── run-chat.sh                        # Per-chat fresh Bubblewrap launcher (TUI or single prompt)
│   ├── run-server.sh                      # Multi-chat OpenCode server launcher with per-session isolation
│   └── Dockerfile                         # Reproducible Ubuntu 26.04 sandbox image
├── skills/                                # 14 general open-source skills (unmodified)
│   ├── analyze/
│   ├── audit-support/
│   ├── data-visualization/
│   ├── docx/
│   ├── explore-data/
│   ├── financial-statements/
│   ├── pdf/
│   ├── pptx/
│   ├── reconciliation/
│   ├── sql-queries/
│   ├── statistical-analysis/
│   ├── validate-data/
│   ├── variance-analysis/
│   └── xlsx/
├── specs/
    ├── requirements-core.txt              # Pinned Python dependencies
    └── vllm-gemma4-serving.sh             # Official vLLM serving script for Gemma 4 31B IT
└── windows/
    ├── install-windows.ps1                # Full Windows PowerShell installer
    ├── start-ui.ps1                       # Sandboxed Web UI launcher
    ├── stop-ui.ps1                        # Clean server shutdown
    ├── wsl-bootstrap.sh                   # WSL2 Ubuntu + Bubblewrap + OpenCode V2 setup
    └── inno-setup/
        ├── ArcNave-General-Harness.iss  # Inno Setup 6 single-.exe script
        └── Build-Exe-Installer.bat        # One-click Windows .exe builder
```

---

## How Per-Session Isolation Works (Zero Cross-Session Leakage)

Previously, running multiple chats inside one OpenCode instance caused two leaks:
1. All chats shared the same working directory and `/tmp`, so extracted files (`extracted/`, `tables.db`, `pages/`) from Chat A were visible to Chat B.
2. OpenCode V2 enables built-in cross-session tools (`opencode.tool.session-search` and `opencode.tool.cross-session`) by default, allowing one chat to search, read, or message another chat.

This bundle enforces **two official OpenCode V2 isolation layers**:

1. **Cross-Session History Lock (`config/opencode.jsonc`)**
   - Disables built-in cross-session plugins (`-opencode.tool.session-search`, `-opencode.tool.cross-session`).
   - Adds defense-in-depth policy denial: `{ "action": "tool.use", "resource": "opencode_session_*", "effect": "deny" }`.
2. **Per-Session Filesystem & Temp Sandbox (`plugins/session-sandbox/index.ts` + `sandbox/`)**
   - Every chat (`sessionID`) receives its own private folders under `/tmp/opencode-sessions/<sessionID>/{work,tmp,home}`.
   - On Linux hosts with Bubblewrap (`bwrap`), every `shell` command runs in a fresh per-session mount/PID namespace (`--new-session --unshare-pid --die-with-parent`) with private `/tmp`, private `/workspace/work`, and read-only access to the input folder and skills. Other sessions' folders are invisible.
   - All file tools (`read`, `write`, `edit`, `glob`, `grep`) block any access to another session's path and route relative writes into the active session's private `work/` directory.
   - Deleting a chat automatically removes its private directory via the `session.deleted` event.
   - For single-chat CLI runs, `sandbox/run-chat.sh` wraps the entire OpenCode process (including its session database `XDG_DATA_HOME`) in a brand-new ephemeral Bubblewrap sandbox.

---

## Prerequisites

### Linux Host / VM (Recommended)
Install system packages (Ubuntu/Debian):
```bash
sudo apt-get update && sudo apt-get install -y --no-install-recommends \
  bubblewrap ca-certificates curl fonts-noto-core fonts-noto-extra \
  ghostscript libreoffice-calc libreoffice-core libreoffice-writer \
  nodejs npm pandoc poppler-utils python3 python3-pip qpdf ripgrep \
  sqlite3 tesseract-ocr tesseract-ocr-tam unzip
```

Install pinned Python dependencies:
```bash
pip3 install --break-system-packages -r specs/requirements-core.txt
```

Install OpenCode V2 CLI (`v2.5.1+`):
```bash
curl -fsSL https://opencode.ai/install | bash
```

### Or Build the Docker Image
```bash
docker build -f sandbox/Dockerfile -t opencode-general-harness .
```

---

## Step-by-Step Setup

### Step 1: Install the Harness into `~/.config/opencode/`

For **Self-Hosted vLLM (Gemma 4 31B)** (default):
```bash
bash sandbox/install.sh
```

For **Adaption Labs Hosted API**:
```bash
bash sandbox/install.sh --adaption
```

### Step 2: Configure Your Model Endpoint & API Key

**Option A — Self-Hosted vLLM (Gemma 4 31B IT):**
1. Start vLLM on your GPU machine (example for 1x 96GB GPU):
   ```bash
   export VLLM_API_KEY="$(openssl rand -hex 24)"
   bash specs/vllm-gemma4-serving.sh
   ```
   For 2x 80–96GB GPUs with full 256K context:
   ```bash
   export TP_SIZE=2 MAX_MODEL_LEN=262144
   bash specs/vllm-gemma4-serving.sh
   ```
   (Update `limit.context` in `~/.config/opencode/opencode.jsonc` from `131072` to `262144` if using 256K.)

2. Export connection variables on the OpenCode machine:
   ```bash
   export VLLM_BASE_URL="http://127.0.0.1:8000/v1"   # or your HTTPS URL
   export VLLM_API_KEY="<same-key-as-vllm>"
   ```

**Option B — Adaption Labs Hosted API:**
```bash
export ADAPTION_API_KEY="your-adaption-api-key"
```

### Step 3: Run OpenCode Safely

#### Mode 1: Isolated Single Chat (Interactive TUI or One-Shot Prompt)
Best for CLI workflows — each invocation creates a brand-new Bubblewrap sandbox + brand-new OpenCode database and cleans up on exit:
```bash
# Interactive TUI chat (input folder mounted read-only at /workspace/input and evidence/)
bash sandbox/run-chat.sh /path/to/your/documents

# Single prompt (optional --keep-work saves generated reports/charts)
bash sandbox/run-chat.sh /path/to/your/documents \
  "Verify all totals in the PDF statement" \
  --keep-work ./output_reports
```

#### Mode 2: Multi-Chat Server (Desktop App / Web UI / Multiple Concurrent Chats)
Starts one OpenCode V2 server while keeping every chat isolated via `plugins/session-sandbox`:
```bash
bash sandbox/run-server.sh /path/to/your/documents --host 127.0.0.1 --port 4096
```

Optional environment toggles for `session-sandbox`:
- `OPENCODE_SESSION_ROOT` — Base directory for per-session sandboxes (default: `/tmp/opencode-sessions`).
- `OPENCODE_SESSION_BWRAP` — `auto` (default: uses `bwrap` per session when available, falls back cleanly if nested) or `0` (directory isolation only).

---

## Settings Reference (`config/opencode.jsonc`)

| Setting | Value | Purpose |
| --- | --- | --- |
| `model` | `vllm-gemma/gemma-4-31b-it#think` | Gemma 4 31B with thinking enabled (`#fast` disables thinking) |
| `plugins` | `-opencode.tool.session-search`, `-opencode.tool.cross-session` | Removes built-in cross-session search/read/prompt tools |
| `policies` | `tool.use` deny `opencode_session_*`, `execute:*`, `websearch:*`, `webfetch:*`, `browser:*` | Enforces offline + zero cross-session access |
| `compatibility.requireReasoning` | `true` (with `reasoningField` unset on vLLM) | Preserves Gemma 4 reasoning across turns; auto-detects `"reasoning"` vs `"reasoning_content"` |
| `body` | `temperature: 1.0`, `top_p: 0.95`, `top_k: 64` | Official Google Gemma 4 recommended sampling |
| `compaction` | `auto: true`, `keep.tokens: 15000`, `buffer: 15%` | Prevents context overflow in long multi-turn chats |
| `media.image` | `auto_resize: true`, `max_width/height: 2000` (1568 on Adaption) | Crisp scanned PDF page inspection within token limits |

---

## Verifying Per-Session Isolation

1. Start two separate chats (either two `run-chat.sh` invocations or two sessions on `run-server.sh`).
2. In **Chat 1**, ask OpenCode to create `secret_a.txt` in its workspace and `/tmp/secret_tmp_a.txt`.
3. In **Chat 2**, ask OpenCode to list files in its workspace, check `/tmp`, and check whether it can read Chat 1's history or files.
4. Expected result:
   - Chat 2 sees an empty workspace and empty `/tmp` (no `secret_a.txt`, no `secret_tmp_a.txt`).
   - Direct path access to Chat 1's `/tmp/opencode-sessions/<chat1-id>/` is rejected by `session-sandbox`.
   - Cross-session history tools are unavailable and denied by policy.

---

## Official References

- OpenCode V2 Configuration & Policies: https://opencode.ai/docs/configure/config/
- OpenCode V2 Server Plugins: https://opencode.ai/docs/build/plugins/server/
- vLLM Gemma 4 Serving Guide: https://docs.vllm.ai/projects/recipes/en/latest/Google/Gemma4.html
