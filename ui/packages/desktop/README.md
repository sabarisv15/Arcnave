<p align="center">
  <picture>
    <source srcset="../../../.github/assets/logo-dark.png" media="(prefers-color-scheme: dark)">
    <source srcset="../../../.github/assets/logo-light.png" media="(prefers-color-scheme: light)">
    <img src="../../../.github/assets/logo-light.png" alt="arcnave — arc harness" width="360">
  </picture>
</p>

# ArcNave Desktop & Web UI (`ui/packages/desktop`)

Offline-first native Rust/GPU desktop and WebAssembly UI for **arcnave** and **arc harness 1.0.0**.

## Key Characteristics

- **Offline-first lockdown:** External telemetry, cloud upsells, and remote favicon fetches are disabled by default (`ARCNAVE_ALLOW_ONLINE` opt-in).
- **Native GPU rendering:** Crisp outline typography, split code diffs, integrated terminal pane, and document previews.
- **Unified brand identity:** Jade Feather icons (`apps/desktop/assets/icon-prod/`, `apps/web/pwa/icons/`), bundled ARC/ArcNave fonts, and light/dark `arcnave.json` themes.
- **Automatic harness wiring:** Launches the pinned local runtime CLI on port `4096` with `harness/config/opencode.jsonc` and fail-closed ArcSand (`http://127.0.0.1:8085`) or Bubblewrap sandboxing.

## Building & Verifying

Run all checks and installer builds from the repository root:

```bash
# Integrity verifier (includes ui/ fingerprint and cargo check --locked)
bash scripts/verify-arcnave.sh

# Local desktop run against a running arc harness server (default http://127.0.0.1:4096)
cd ui/packages/desktop
cargo run -p opencode-desktop -- --live
```

For Windows (`.exe`) and macOS Apple Silicon (`.dmg`) unified builds, see the root [`README.md`](../../../README.md).

## License & Attribution

Distributed under the [MIT License](../../../LICENSE). Upstream open-source notices are preserved in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
