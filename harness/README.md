<p align="center">
  <picture>
    <source srcset="../.github/assets/logo-dark.png" media="(prefers-color-scheme: dark)">
    <source srcset="../.github/assets/logo-light.png" media="(prefers-color-scheme: light)">
    <img src="../.github/assets/logo-light.png" alt="arcnave — arc harness" width="380">
  </picture>
</p>

# arc harness 1.0.0 & Per-Session Sandbox

Clean, portable **arc harness 1.0.0** (part of **arcnave**) for terminal engineering, document intelligence, PDF/OCR/tabular verification, office authoring, and data analysis, with **strict per-session sandbox isolation** so chats never share files or access each other's history.

## FrontierHarness Arena Lite Benchmark (`GLM-5.3-Flash`)

Evaluated on `frontier-harness-eval-lite@v1.0.0` (25 tasks × 4 attempts = 100 trials, effort `max`, `131,072` max output tokens):

| Harness | Pass Rate (100 trials) | Timeout Rate | Prompt Cache Hit | Cost / Pass | Avg Duration |
| --- | :---: | :---: | :---: | :---: | :---: |
| Hermes Agent (`0.22.5`) | 81.0% (81/100) | 9% | 66.3% | $0.101 | 1136s |
| Alma (`0.4.212`) | 80.0% (80/100) | 12% | 69.4% | $0.092 | 1022s |
| **arc harness (`1.0.0`)** | **77.0% (77/100)** | **10%** | **91.1%** | **$0.025** | **299s** |
| ZCode (`0.17.0`) | 77.0% (77/100) | 10% | 69.9% | $0.085 | 959s |
| Codex CLI (`0.164.0`) | 76.0% (76/100) | 10% | 67.0% | $0.073 | 1188s |
| OpenCode v1 (`1.19.4`) | 75.0% (75/100) | 14% | 80.3% | $0.096 | 1036s |
| Claude Code (`2.1.308`) | 74.0% (74/100) | 22% | 73.7% | $0.106 | 1302s |
| Pi (`1.4.0`) | 73.0% (73/100) | 19% | 82.0% | $0.079 | 1078s |
| OpenCode v2 (`2.2.7`) | 73.0% (73/100) | 16% | 86.2% | $0.052 | 948s |

