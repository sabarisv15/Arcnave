<p align="center">
  <picture>
    <source srcset=".github/assets/logo-dark.png" media="(prefers-color-scheme: dark)">
    <source srcset=".github/assets/logo-light.png" media="(prefers-color-scheme: light)">
    <img src=".github/assets/logo-light.png" alt="arcnave — arc harness" width="420">
  </picture>
</p>

<p align="center">
  Model-agnostic AI agent harness, document intelligence platform, desktop &amp; web interface, and per-session sandboxed runtime.
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-06241B?style=flat-square" /></a>
  <img alt="Harness: arc harness 1.0.0" src="https://img.shields.io/badge/Harness-arc%20harness%201.0.0-1C7A5C?style=flat-square" />
  <a href="#benchmarks"><img alt="Arena Lite: 75.0% (Pass@4 96.0%)" src="https://img.shields.io/badge/Arena%20Lite%20(GLM--5.3--Flash)-75.0%25%20%7C%20%240.031%2Fpass-2E9E76?style=flat-square" /></a>
  <img alt="Models: Any OpenAI-Compatible" src="https://img.shields.io/badge/Models-Any%20OpenAI--Compatible-0F172A?style=flat-square" />
</p>

<p align="center">
  <a href="#benchmarks">Benchmarks</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#installation">Installation</a> ·
  <a href="#model-configuration">Models</a> ·
  <a href="#skills-and-capabilities">Capabilities</a> ·
  <a href="#documentation">Documentation</a>
</p>

---

**arcnave** is a unified monorepo combining **arc harness 1.0.0** (14 document, OCR, office, and data-analysis skills with deterministic verification guardrails), the **ArcNave Desktop & Web UI**, strict **per-session sandboxing** (Bubblewrap on Linux/WSL2 and ArcSand containers on Windows/macOS), and production deployment automation.

Use **arcnave** and **arc harness** when you want a fast, low-cost, verifiable AI workspace for terminal engineering, reading scanned or digital PDFs, reconciling financial statements, analyzing spreadsheets, and authoring Office documents — backed by **any local or hosted OpenAI-compatible LLM or Vision LLM**.

## Benchmarks

