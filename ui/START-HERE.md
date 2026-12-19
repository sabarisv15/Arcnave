# ArcNave native desktop UI 2.6.4

Base commit a448ad5c1c124f63b3395a2099a9f19269282247.
Extract separately. This is the complete Rust desktop workspace, including UI-side client changes. Keep your custom backend and merge packages/desktop on a branch. If your desktop already has edits, use the base commit for a three-way merge. Do not overwrite your harness.

## Windows integration

1. From packages/desktop follow README.md and rust-toolchain.toml for native prerequisites. Use the surrounding repository for any shared build inputs. Fetch Cargo dependencies including Rune. Set OPENCODE_RUNE_WINDOW_TITLE to ArcNave and OPENCODE_RUNE_VERSION and OPENCODE_VERSION to 2.6.4 before compiling. Start with cargo build --locked -p opencode-desktop --bin opencode-desktop --profile release-quick. This is a build starting point, not a portable toolchain.
2. In a separate staging folder put the resulting desktop executable as ArcNave.exe, copy runtime/fonts as fonts alongside it, and place your compatible Windows CLI beside it as ArcNave-CLI.exe. Include any DLLs required by your build. Do not replace your live install while testing.
3. Launch in normal non-isolated mode with ArcNave.exe --color-theme lagoon --scheme light --tab-layout vertical --ui-font "Curious Sans"
4. Check apps/desktop/src/workspace/servers/sidecar/cli.rs for CLI lookup and the surrounding sidecar module for launch arguments. Confirm your CLI actually starts. A CLI with different arguments or server APIs needs an adapter. Review crates/opencode-kit/src/client.rs and prompt.rs for session permissions and export handling. Verify session creation, streaming, a follow-up and a document export in a test project. Cancel Save As first and check no file appeared, then save and open the result.
5. For document conversion review crates/session-view/src/tools/export.py and save.rs for Python and package requirements. Browser engine and preview plugins are separate runtime dependencies.

Source only. No backend executable, installed app, session history, build cache or credentials are required from the original machine. Review font redistribution rights before publishing.