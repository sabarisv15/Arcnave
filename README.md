<p align="center">
  <picture>
    <source srcset=".github/assets/logo-dark.svg" media="(prefers-color-scheme: dark)">
    <source srcset=".github/assets/logo-light.svg" media="(prefers-color-scheme: light)">
    <img src=".github/assets/logo-light.svg" alt="ArcNave logo" width="320">
  </picture>
</p>

<p align="center">
  Model-agnostic AI document intelligence platform, desktop &amp; web interface, and per-session sandboxed agent runtime.
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-184785?style=flat-square" /></a>
  <img alt="Runtime: Arc Harness v2.6.7" src="https://img.shields.io/badge/Harness-Arc%20Harness%20v2.6.7-2496EB?style=flat-square" />
  <img alt="Models: OpenAI-Compatible" src="https://img.shields.io/badge/Models-Any%20OpenAI--Compatible-0F172A?style=flat-square" />
</p>

<p align="center">
  <a href="#how-it-works">How it works</a> ·
  <a href="#installation">Installation</a> ·
  <a href="#model-configuration">Models</a> ·
  <a href="#skills-and-capabilities">Capabilities</a> ·
  <a href="#documentation">Documentation</a>
</p>

---

**ArcNave** is a unified monorepo combining the **ArcNave Desktop & Web UI**, the **Arc Harness** general runtime (14 document, OCR, office, and data-analysis skills), strict **per-session Bubblewrap sandboxing**, and production Linux/Windows deployment automation.

Use ArcNave when you want a private, verifiable AI workspace for reading scanned or digital PDFs, reconciling financial statements, analyzing spreadsheets, and authoring Office documents — backed by **any local or hosted OpenAI-compatible LLM or Vision LLM**.

## How it works

Every conversation runs in its own isolated execution environment. The UI connects to the Arc Harness server, which routes document tasks through deterministic Python verification, local OCR, and your configured model endpoint while keeping each session's filesystem and history strictly separated.

```text
ArcNave Desktop / Web UI
    |
    +-- Arc Harness Runtime (skills, verification rules, plugins)
    |       |
    |       +-- Per-Session Bubblewrap Sandbox (isolated workspace + private /tmp)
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
# Install the Arc Harness runtime, 14 skills, and Bubblewrap sandbox
bash harness/sandbox/install.sh

# Start the multi-session sandboxed server
bash harness/sandbox/run-server.sh
```

### Desktop & Web Targets

| Platform | Entry Point | Notes |
| --- | --- | --- |
| Windows Unified Installer (`.exe`) | [`deploy/windows/Build-ArcNave-Desktop.ps1`](deploy/windows/Build-ArcNave-Desktop.ps1) | Single installer bundling `ArcNave.exe` + `harness\` + `sandbox\` (`sabarisv15/arcsand`) |
| macOS Unified Bundle (`.dmg`) | [`.github/workflows/build-macos-desktop.yml`](.github/workflows/build-macos-desktop.yml) | Apple Silicon `.dmg` bundling `ArcNave.app` + `harness/` + `sandbox/` |
| Windows Quick Launch (WSL2) | `harness/Install-ArcNave-Windows.bat` | Automated WSL2 Ubuntu + Bubblewrap + UI shortcuts |
| Linux / Cloud Web (`arcnave.in`) | [`deploy/gcloud/README.md`](deploy/gcloud/README.md) | Caddy HTTPS, systemd services, and automatic harness Git sync |
| Standalone Sandbox Platform | [`sabarisv15/arcsand`](https://github.com/sabarisv15/arcsand) | Separate reusable repo pulled automatically at installer build time |

## Model configuration

ArcNave is **model-agnostic**. It works with any local inference server (`llama.cpp`, `vLLM`, `Ollama`) or hosted cloud provider that exposes an OpenAI-compatible `/v1` API.

Configure your model endpoint and credentials in `harness/config/opencode.jsonc` (or any custom profile under `harness/config/`) by setting your provider `baseURL`, `apiKey`, and model IDs. No single model family is required.

For scanned and photographed documents, ArcNave uses a general 3-tier verification pipeline:

1. **Tier 1 (Digital Extraction):** Deterministic text and table parsing with PyMuPDF and pdfplumber.
2. **Tier 2 (Local OCR):** **PaddleOCR-VL-1.8** as the sole default OCR engine for scanned pages.
3. **Tier 3 (Vision Fallback):** Your configured Vision-capable LLM endpoint for complex handwritten or degraded pages, verified by Python arithmetic checks.

## Skills and capabilities

ArcNave ships with **14 general skills** under `harness/skills/` and strict runtime guardrails:

| Domain | Included Skills |
| --- | --- |
| Documents & Office | `pdf`, `docx`, `xlsx`, `pptx` |
| Financial & Audit | `financial-statements`, `reconciliation`, `variance-analysis`, `audit-support` |
| Data & Analytics | `analyze`, `explore-data`, `validate-data`, `statistical-analysis`, `sql-queries`, `data-visualization` |

Key platform guarantees:

- **Per-Session Sandbox Isolation:** Each session executes inside its own Bubblewrap filesystem jail with cross-session history access disabled by policy.
- **Deterministic Verification:** Financial totals, running balances, and tabular metrics are computed and verified in Python rather than estimated by the language model.
- **Unified ArcNave Identity:** Custom light and dark themes (`arcnave.json`), native icons, PWA manifest, and zero-downtime harness sync on cloud deployments.

## Documentation

| Guide | What you will learn |
| --- | --- |
| [Harness & Local Sandbox Setup](harness/README.md) | Windows one-click setup, Linux Bubblewrap isolation, skills overview, and local server commands. |
| [Windows Unified Installer Guide](deploy/windows/README.txt) | Running the bundled ArcNave UI, Arc Harness, and local ArcSand sandbox on Windows. |
| [Cloud Production Deployment](deploy/gcloud/README.md) | Deploying ArcNave on Linux/GCP with Caddy HTTPS, systemd, and automatic Git harness sync. |
| [Deployment Audit & Runbook](docs/DEPLOYMENT-AUDIT-AND-RUNBOOK.md) | Operational checklist, preflight verification, and production hardening reference. |

## Repository layout

```text
ui/                  Offline-first ArcNave Desktop UI (packages/desktop + runtime/fonts + Lucide license)
harness/             Fixed Arc Harness runtime, 14 skills, per-session sandbox plugin, and configs
  config/            Agent instructions (AGENTS.md) and model provider configuration templates
  plugins/           Per-session Bubblewrap isolation and visual PDF auto-attachment plugin
  sandbox/           Installers, per-chat/server launchers, and reproducible Ubuntu Dockerfile
  skills/            14 document intelligence, office authoring, finance, and analytics skills
  windows/           Windows PowerShell bootstrap and Inno Setup installer scripts
deploy/              Single source of truth for Windows (.exe/.zip), Linux/GCloud, and preflight packaging
scripts/             Integrity verifier (`verify-arcnave.sh`) and locale brand normalizer (`brand-locales.py`)
docs/                Operational runbooks and deployment reference documentation
.github/workflows/   Manual Windows/macOS unified builds (bundling sabarisv15/arcsand) and upstream merge check
```

## License

ArcNave is distributed under the [MIT License](LICENSE). Third-party open-source licenses and upstream attributions are preserved in [`LICENSE`](LICENSE) and [`ui/packages/desktop/THIRD_PARTY_NOTICES.md`](ui/packages/desktop/THIRD_PARTY_NOTICES.md).
