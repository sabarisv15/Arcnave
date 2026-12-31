//! Build provenance metadata for ArcNave desktop.
//!
//! The native cloud self-updater has been removed in ArcNave. This module retains only build provenance (`build_channel`,
//! `build_version`, `build_commit`, `display_version`) and zero-cost disabled query helpers for
//! host hooks shared with the `wasm32` PWA build.

#[cfg(not(target_arch = "wasm32"))]
use opencode_plugin_runtime::bindings::TypedCompleter;
#[cfg(not(target_arch = "wasm32"))]
use opencode_plugin_spec::UpdaterState;
use rune::Tx;
#[cfg(not(target_arch = "wasm32"))]
use rune_psychoscript::Data;

use crate::App;

#[cfg(target_arch = "wasm32")]
#[path = "web_updater.rs"]
mod web;
#[cfg(target_arch = "wasm32")]
pub use self::web::UpdaterFeature;
#[cfg(target_arch = "wasm32")]
pub(crate) use self::web::is_idle as web_updater_is_idle;

/// Titlebar / sidebar pill payload for a waiting browser / PWA service-worker update.
#[derive(Clone, Debug, Hash, PartialEq, Eq)]
pub(crate) struct WebUpdatePill {
    pub label: String,
    pub title: String,
    pub busy: bool,
}

#[cfg_attr(not(target_arch = "wasm32"), allow(dead_code))]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum UpdateButton {
    Restart,
    Download,
    Later,
    Retry,
}

#[cfg_attr(not(target_arch = "wasm32"), allow(dead_code))]
#[derive(Clone, Debug, Default, Hash, PartialEq, Eq)]
pub enum MenuItem {
    #[default]
    Check,
}

pub fn build_channel() -> &'static str {
    match option_env!("OPENCODE_RUNE_BUILD_CHANNEL") {
        Some(ch) if !ch.is_empty() => ch,
        _ => "local",
    }
}

/// This build's version: `OPENCODE_RUNE_VERSION` when the build set it, else the crate's.
pub fn build_version() -> &'static str {
    match option_env!("OPENCODE_RUNE_VERSION") {
        Some(v) if !v.is_empty() => v,
        _ => env!("CARGO_PKG_VERSION"),
    }
}

/// The commit this build was made from (`build.rs`), when known. Kept in `.rdata` as
/// `{"sha":"<commit>"}` for binary provenance checks.
pub fn build_commit() -> Option<&'static str> {
    std::hint::black_box(option_env!("OPENCODE_RUNE_BUILD_STAMP"));
    option_env!("OPENCODE_RUNE_COMMIT").filter(|c| !c.is_empty())
}

/// Running version shown in Settings > About.
pub(crate) fn display_version(_s: &App) -> String {
    build_version().to_owned()
}

pub fn init() {}

#[cfg(any(windows, target_os = "macos", target_os = "linux"))]
pub mod apply {
    pub fn run_if_asked() {}
}

#[cfg(not(target_arch = "wasm32"))]
pub fn start_if_packaged(_s: &mut App) {}

pub fn shared_enabled() -> bool { false }
pub fn supports_install_on_quit(_s: &App) -> bool { false }
pub fn installs_on_quit() -> bool { false }
pub fn handoff_quit() -> bool { false }
pub fn arm_relaunch_on_quit() -> bool { false }
pub fn wake_seq() -> u64 { 0 }
pub fn finish_quit() {}
pub fn mark_quit_timing(_step: &str) {}
pub fn mark_quit_timing_once(_step: &str) {}
pub fn flush_quit_timing() {}

#[cfg(not(target_arch = "wasm32"))]
#[inline]
pub(crate) fn has_pending_wake() -> bool { false }

pub(crate) fn revision(_s: &App) -> u64 { 0 }
pub(crate) fn revision_untracked(_s: &App) -> u64 { 0 }
pub(crate) fn progress_revision_untracked(_s: &App) -> u64 { 0 }
pub(crate) fn progress_pill(_app: &App) -> Option<String> { None }
pub(crate) fn progress_pill_pressed(_s: &mut App, _tx: &mut Tx) {}
pub(crate) fn progress_summary(_app: &App) -> Option<String> { None }
pub(crate) fn pending_version_untracked(_s: &App) -> Option<String> { None }
pub(crate) fn needs_whats_new() -> bool { false }
pub(crate) fn settle_whats_new() -> bool { false }
pub(crate) fn msg(_key: &str, fallback: &str) -> String { fallback.to_owned() }

pub(crate) fn web_update_pill(app: &App) -> Option<WebUpdatePill> {
    #[cfg(target_arch = "wasm32")]
    {
        web::pill(app)
    }
    #[cfg(not(target_arch = "wasm32"))]
    {
        let _ = app;
        None
    }
}

pub(crate) fn web_update_pill_pressed(s: &mut App, tx: &mut Tx) {
    #[cfg(target_arch = "wasm32")]
    web::pill_pressed(s, tx);
    #[cfg(not(target_arch = "wasm32"))]
    let _ = (s, tx);
}

pub(crate) fn toast_closed(s: &mut App, id: u64) {
    #[cfg(target_arch = "wasm32")]
    web::toast_closed(s, id);
    #[cfg(not(target_arch = "wasm32"))]
    let _ = (s, id);
}

pub(crate) fn toast_pressed(s: &mut App, id: u64, button: UpdateButton, tx: &mut Tx) {
    #[cfg(target_arch = "wasm32")]
    web::toast_pressed(s, id, button, tx);
    #[cfg(not(target_arch = "wasm32"))]
    let _ = (s, id, button, tx);
}

pub(crate) fn menu_item() -> MenuItem { MenuItem::Check }

#[cfg(not(target_arch = "wasm32"))]
pub(crate) fn menu_label(_item: &MenuItem) -> Option<String> { None }

#[cfg(not(target_arch = "wasm32"))]
pub(crate) fn run_menu(_s: &mut App) {}

pub fn check_with_dialog(_s: &mut App) {}

#[cfg(not(target_arch = "wasm32"))]
pub fn state_record(_s: &App) -> Option<UpdaterState> { None }

#[cfg(not(target_arch = "wasm32"))]
pub fn state_data(_s: &App) -> Data { Data::Nil }

#[cfg(not(target_arch = "wasm32"))]
pub fn check_async(_s: &App, done: TypedCompleter<UpdaterState>) {
    done.into_raw().complete(Data::Nil);
}

#[cfg(not(target_arch = "wasm32"))]
pub fn install_async(_s: &App, done: TypedCompleter<Option<String>>) {
    done.resolve(None);
}
