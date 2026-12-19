# ArcNave

Unified monorepo for the **ArcNave** AI document-intelligence platform — combining the branded ArcNave Rust/Rune UI (Web + Windows Desktop), the ArcNave General Harness with per-session Bubblewrap sandboxing, and GCloud production deployment for `https://arcnave.in`.

## Repository Layout

```text
arcnave/
├── ui/                  # ArcNave UI (2.6.4 Rust/Rune — Desktop + Wasm/WebGPU Web UI, Lagoon theme & icons)
├── harness/             # ArcNave General Harness (14 document/OCR/data skills, per-session Bubblewrap sandbox, Muse 1.5 + vLLM configs)
└── deploy/
    └── gcloud/          # Production setup for https://arcnave.in (Caddy HTTPS, Muse 1.5 systemd, automatic Git sync)
```

## Key Capabilities

- **Full ArcNave Branding:** Lagoon light/dark palette, ArcNave PWA icons & manifest, Frame-0 lagoon shell, and ArcNave Windows/Linux harness launchers.
- **Per-Session Sandbox Isolation:** Every chat session runs inside an isolated Bubblewrap sandbox (`/tmp/opencode-sessions/<sessionID>/`) with cross-session history tools disabled.
- **Verified Document Intelligence:** 14 general skills covering PDF extraction (`<= 15`-page visual+text auto-attach + OCR), Excel, Word, PowerPoint, financial reconciliation, and Python-verified analytics.
- **Automatic Harness Reflection:** Pushing changes to `harness/` automatically updates live skills (zero-downtime watcher) or reloads config/plugins on `https://arcnave.in`.

## Quick Links

- **GCloud Production Deployment (`arcnave.in`):** See [`deploy/gcloud/README.md`](deploy/gcloud/README.md)
- **Harness & Local Sandbox Setup:** See [`harness/README.md`](harness/README.md)
- **Native Windows Desktop Build:** See [`ui/START-HERE.md`](ui/START-HERE.md)
