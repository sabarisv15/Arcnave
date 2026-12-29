# ArcNave Native Desktop UI (v2.6.7)

Pinned to upstream OpenCode desktop baseline `v2.6.7` (`deploy/windows/upstream-version.txt`).
Internal wire identifiers, crate names, and server config keys remain upstream (`opencode`) so the UI connects cleanly to `Arc Harness` and supports 3-way merges with upstream releases. User-facing brand constants live in `crates/opencode-ui/src/brand.rs` and locale brand normalization is automated by `scripts/brand-locales.py`.

## Windows Build & Packaging

1. Install native prerequisites listed in `packages/desktop/README.md` and `packages/desktop/rust-toolchain.toml` (Rust + Visual Studio C++ Build Tools, plus Inno Setup 6 for the installer).
2. Run `deploy/windows/Build-ArcNave-Desktop.ps1` (or build directly from `packages/desktop` with `OPENCODE_RUNE_WINDOW_TITLE=ArcNave`, `OPENCODE_RUNE_BUILD_CHANNEL=stable`, `OPENCODE_RUNE_VERSION=2.6.7`, `OPENCODE_VERSION=2.6.7`, and `cargo build --locked -p opencode-desktop --bin opencode-desktop --profile release-quick`).
3. Launch with:
   `ArcNave.exe --color-theme arcnave --scheme light --tab-layout vertical --ui-font "Curious Sans"`
   (Legacy `--color-theme lagoon` automatically resolves to `arcnave`.)
4. After pulling an upstream release, run `python3 scripts/brand-locales.py --apply` followed by `python3 scripts/brand-locales.py --check` to clean user-facing locale strings without touching JSON keys or technical CLI/config tokens.

## Attribution & Licences

- `LICENSE` (MIT — ArcNave)
- `packages/desktop/LICENSE` (MIT — upstream OpenCode attribution)
- `packages/desktop/THIRD_PARTY_NOTICES.md`
- `LICENSE-Lucide.txt`