**arc harness 1.0.0** was evaluated on **[FrontierHarness Arena Lite](https://arena.frontierharness.org/)** (`frontier-harness-eval-lite@v1.0.0`, 25 real-world terminal engineering tasks × 4 attempts = **100 trials** in a single Harbor job, `GLM-5.3-Flash`, effort `max`, `131,072` max output tokens, zero retries, unmodified task time limits).

### FrontierHarness Arena Lite — GLM-5.3-Flash (Core Public Harnesses)

Baseline scores from the official [FrontierHarness Arena Lite dataset](https://raw.githubusercontent.com/frontier-harness-eval/arena/main/leaderboard/data/lite.json):

| Harness | Pass Rate (100 trials) | Timeout Rate | Prompt Cache Hit | Cost / Pass | Avg Duration |
| --- | :---: | :---: | :---: | :---: | :---: |
| Hermes Agent (`0.22.5`) | 81.0% (81/100) | 9% | 66.3% | $0.101 | 1136s |
| Alma (`0.4.212`) | 80.0% (80/100) | 12% | 69.4% | $0.092 | 1022s |
| ZCode (`0.17.0`) | 77.0% (77/100) | 10% | 69.9% | $0.085 | 959s |
| Codex CLI (`0.164.0`) | 76.0% (76/100) | 10% | 67.0% | $0.073 | 1188s |
| **arc harness (`1.0.0`)** | **75.0% (75/100)** | **12%** | **90.3%** | **$0.031** | **431s** |
| OpenCode v1 (`1.19.4`) | 75.0% (75/100) | 14% | 80.3% | $0.096 | 1036s |
| Claude Code (`2.1.308`) | 74.0% (74/100) | 22% | 73.7% | $0.106 | 1302s |
| Pi (`1.4.0`) | 73.0% (73/100) | 19% | 82.0% | $0.079 | 1078s |
| OpenCode v2 (`2.2.7`) | 73.0% (73/100) | 16% | 86.2% | $0.052 | 948s |

### Key Benchmark Highlights

| Metric | Value | Notes |
| --- | --- | --- |
| **Pass@1 (Official Mean)** | **75.0% (75 / 100)** | **#9 / 23** among core public harnesses on `GLM-5.3-Flash` |
| **Pass@2 / Pass@4** | **87.3% / 96.0%** | **24 / 25** tasks solved at least once; **13 / 25** solved `4/4` |
| **Cost Efficiency** | **$0.031 / pass** ($2.33 total) | Lowest cost per pass among all 22 core public harnesses ($0.025/pass excl. 1 slow `video-processing` trial) |
| **Execution Speed** | **431s (7.2 min) avg** | Fastest average completion time among all 22 core public harnesses (2.2× faster than OpenCode v2, 3.0× faster than Claude Code) |
| **Prompt Cache Hit Rate** | **90.3%** | `39,803,392` cached / `44,087,225` input tokens |
| **Per-Attempt Breakdown** | `76%` · `76%` · `80%` · `68%` | `19/25`, `19/25`, `20/25`, `17/25` across Attempts 1–4 (`0` non-timeout errors) |

## How it works

Every conversation runs in its own isolated execution environment. The UI connects to the **arc harness** server, which routes tasks through deterministic Python verification, local OCR, and your configured model endpoint while keeping each session's filesystem and history strictly separated.

```text
ArcNave Desktop / Web UI
    |
    +-- arc harness 1.0.0 Runtime (14 skills, verification rules, plugins)
    |       |
    |       +-- Per-Session Sandbox (isolated workspace + private /tmp):
    |       |     Linux / WSL2 ....... Bubblewrap namespace on the host
    |       |     Windows / macOS .... ArcSand container (Docker), reached over http://127.0.0.1:8085
    |       +-- 3-Tier Document Pipeline (PyMuPDF -> PaddleOCR-VL-1.8 -> Configured VLM)
    |
    +-- Any OpenAI-Compatible Model Endpoint (llama.cpp, vLLM, Ollama, or Cloud API)
```

## Installation

### Windows (One-Click Bundle)

```bat
REM 1. Clone or unzip the repository
REM 2. Double-click harness\Install-ArcNave-Windows.bat
REM 3. Double-click harness\Start-ArcNave-UI.bat to launch the sandboxed server & UI
REM 4. Double-click harness\Stop-ArcNave-UI.bat to stop cleanly
```

### Linux / WSL2

```bash
# Install the arc harness runtime, 14 skills, and Bubblewrap sandbox
bash harness/sandbox/install.sh

# Start the multi-session sandboxed server (127.0.0.1:4096; override with ARCNAVE_PORT)
bash harness/sandbox/run-server.sh
```

`install.sh` installs the pinned runtime CLI through `harness/sandbox/install-opencode.sh` with SHA-256 verification against `harness/sandbox/opencode-cli.sha256`. Nothing is piped from the network into a shell.

### Desktop & Web Targets

| Platform | Entry Point | Notes |
| --- | --- | --- |
| Windows Unified Installer (`.exe`) | [`deploy/windows/Build-ArcNave-Desktop.ps1`](deploy/windows/Build-ArcNave-Desktop.ps1) | Single installer: `ArcNave.exe` + `ArcNave-CLI.exe` (pinned runtime) + `harness\` + `sandbox\` (`sabarisv15/arcsand` at tag `v1.1.0`) |
| macOS Unified Bundle (`.dmg`) | [`deploy/macos/build-dmg.sh`](deploy/macos/build-dmg.sh) | Apple Silicon `.dmg`: `ArcNave.app` with the runtime CLI, `harness/` and `sandbox/` inside `Contents/Resources/`, plus `Install-ArcSand.command`. Ad-hoc signed, not notarized. |
| Windows Quick Launch (WSL2) | `harness/Install-ArcNave-Windows.bat` | Automated WSL2 Ubuntu + Bubblewrap + UI shortcuts |
| Linux / Cloud Web (`arcnave.in`) | [`deploy/gcloud/README.md`](deploy/gcloud/README.md) | Caddy HTTPS, systemd services, and automatic harness Git sync |
| Standalone Sandbox Platform | [`sabarisv15/arcsand`](https://github.com/sabarisv15/arcsand) | Separate reusable repo pulled automatically at installer build time |

### How the installed desktop app is wired

The desktop app starts the bundled runtime CLI itself and, when a `harness/` folder ships next to it (`{app}\harness` on Windows, `Contents/Resources/harness` on macOS), passes these to the runtime unless you already set them:

| Variable | Value | Effect |
| --- | --- | --- |
| `OPENCODE_CONFIG_DIR` / `OPENCODE_CONFIG` | `<bundle>/harness/config` and its `opencode.jsonc` | The **arc harness** config, the session-sandbox plugin and all 14 skills are loaded without any manual setup. |
| `ARCNAVE_HARNESS_DIR` | `<bundle>/harness` | Lets plugins find the bundle. |
| `ARCSAND_URL` | `http://127.0.0.1:8085` (only when `<bundle>/sandbox` exists) | Shell commands run inside an ArcSand container. If ArcSand is not running the command is refused, never run on the host. |

The bundled config still needs a model endpoint (`VLLM_BASE_URL` / `VLLM_API_KEY`, see below). Ports: the harness server uses **4096** everywhere (`ARCNAVE_PORT` or `OPENCODE_PORT` overrides it); ArcSand uses 8085. Details: [`deploy/windows/README.txt`](deploy/windows/README.txt), [`deploy/macos/README.txt`](deploy/macos/README.txt), [`harness/README.md`](harness/README.md).

### Building and verifying

```bash
# Everything CI checks: static release rules, PowerShell parsing, ui/ fingerprint and cargo check --locked
bash scripts/verify-arcnave.sh

# Windows (PowerShell, on Windows): unified installer. cargo --locked, pinned CLI digest, ArcSand v1.1.0
.\deploy\windows\Build-ArcNave-Desktop.ps1

# macOS (Apple Silicon)
bash deploy/macos/build-dmg.sh
```

| Guarantee | Where it is enforced |
| --- | --- |
| `Cargo.lock` is never rewritten by a build | `--locked` in both build scripts and in the verifier's compile gate |
| The runtime CLI is a fixed version with a pinned SHA-256 | `deploy/windows/cli-sha256.txt` = `harness/sandbox/opencode-cli.sha256`; refresh with `scripts/update-cli-pins.sh` |
| ArcSand is bundled from a release tag or full commit SHA, never a branch | `-ArcSandRef` / `ARCSAND_REF` (default `v1.1.0`); a local checkout only with `-ArcSandDir` / `ARCSAND_DIR` |
| GitHub Actions are pinned to commit SHAs | `.github/workflows/*.yml`, checked by `scripts/verify-deploy.py` |
| `ui/` is identical in ArcNave and Cyber-Arc | `deploy/ui-tree.sha256`, `scripts/sync-ui.sh`; product identity comes from `ARCNAVE_PRODUCT_ID` / `ARCNAVE_APP_NAME` at build time |

## Model configuration

**arcnave** and **arc harness** are **model-agnostic**. They work with any local inference server (`llama.cpp`, `vLLM`, `Ollama`) or hosted cloud provider that exposes an OpenAI-compatible `/v1` API.

Configure your model endpoint and credentials in `harness/config/opencode.jsonc` (or any custom profile under `harness/config/`) by setting your provider `baseURL`, `apiKey`, and model IDs. No single model family is required.

For scanned and photographed documents, **arc harness** uses a general 3-tier verification pipeline:

1. **Tier 1 (Digital Extraction):** Deterministic text and table parsing with PyMuPDF and pdfplumber.
2. **Tier 2 (Local OCR):** **PaddleOCR-VL-1.8** as the sole default OCR engine for scanned pages.
3. **Tier 3 (Vision Fallback):** Your configured Vision-capable LLM endpoint for complex handwritten or degraded pages, verified by Python arithmetic checks.

## Skills and capabilities

**arc harness 1.0.0** ships with **14 general skills** under `harness/skills/` and strict runtime guardrails:

| Domain | Included Skills |
| --- | --- |
| Documents & Office | `pdf`, `docx`, `xlsx`, `pptx` |
| Financial & Audit | `financial-statements`, `reconciliation`, `variance-analysis`, `audit-support` |
| Data & Analytics | `analyze`, `explore-data`, `validate-data`, `statistical-analysis`, `sql-queries`, `data-visualization` |

Key platform guarantees:

- **Per-Session Sandbox Isolation:** Each session executes inside its own Bubblewrap filesystem jail (Linux/WSL2) or its own ArcSand container (Windows/macOS), with cross-session history access disabled by policy.
- **Deterministic Verification:** Financial totals, running balances, and tabular metrics are computed and verified in Python rather than estimated by the language model.
- **Unified arcnave Identity:** Jade Feather brand mark, ARC Font typography, custom light and dark themes (`arcnave.json`), native icons, PWA manifest, and zero-downtime harness sync on cloud deployments.

## Documentation

| Guide | What you will learn |
| --- | --- |
| [Harness & Local Sandbox Setup](harness/README.md) | Windows one-click setup, Linux Bubblewrap isolation, skills overview, and local server commands. |
| [Windows Unified Installer Guide](deploy/windows/README.txt) | Running the bundled ArcNave UI, arc harness, and local ArcSand sandbox on Windows. |
| [macOS Bundle Guide](deploy/macos/README.txt) | Installing ArcNave.app and the ArcSand sandbox on Apple Silicon. |
| [Cloud Production Deployment](deploy/gcloud/README.md) | Deploying ArcNave on Linux/GCP with Caddy HTTPS, systemd, and automatic Git harness sync. |
| [Deployment Audit & Runbook](docs/DEPLOYMENT-AUDIT-AND-RUNBOOK.md) | Operational checklist, preflight verification, and production hardening reference. |

## Repository layout

```text
ui/                  Offline-first ArcNave Desktop UI (packages/desktop + runtime/fonts + Lucide license)
harness/             arc harness 1.0.0 runtime, 14 skills, per-session sandbox plugin, and configs
  config/            Agent instructions (AGENTS.md) and model provider configuration templates
  plugins/           Per-session sandbox plugin (Bubblewrap on Linux/WSL2, ArcSand elsewhere) and visual PDF auto-attachment
  sandbox/           Installers, per-chat/server launchers, and reproducible Ubuntu Dockerfile
  skills/            14 document intelligence, office authoring, finance, and analytics skills
  tests/             End-to-end test of the ArcSand sandbox backend (real runtime CLI + real ArcSand)
  windows/           Windows PowerShell bootstrap for the WSL2 setup (start/stop scripts)
deploy/              Single source of truth for Windows (.exe/.zip), macOS (.dmg), Linux/GCloud, and preflight packaging
scripts/             Integrity verifier (`verify-arcnave.sh` + `verify-deploy.py`), `sync-ui.sh`, `update-cli-pins.sh`, `brand-locales.py`
docs/                Operational runbooks and deployment reference documentation
.github/assets/      arcnave & arc harness Jade Feather brand logos (light/dark lockups and 512px icons)
.github/workflows/   Manual Windows/macOS unified builds (bundling sabarisv15/arcsand) and upstream merge check
```

## License

ArcNave is distributed under the [MIT License](LICENSE). Third-party open-source licenses and upstream attributions are preserved in [`LICENSE`](LICENSE) and [`ui/packages/desktop/THIRD_PARTY_NOTICES.md`](ui/packages/desktop/THIRD_PARTY_NOTICES.md).