- **Public Harbor Hub Job:** [`hub.harborframework.com/jobs/41146a3d-c9c5-47ff-813a-9b8d99f451f6`](https://hub.harborframework.com/jobs/41146a3d-c9c5-47ff-813a-9b8d99f451f6)
- **Pass@2 / Pass@4:** **86.7% / 92.0%** (23 / 25 tasks solved at least once; 15 / 25 at `4/4`; `78/100` verifier, `77/100` Arena-verified adjusted; total cost `$1.95`).
- **Speed & Cost:** Lowest cost per pass and fastest average completion time across all 23 core public harnesses on [FrontierHarness Arena Lite](https://arena.frontierharness.org/). See the root [`README.md`](../README.md#benchmarks) for full details.

---

## Windows One-Click Setup (Sandbox + ArcNave Harness + UI)

1. **Unzip** this bundle anywhere on Windows (for example `C:\ArcNave-Harness\`).
2. **Double-click `Install-ArcNave-Windows.bat`** — automatically sets up WSL2 Ubuntu, Bubblewrap per-session sandboxing, OCR (Tamil + English), PDF/LibreOffice/Python libraries, the ArcNave runtime engine, all 14 skills, and Desktop / Start Menu shortcuts.
3. **Double-click `Start-ArcNave-UI.bat`** anytime to launch the sandboxed ArcNave server and open the **ArcNave Web UI** (workspace folder: `Documents\ArcNave-Workspace`).
4. **Stop anytime:** double-click `Stop-ArcNave-UI.bat`.

### Windows installer with the native desktop app

The single-file Windows installer (desktop UI + this harness + ArcSand) is built from the repository root with `deploy\windows\Build-ArcNave-Desktop.bat`; see `deploy/windows/README.txt`. When `ArcNave.exe` is installed next to this harness, `Start-ArcNave-UI.bat` opens the native app and only falls back to the browser when it is absent.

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
│       └── arcsand.ts                     # ArcSand HTTP backend (Windows/macOS: commands run in a container)
├── sandbox/
│   ├── install.sh                         # One-command installer (--muse15 | --vllm | --adaption)
│   ├── install-opencode.sh                # Version-pinned, SHA-256 verified runtime CLI installer
│   ├── opencode-cli.sha256                # Pinned digests of the runtime CLI release assets
│   ├── run-chat.sh                        # Per-chat fresh Bubblewrap launcher
│   ├── run-server.sh                      # Multi-chat ArcNave server launcher with per-session isolation
│   └── Dockerfile                         # Reproducible Ubuntu sandbox image
├── skills/                                # 14 general document/data skills
├── specs/
│   ├── requirements-core.txt              # Pinned Python OCR/PDF/data dependencies
│   └── vllm-gemma4-serving.sh             # Local GPU model server reference script
├── tests/
│   └── arcsand-backend/                   # End-to-end test of the ArcSand backend (real CLI + real ArcSand)
└── windows/                               # Windows PowerShell scripts (WSL2 setup, start/stop)
```

---

## Per-Session Sandbox Isolation

Every chat session is isolated by two layers:
1. **Cross-Session History Lock:** Built-in cross-session search/read/prompt tools are disabled by policy so Chat B can never inspect Chat A.
2. **Per-Session Filesystem & Bubblewrap Sandbox (`plugins/session-sandbox`):** Every chat receives its own private `/tmp/opencode-sessions/<sessionID>/{work,tmp,home}` directory wrapped in Bubblewrap (`bwrap`).

---

## Sandbox backends (who runs the assistant's shell commands)

`plugins/session-sandbox` picks one backend per command, in this order:

| # | Backend | When it is used | Where the command runs |
|---|---|---|---|
| 1 | **Bubblewrap** (`bwrap`) | Linux / WSL2 with Bubblewrap installed (`OPENCODE_SESSION_BWRAP=auto`, the default) | On the host, inside a per-session Bubblewrap namespace. Unchanged from earlier releases and always preferred when available. |
| 2 | **ArcSand** (HTTP, `arcsand.ts`) | `ARCSAND_URL` is set, or the host is Windows/macOS and `http://127.0.0.1:8085/healthz` answers | Inside an ArcSand sandbox (a Docker container on Windows/macOS). The host only starts a small client that forwards the request; the command text never reaches a host shell. |
| 3 | Legacy per-session folders | No Bubblewrap and no ArcSand | On the host, with a private working folder but **no isolation**. A warning is printed once. |

The ArcNave desktop app sets `ARCSAND_URL=http://127.0.0.1:8085` automatically when it is installed with its `sandbox\` folder (see `deploy/windows/README.txt`), so on Windows and macOS backend 2 is the default.

**Fail-closed:** when `ARCSAND_URL` is set and ArcSand cannot be reached (not installed, stopped, wrong token), the command is refused with exit code 125 and the message `The command was not run on the host`. It is never run unsandboxed. Opt out explicitly with `ARCSAND_ALLOW_HOST_FALLBACK=1`. Without `ARCSAND_URL`, set `ARCSAND_REQUIRED=1` to refuse commands instead of using backend 3.

### How files move with the ArcSand backend

| Inside the sandbox | On the host | Direction |
|---|---|---|
| `/workspace/work` (working directory) | `<session root>/<session>/work` | both ways, before and after every command |
| `/tmp` | `<session root>/<session>/tmp` | both ways |
| `/workspace/input` (`$SESSION_INPUT_DIR`) | the project folder the chat was opened in | host to sandbox only; the project folder is never modified |
| `/home/user/.config/opencode/skills` | the harness `skills/` folder | host to sandbox only |

The read/write/edit tools accept the sandbox paths above and are redirected to the matching host files, so the assistant sees one consistent file tree.

### ArcSand settings

| Variable | Default | Meaning |
|---|---|---|
| `ARCSAND_URL` | unset (desktop bundle: `http://127.0.0.1:8085`) | ArcSand address. Setting it makes ArcSand mandatory (fail-closed). |
| `ARCSAND_API_TOKEN` | read from the ArcSand `.env` | Bearer token. Looked up in `ARCSAND_ENV_FILE`, `~/Library/Application Support/<Product>/sandbox/.env` (macOS), `<harness>/../sandbox/.env` and `%LOCALAPPDATA%\Programs\<Product>\sandbox\.env` (Windows). |
| `ARCSAND_TEMPLATE` | `arcsand-general:latest` | Sandbox template image; must be one ArcSand has loaded. |
| `ARCSAND_REQUIRED` | `0` | `1`: refuse commands when no sandbox backend is available. |
| `ARCSAND_ALLOW_HOST_FALLBACK` | `0` | `1`: allow unsandboxed host execution when `ARCSAND_URL` is set but unreachable. |
| `ARCSAND_COMMAND_TIMEOUT_SECS` | `3600` | Upper bound for one command. |
| `ARCSAND_SYNC_MAX_FILE_MB` / `ARCSAND_SYNC_MAX_TOTAL_MB` / `ARCSAND_SYNC_MAX_FILES` | `256` / `2048` / `20000` | Copy limits per direction. Larger files are skipped and named in a note on stderr. |
| `OPENCODE_SESSION_BWRAP` | `auto` | `0` disables Bubblewrap (forces backend 2 or 3 on Linux). |

### Known limits of the ArcSand backend

- Files deleted on the host are not deleted in the sandbox (and the reverse); only new and changed files are copied.
- A project folder that is the filesystem root or the home folder is not copied.
- The sandbox of a session is removed when the session is deleted through a running server; otherwise ArcSand's idle auto-suspend applies.
- Verified end to end on Linux against a real ArcSand server (`tests/arcsand-backend/run.sh`). The Windows and macOS code paths (PowerShell / `cmd.exe` launch line, Docker backend) are covered by unit checks and a PowerShell 7 launch test only; they have not been run on real Windows or macOS hosts.

### Testing the ArcSand backend

```bash
# Needs Linux, bubblewrap, python3 with the ArcSand dependencies, the pinned OpenCode CLI
OPENCODE_BIN=~/.opencode/bin/opencode ARCSAND_DIR=/path/to/arcsand bash tests/arcsand-backend/run.sh
```

---

## Runtime CLI supply chain

The OpenCode runtime is never installed by piping a script from the network into a shell. `sandbox/install-opencode.sh` downloads the release archive for the version pinned in `sandbox/opencode-cli.sha256`, verifies its SHA-256 against that file, and only then installs it (`--archive FILE` verifies and installs an offline copy). `sandbox/install.sh`, `sandbox/Dockerfile` and `windows/wsl-bootstrap.sh` all use it. `sandbox/opencode-cli.sha256` and `deploy/windows/cli-sha256.txt` are kept identical by `scripts/update-cli-pins.sh`.

---

## Ports

The harness server listens on **4096** everywhere (`sandbox/run-server.sh`, `windows/wsl-bootstrap.sh`, `windows/start-ui.ps1`, and the launchers in `deploy/windows/`). Override with `ARCNAVE_PORT` (preferred) or `OPENCODE_PORT`. ArcSand listens on `127.0.0.1:8085`.

---

## Quick Linux / WSL2 Usage

```bash
# Install ArcNave Harness (Muse Glimmer 1.5 profile)
bash sandbox/install.sh --muse15

# Single isolated CLI chat
bash sandbox/run-chat.sh /path/to/files "Summarize this PDF"

# Multi-chat sandboxed server (for ArcNave Web UI or Desktop App); port 4096 unless ARCNAVE_PORT is set
bash sandbox/run-server.sh /path/to/workspace --host 127.0.0.1
```

---

## License & Attribution

ArcNave incorporates MIT-licensed open-source runtime components from OpenCode (Copyright © 2026 Anomaly). See the repository root `LICENSE` file.
