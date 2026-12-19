# ArcNave

Unified monorepo for **ArcNave** — combining the ArcNave UI (Web & Windows Desktop), the ArcNave General Harness with per-session Bubblewrap sandboxing, and GCloud production deployment for `https://arcnave.in`.

## Repository Layout

```text
arcnave/
├── ui/                  # ArcNave UI (Desktop + Web, ArcNave theme & icons)
├── harness/             # ArcNave General Harness (14 document/OCR/data skills, per-session sandbox, Muse 1.5 config)
└── deploy/
    └── gcloud/          # Production setup for https://arcnave.in (Caddy HTTPS, systemd, automatic Git sync)
```

## Key Capabilities

- **Unified ArcNave Identity:** Custom ArcNave light/dark palette (`arcnave.json`), ArcNave icons & PWA manifest, matching first-paint shell, and ArcNave launchers across Web, Linux, and Windows.
- **Per-Session Sandbox Isolation:** Every chat session runs inside an isolated Bubblewrap sandbox with cross-session history tools disabled.
- **Verified Document Intelligence:** 14 skills covering PDF visual+text auto-attach & OCR, Excel, Word, PowerPoint, financial reconciliation, and Python-verified analytics.
- **Automatic Harness Reflection:** Pushing changes to `harness/` automatically updates live skills with zero downtime or reloads config/plugins on `https://arcnave.in`.

## Quick Links

- **GCloud Production Deployment (`arcnave.in`):** [`deploy/gcloud/README.md`](deploy/gcloud/README.md)
- **Harness & Local Sandbox Setup:** [`harness/README.md`](harness/README.md)
- **Windows Desktop Build:** [`ui/START-HERE.md`](ui/START-HERE.md)

## License & Attribution

ArcNave incorporates MIT-licensed open-source software from **OpenCode** (Copyright © 2026 Anomaly). Full license texts and third-party notices are preserved in [`LICENSE`](LICENSE) and [`ui/packages/desktop/THIRD_PARTY_NOTICES.md`](ui/packages/desktop/THIRD_PARTY_NOTICES.md).
