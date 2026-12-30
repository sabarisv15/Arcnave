# ArcNave Desktop App (`apps/desktop`)

- `cargo run -p opencode-desktop -- --live` connects to the local **arc harness 1.0.0** server (`http://127.0.0.1:4096` by default; override with `--server URL` or `OPENCODE_SERVER_URL`).
- `cargo run -p opencode-desktop -- --fixture apps/desktop/assets/fixture.json --scene session` runs offline against the bundled fixture.
- Production packaging is managed from the repository root via `deploy/windows/Build-ArcNave-Desktop.ps1` (Windows) and `deploy/macos/build-dmg.sh` (macOS Apple Silicon).

## Shared UI Primitives

Extend shared primitives in their own modules rather than duplicating local copies:

| Need | Module (`opencode_ui::popover`, re-exported as `crate::popover` via `src/shell/menus/popover/`) |
| --- | --- |
| Menu, picker, or popover | `popover`: `surface`, `place`, `scrim`, `search_row`, `List`, `option` (`Opt`), `nav` |
| Popover transitions | `popover::motion::opening` / `closing` |
| Active row highlight | `popover::lit` (`p.row_active`) |
| Group header | `popover::group_header` |
| Keycaps / shortcuts | `opencode_ui::keycap::{cap, chord, chord_width}` |
