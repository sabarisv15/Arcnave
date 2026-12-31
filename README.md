<p align="center">
  <picture>
    <source srcset=".github/assets/logo-dark.png" media="(prefers-color-scheme: dark)">
    <source srcset=".github/assets/logo-light.png" media="(prefers-color-scheme: light)">
    <img src=".github/assets/logo-light.png" alt="arcnave — arc harness" width="420">
  </picture>
</p>

<p align="center">
  <strong>The open-source, model-agnostic AI agent and desktop workspace.</strong>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-06241B?style=flat-square" /></a>
  <img alt="Harness: arc harness 1.0.0" src="https://img.shields.io/badge/Harness-arc%20harness%201.0.0-1C7A5C?style=flat-square" />
  <a href="https://hub.harborframework.com/jobs/41146a3d-c9c5-47ff-813a-9b8d99f451f6"><img alt="Arena Lite: 77.0% | $0.025/pass" src="https://img.shields.io/badge/Arena%20Lite%20(GLM--5.3--Flash)-77.0%25%20%7C%20%240.025%2Fpass-2E9E76?style=flat-square" /></a>
  <img alt="Models: Any OpenAI-Compatible" src="https://img.shields.io/badge/Models-Any%20OpenAI--Compatible-0F172A?style=flat-square" />
</p>

<p align="center">
  <a href="#what-can-arcnave-do">Features</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#benchmarks">Benchmarks</a> ·
  <a href="#use-any-model">Models</a> ·
  <a href="#desktop--deployment">Desktop</a> ·
  <a href="#documentation">Docs</a>
</p>

---

**arcnave** is a fast, private AI agent that runs locally on your computer or server with **any model you choose**. Powered by **arc harness 1.0.0**, it lets you write code, automate terminal tasks, analyze data, and work with everyday files and documents — inside a clean native desktop app, web UI, or CLI, with every chat isolated in its own sandbox.

## What can arcnave do?

| Capability | Details |
| --- | --- |
| **Model-agnostic** | Bring any local server (`llama.cpp`, `vLLM`, `Ollama`) or hosted OpenAI-compatible API. Switch models in one config file — no vendor lock-in. |
| **Fast and low-cost** | Built for high prompt-cache reuse (`91.1%` on Arena Lite) and lean tool execution — lowest cost per pass (`$0.025`) and fastest average run time (`299s`) among all 23 core public harnesses on `GLM-5.3-Flash`. |
| **Isolated by default** | Every conversation runs in its own sandbox (Bubblewrap on Linux/WSL2, ArcSand containers on Windows/macOS) with cross-session history access disabled. |
| **Offline-first desktop & web UI** | Native Rust/GPU desktop app and WebAssembly interface with zero telemetry and zero cloud upsells. |
| **Ready for real work** | Handles coding, shell automation, data analysis, SQL, spreadsheets, PDFs, scanned documents, financial reconciliation, and Office authoring out of the box. |

## Quick Start

### Linux / WSL2

```bash
git clone https://github.com/sabarisv15/arcnave.git
cd arcnave

# Install arc harness 1.0.0 and sandbox runtime
bash harness/sandbox/install.sh

# Start the local server (http://127.0.0.1:4096)
bash harness/sandbox/run-server.sh
```

### Windows

1. Clone or unzip the repository.
2. Double-click `harness\Install-ArcNave-Windows.bat` to install the runtime and sandbox.
3. Double-click `harness\Start-ArcNave-UI.bat` to launch the desktop/web workspace.
4. Double-click `harness\Stop-ArcNave-UI.bat` to stop cleanly.

### Desktop App Installers (Windows & macOS)

| Platform | Build Command | Output |
| --- | --- | --- |
| **Windows (x64)** | `.\deploy\windows\Build-ArcNave-Desktop.ps1` | Unified `.exe` installer (`ArcNave.exe` + runtime CLI + `arc harness` + ArcSand) |
| **macOS (Apple Silicon)** | `bash deploy/macos/build-dmg.sh` | Unified `.dmg` (`ArcNave.app` + runtime CLI + `arc harness` + ArcSand) |
| **Linux / Cloud Web** | [`deploy/gcloud/README.md`](deploy/gcloud/README.md) | Caddy HTTPS + systemd + automatic Git sync |

## Benchmarks

