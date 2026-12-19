# ArcNave General Harness & Per-Session Sandbox

Clean, portable **ArcNave** harness for document intelligence, PDF/OCR/tabular verification, office authoring, and data analysis, with **strict per-session sandbox isolation** so chats never share files or access each other's history.

---

## Windows One-Click Setup (Sandbox + ArcNave Harness + UI)

1. **Unzip** this bundle anywhere on Windows (for example `C:\ArcNave-Harness\`).
2. **Double-click `Install-ArcNave-Windows.bat`** — automatically sets up WSL2 Ubuntu, Bubblewrap per-session sandboxing, OCR (Tamil + English), PDF/LibreOffice/Python libraries, the ArcNave runtime engine, all 14 skills, and Desktop / Start Menu shortcuts.
3. **Double-click `Start-ArcNave-UI.bat`** anytime to launch the sandboxed ArcNave server and open the **ArcNave Web UI** (workspace folder: `Documents\ArcNave-Workspace`).
4. **Stop anytime:** double-click `Stop-ArcNave-UI.bat`.

### Build a Single `.exe` Installer on Windows (Inno Setup 6)

1. Install [Inno Setup 6](https://jrsoftware.org/isinfo.php) on Windows.
2. Double-click `windows\inno-setup\Build-Exe-Installer.bat`.
3. Output installer: `windows\inno-setup\output\ArcNave-General-Harness-Setup.exe`.

---

## Folder Structure

```text
harness/
├── Install-ArcNave-Windows.bat            # Windows double-click installer
├── Start-ArcNave-UI.bat                   # Windows double-click launcher
├── Stop-ArcNave-UI.bat                    # Stops the background sandboxed ArcNave server
├── README.md                              # Setup, sandbox & verification guide
├── config/
│   ├── AGENTS.md                          # Core verification rules & response guidelines
│   ├── opencode.muse15.jsonc              # Meta Muse Glimmer 1.5 30B config (GCloud / local GPU)
│   ├── opencode.jsonc                     # Self-hosted vLLM Gemma 4 config
│   └── opencode.adaption.example.jsonc    # Alternative hosted API config
├── plugins/
│   └── session-sandbox/
│       └── index.ts                       # Per-session Bubblewrap isolation & <=15p visual PDF auto-attach
├── sandbox/
│   ├── install.sh                         # One-command installer (--muse15 | --vllm | --adaption)
│   ├── run-chat.sh                        # Per-chat fresh Bubblewrap launcher
│   ├── run-server.sh                      # Multi-chat ArcNave server launcher with per-session isolation
│   └── Dockerfile                         # Reproducible Ubuntu sandbox image
├── skills/                                # 14 general document/data skills
├── specs/
│   ├── requirements-core.txt              # Pinned Python OCR/PDF/data dependencies
│   └── vllm-gemma4-serving.sh             # Local GPU model server reference script
└── windows/                               # Windows PowerShell & Inno Setup scripts
```

---

## Per-Session Sandbox Isolation

Every chat session is isolated by two layers:
1. **Cross-Session History Lock:** Built-in cross-session search/read/prompt tools are disabled by policy so Chat B can never inspect Chat A.
2. **Per-Session Filesystem & Bubblewrap Sandbox (`plugins/session-sandbox`):** Every chat receives its own private `/tmp/opencode-sessions/<sessionID>/{work,tmp,home}` directory wrapped in Bubblewrap (`bwrap`).

---

## Quick Linux / WSL2 Usage

```bash
# Install ArcNave Harness (Muse Glimmer 1.5 profile)
bash sandbox/install.sh --muse15

# Single isolated CLI chat
bash sandbox/run-chat.sh /path/to/files "Summarize this PDF"

# Multi-chat sandboxed server (for ArcNave Web UI or Desktop App)
bash sandbox/run-server.sh /path/to/workspace --host 127.0.0.1 --port 4096
```

---

## License & Attribution

ArcNave incorporates MIT-licensed open-source runtime components from OpenCode (Copyright © 2026 Anomaly). See the repository root `LICENSE` file.