**arc harness 1.0.0** was evaluated on **[FrontierHarness Arena Lite](https://arena.frontierharness.org/)** (`frontier-harness-eval-lite@v1.0.0`, 25 terminal engineering tasks × 4 attempts = **100 trials** in a single Harbor job, `GLM-5.3-Flash`, effort `max`, `131,072` max output tokens, zero retries, unmodified task time limits).

- **Public Harbor Hub Job:** [`hub.harborframework.com/jobs/41146a3d-c9c5-47ff-813a-9b8d99f451f6`](https://hub.harborframework.com/jobs/41146a3d-c9c5-47ff-813a-9b8d99f451f6)

### FrontierHarness Arena Lite — GLM-5.3-Flash (Core Public Harnesses)

Baseline scores from the official [FrontierHarness Arena Lite dataset](https://raw.githubusercontent.com/frontier-harness-eval/arena/main/leaderboard/data/lite.json):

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

### Summary Metrics

| Metric | Result | Highlights |
| --- | --- | --- |
| **Pass@1 (Arena Verified)** | **77.0% (77 / 100)** | `78 / 100` verifier pass rate (`1` engine-use penalty on `chess-best-move`); tied `#7 / 23` among core public harnesses on `GLM-5.3-Flash` |
| **Pass@2 / Pass@4** | **86.7% / 92.0%** | `23 / 25` tasks solved at least once; `15 / 25` solved `4/4` |
| **Cost / Pass** | **$0.025** (`$1.95` total) | Lowest across all 23 core public harnesses (`4.2×` cheaper than Claude Code) |
| **Avg Time** | **299s (5.0 min)** | Fastest across all 23 core public harnesses (`3.2×` faster than OpenCode v2, `4.4×` faster than Claude Code) |
| **Prompt Cache Hit** | **91.1%** | `40,151,552` cached / `44,082,264` input tokens (`307,108` output tokens) |
| **Attempts 1–4** | `68%` · `80%` · `80%` · `84%` | `17/25`, `20/25`, `20/25`, `21/25` verifier (`77/100` adjusted; `0` non-timeout errors) |

## Use Any Model

Configure your endpoint in `harness/config/opencode.jsonc` (or one of the included provider profiles under `harness/config/`) by setting `baseURL`, `apiKey`, and model IDs.

- **Local models:** `llama.cpp`, `vLLM`, `Ollama`, or any OpenAI-compatible local server (`VLLM_BASE_URL`, `VLLM_API_KEY`).
- **Cloud APIs:** Any hosted provider exposing an OpenAI-compatible `/v1` API (see `harness/config/opencode.adaption.example.jsonc`).

## Architecture & Built-in Skills

```text
ArcNave Desktop / Web UI
    |
    +-- arc harness 1.0.0 (agent loop, verification guardrails, bundled skills)
    |       |
    |       +-- Per-Session Sandbox (private workspace & /tmp per chat)
    |             Linux / WSL2 ....... Bubblewrap namespace
    |             Windows / macOS .... ArcSand container (http://127.0.0.1:8085)
    |
    +-- Any OpenAI-Compatible Model Endpoint (Local or Cloud)
```

<details>
<summary><strong>Included skills &amp; verification guardrails (14 skills)</strong></summary>

| Domain | Skills |
| --- | --- |
| **Documents & Office** | `pdf`, `docx`, `xlsx`, `pptx` |
| **Finance & Reconciliation** | `financial-statements`, `reconciliation`, `variance-analysis`, `audit-support` |
| **Data & Analytics** | `analyze`, `explore-data`, `validate-data`, `statistical-analysis`, `sql-queries`, `data-visualization` |

For scanned documents, **arc harness** combines deterministic PDF extraction (`PyMuPDF` / `pdfplumber`), local **PaddleOCR-VL-1.8**, and Python arithmetic verification so totals and tables are checked in code rather than estimated.

</details>

## Desktop & Deployment

When installed as a desktop bundle, **ArcNave** launches the pinned local runtime CLI on port `4096`, loads `harness/config/opencode.jsonc` automatically, and executes shell commands fail-closed inside **[ArcSand](https://github.com/sabarisv15/arcsand)** (`http://127.0.0.1:8085`) so commands never fall back to the host unsandboxed.

Run the full integrity check before building or releasing:

```bash
bash scripts/verify-arcnave.sh
```

<details>
<summary><strong>Repository structure &amp; supply-chain guarantees</strong></summary>

```text
ui/                  Offline-first ArcNave Desktop & Web UI
harness/             arc harness 1.0.0 config, plugins, sandbox launchers, and 14 skills
deploy/              Windows (.exe), macOS (.dmg), and Linux/GCloud deployment scripts
scripts/             Integrity verifier (verify-arcnave.sh), UI sync, and CLI pin tools
docs/                Operational runbooks and deployment reference
.github/assets/      arcnave & arc harness Jade Feather brand assets
```

- Runtime CLI archives are version-pinned and verified by SHA-256 (`harness/sandbox/opencode-cli.sha256`); nothing is piped from the network into a shell.
- Rust desktop builds run with `--locked` against committed `Cargo.lock`.
- GitHub Actions and bundled ArcSand releases are pinned to immutable tags/commit SHAs.

</details>

## Documentation

| Guide | Description |
| --- | --- |
| [arc harness & Sandbox Setup](harness/README.md) | CLI/server usage, Bubblewrap and ArcSand isolation, and configuration reference. |
| [Desktop & Web UI](ui/packages/desktop/README.md) | Running and building the native desktop and WebAssembly UI. |
| [Windows Installer Guide](deploy/windows/README.txt) | Unified Windows `.exe` setup and local ArcSand sandbox instructions. |
| [macOS Bundle Guide](deploy/macos/README.txt) | Apple Silicon `.dmg` installation and ArcSand setup. |
| [Cloud Web Deployment](deploy/gcloud/README.md) | Hosting `arcnave.in` with Caddy HTTPS, systemd, and automatic Git sync. |
| [Deployment Audit & Runbook](docs/DEPLOYMENT-AUDIT-AND-RUNBOOK.md) | Preflight verification and production hardening checklist. |

## License

Distributed under the [MIT License](LICENSE). Third-party open-source licenses and upstream attributions are preserved in [`LICENSE`](LICENSE) and [`ui/packages/desktop/THIRD_PARTY_NOTICES.md`](ui/packages/desktop/THIRD_PARTY_NOTICES.md).
