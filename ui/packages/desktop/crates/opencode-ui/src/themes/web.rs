//! Lazy `wasm32` loader for `themes.json` (~332 KiB).
//!
//! Frame 1 paints the default `oc-2` theme immediately from `palette.rs`'s embedded `theme.json`
//! plus `oc-2`'s compact overlay tokens below, while bundled non-default theme `(id, name)`
//! headers keep saved theme preferences and Settings › Appearance swatches intact. The full
//! `themes.json` catalog is fetched asynchronously on demand via an explicit state machine and
//! wakes the window once parsed.

use std::ops::Range;
use std::sync::atomic::Ordering;
use std::sync::{Arc, Mutex, PoisonError, RwLock};

use super::{AssetJson, DEFAULT, GENERATION, Head, Info, LIST, ThemeSource, Tokens};

const THEMES_URL: &str = "themes.json";
/// Upper bound on fetched `themes.json` bytes (~332 KiB in practice).
const MAX_THEMES_JSON_BYTES: u64 = 4 * 1024 * 1024;

/// Inline default (`oc-2`) overlay tokens so Frame 1 renders exact syntax/v1 colours without
/// fetching the 332 KiB bundled theme catalog.
const DEFAULT_OC2_JSON: &str = r##"{"id":"oc-2","name":"ArcNave","light":{"text-stronger":"#182c35ff","text-strong":"#182c35ff","text-base":"#495b62ff","text-weak":"#526269ff","background-stronger":"#fafafaff","surface-raised-stronger-non-alpha":"#ffffffff","surface-raised-base-hover":"#eef0f0ff","icon-base":"#344443ff","icon-weak-base":"#c7c7c7ff","icon-warning-base":"#f9b13fff","icon-interactive-base":"#226b72ff","syntax-comment":"#5c5c5cff","syntax-string":"#198b43ff","syntax-keyword":"#c83d8bff","syntax-primitive":"#c83d8bff","syntax-property":"#d16427ff","syntax-type":"#5230c2ff","syntax-constant":"#007b80ff","syntax-punctuation":"#6f6f6fff","syntax-operator":"#6f6f6fff","syntax-regexp":"#6f6f6fff","syntax-info":"#8c1896ff","syntax-variable":"#171717ff","syntax-diff-add":"#198b43ff","syntax-diff-delete":"#b82d35ff","background-bg-base":"#ffffffff","overlay-simple-overlay-hover":"#14628c0e","overlay-simple-overlay-pressed":"#14628c19","background-bg-deep":"#f3f8fcff","background-bg-button-neutral":"#ffffffff","background-bg-layer-01":"#ffffffff","background-bg-layer-02":"#eef0f0ff","background-bg-layer-03":"#e8ebecff","background-bg-layer-04":"#dce1e3ff","text-text-base":"#182c35ff","text-text-muted":"#495b62ff","text-text-faint":"#526269ff","icon-icon-base":"#344443ff","icon-icon-muted":"#405a66ff","text-text-accent":"#226b72ff","text-text-accent-hover":"#005961ff","background-bg-accent":"#226b72ff","border-border-base":"#cbd9e3ff","border-border-muted":"#dfe7edff","border-border-strong":"#b3c1bcff","background-bg-code-path":"#e1f3f2ff","text-text-code-path":"#005d64ff","icon-icon-accent":"#226b72ff","icon-icon-accent-hover":"#005961ff","border-border-focus":"#226b72ff","text-text-code-accent":"#005d64ff"},"dark":{"text-stronger":"#f3f5efff","text-strong":"#f3f5efff","text-base":"#b7c3c0ff","text-weak":"#929f9cff","background-stronger":"#191d1dff","surface-raised-stronger-non-alpha":"#292f2fff","surface-raised-base-hover":"#293030ff","icon-base":"#d2dcdaff","icon-weak-base":"#343434ff","icon-warning-base":"#c78b05ff","icon-interactive-base":"#65d5dcff","syntax-comment":"#aeaeaeff","syntax-string":"#96e3a6ff","syntax-keyword":"#f799c6ff","syntax-primitive":"#f799c6ff","syntax-property":"#ffc1a4ff","syntax-type":"#9e99f7ff","syntax-constant":"#93e9f6ff","syntax-punctuation":"#707070ff","syntax-operator":"#707070ff","syntax-regexp":"#a0a0a0ff","syntax-info":"#facffeff","syntax-variable":"#edededff","syntax-diff-add":"#6bd586ff","syntax-diff-delete":"#f17471ff","background-bg-base":"#191d1dff","background-bg-deep":"#131717ff","background-bg-button-neutral":"#292f2fff","background-bg-layer-01":"#212727ff","background-bg-layer-02":"#293030ff","background-bg-layer-03":"#333c3cff","background-bg-layer-04":"#404a49ff","text-text-base":"#f3f5efff","text-text-muted":"#b7c3c0ff","text-text-faint":"#929f9cff","icon-icon-base":"#d2dcdaff","icon-icon-muted":"#a3b3b0ff","text-text-accent":"#65d5dcff","text-text-accent-hover":"#a2edf0ff","background-bg-accent":"#087780ff","border-border-base":"#35403fff","border-border-muted":"#2c3434ff","border-border-strong":"#526361ff","background-bg-code-path":"#173d40ff","text-text-code-path":"#98e4e6ff","icon-icon-accent":"#65d5dcff","icon-icon-accent-hover":"#a2edf0ff","border-border-focus":"#65d5dcff","text-text-code-accent":"#98e4e6ff"}}"##;

/// Bundled non-default theme `(id, name)` headers in `themes.json` picker order so saved theme
/// preferences and the Appearance picker render immediately while tokens stay unloaded.
const BUNDLED_HEADERS: &[(&str, &str)] = &[
    ("alabaster", "Alabaster"),
    ("amoled", "AMOLED"),
    ("aura", "Aura"),
    ("ayu", "Ayu"),
    ("carbonfox", "Carbonfox"),
    ("catppuccin", "Catppuccin"),
    ("catppuccin-frappe", "Catppuccin Frappe"),
    ("catppuccin-macchiato", "Catppuccin Macchiato"),
    ("cobalt2", "Cobalt2"),
    ("cursor", "Cursor"),
    ("cyberdream", "Cyberdream"),
    ("dracula", "Dracula"),
    ("dune", "Dune"),
    ("eink", "E-Ink"),
    ("espresso", "Espresso"),
    ("everforest", "Everforest"),
    ("flexoki", "Flexoki"),
    ("github", "GitHub"),
    ("gruvbox", "Gruvbox"),
    ("kanagawa", "Kanagawa"),
    ("lucent-orng", "Lucent Orng"),
    ("material", "Material"),
    ("matrix", "Matrix"),
    ("mercury", "Mercury"),
    ("modus", "Modus"),
    ("monokai", "Monokai"),
    ("nightowl", "Night Owl"),
    ("nord", "Nord"),
    ("one-dark", "One Dark"),
    ("onedarkpro", "One Dark Pro"),
    ("orng", "Orng"),
    ("osaka-jade", "Osaka Jade"),
    ("oxocarbon", "Oxocarbon"),
    ("palenight", "Palenight"),
    ("poimandres", "Poimandres"),
    ("rosepine", "Rose Pine"),
    ("sakura", "Sakura"),
    ("shadesofpurple", "Shades of Purple"),
    ("solarized", "Solarized"),
    ("synthwave84", "Synthwave '84"),
    ("tokyonight", "Tokyonight"),
    ("vercel", "Vercel"),
    ("vesper", "Vesper"),
    ("vscode", "VS Code"),
    ("witchhazel", "Witch Hazel"),
    ("zenburn", "Zenburn"),
];

enum CatalogState {
    Unloaded,
    Loading,
    Ready(Arc<str>),
    Failed,
}

enum CatalogEvent {
    /// Passive lookup while rendering/resolving a theme id (never retries `Failed`).
    Request,
    /// Explicit user action (opening Appearance or switching to a non-default theme): retries once
    /// from `Failed` after a transient network error.
    Retry,
    Loaded {
        raw: Arc<str>,
        entries: Vec<Arc<Info>>,
    },
    Failed,
}

enum CatalogEffect {
    None,
    Fetch,
    Publish(Vec<Arc<Info>>),
}

fn step(state: &mut CatalogState, event: CatalogEvent) -> CatalogEffect {
    match (state, event) {
        (s @ CatalogState::Unloaded, CatalogEvent::Request | CatalogEvent::Retry)
        | (s @ CatalogState::Failed, CatalogEvent::Retry) => {
            *s = CatalogState::Loading;
            CatalogEffect::Fetch
        }
        (s @ CatalogState::Loading, CatalogEvent::Loaded { raw, entries }) => {
            *s = CatalogState::Ready(raw);
            CatalogEffect::Publish(entries)
        }
        (s @ CatalogState::Loading, CatalogEvent::Failed) => {
            *s = CatalogState::Failed;
            CatalogEffect::None
        }
        _ => CatalogEffect::None,
    }
}

enum WakeState {
    Unregistered,
    PendingBeforeRegister,
    Registered(rune::Waker),
}

enum WakeEvent {
    Register(rune::Waker),
    Notify,
}

fn step_wake(state: &mut WakeState, event: WakeEvent) -> Option<rune::Waker> {
    match (std::mem::replace(state, WakeState::Unregistered), event) {
        (WakeState::Unregistered | WakeState::Registered(_), WakeEvent::Register(w)) => {
            *state = WakeState::Registered(w);
            None
        }
        (WakeState::PendingBeforeRegister, WakeEvent::Register(w)) => {
            let fire = w.clone();
            *state = WakeState::Registered(w);
            Some(fire)
        }
        (WakeState::Unregistered | WakeState::PendingBeforeRegister, WakeEvent::Notify) => {
            *state = WakeState::PendingBeforeRegister;
            None
        }
        (WakeState::Registered(w), WakeEvent::Notify) => {
            let fire = w.clone();
            *state = WakeState::Registered(w);
            Some(fire)
        }
    }
}

static CATALOG: Mutex<CatalogState> = Mutex::new(CatalogState::Unloaded);
static WAKE: Mutex<WakeState> = Mutex::new(WakeState::Unregistered);

fn default_oc2_tokens() -> Tokens {
    Tokens::Asset {
        json: AssetJson::Static(DEFAULT_OC2_JSON),
        read: RwLock::new(None),
    }
}

pub(super) fn initial_desktop() -> Vec<Arc<Info>> {
    std::iter::once(Arc::new(Info {
        id: DEFAULT.into(),
        name: "ArcNave".into(),
        source: ThemeSource::Bundled,
        tokens: default_oc2_tokens(),
    }))
    .chain(BUNDLED_HEADERS.iter().map(|&(id, name)| {
        Arc::new(Info {
            id: id.into(),
            name: name.into(),
            source: ThemeSource::Bundled,
            tokens: Tokens::Pending,
        })
    }))
    .collect()
}

pub(super) fn raw_bytes() -> usize {
    CATALOG.try_lock().ok().map_or(0, |s| match &*s {
        CatalogState::Ready(raw) => raw.len(),
        CatalogState::Unloaded | CatalogState::Loading | CatalogState::Failed => 0,
    })
}

pub(super) fn register_waker(waker: rune::Waker) {
    let fire = {
        let mut state = WAKE.lock().unwrap_or_else(PoisonError::into_inner);
        step_wake(&mut state, WakeEvent::Register(waker))
    };
    if let Some(w) = fire {
        w();
    }
}

fn wake_ui() {
    let fire = {
        let mut state = WAKE.lock().unwrap_or_else(PoisonError::into_inner);
        step_wake(&mut state, WakeEvent::Notify)
    };
    if let Some(w) = fire {
        w();
    }
}

pub(super) fn ensure_loaded() {
    let effect = {
        let mut state = CATALOG.lock().unwrap_or_else(PoisonError::into_inner);
        step(&mut state, CatalogEvent::Request)
    };
    if matches!(effect, CatalogEffect::Fetch) {
        spawn_fetch();
    }
}

pub(super) fn retry_load() {
    let effect = {
        let mut state = CATALOG.lock().unwrap_or_else(PoisonError::into_inner);
        step(&mut state, CatalogEvent::Retry)
    };
    if matches!(effect, CatalogEffect::Fetch) {
        spawn_fetch();
    }
}

fn spawn_fetch() {
    let started = opencode_kit::async_task::spawn_async_background("web-themes", async move {
        let fetched = opencode_kit::client::Server::anonymous("")
            .get_bytes_with_limit(THEMES_URL, MAX_THEMES_JSON_BYTES)
            .await
            .ok()
            .and_then(|bytes| String::from_utf8(bytes).ok())
            .and_then(|text| {
                let raw: Arc<str> = Arc::from(text);
                let entries = parse_fetched(Arc::clone(&raw))?;
                Some((raw, entries))
            });
        let event = match fetched {
            Some((raw, entries)) => CatalogEvent::Loaded { raw, entries },
            None => CatalogEvent::Failed,
        };
        let effect = {
            let mut state = CATALOG.lock().unwrap_or_else(PoisonError::into_inner);
            step(&mut state, event)
        };
        if let CatalogEffect::Publish(entries) = effect {
            apply_loaded_catalog(entries);
            GENERATION.fetch_add(1, Ordering::Release);
            crate::palette::prune_stale();
            wake_ui();
        }
    });
    if started.is_err() {
        let mut state = CATALOG.lock().unwrap_or_else(PoisonError::into_inner);
        drop(step(&mut state, CatalogEvent::Failed));
    }
}

fn skip_ws(s: &str, pos: usize) -> Option<usize> {
    let tail = s.get(pos..)?;
    Some(pos + (tail.len() - tail.trim_start().len()))
}

fn parse_fetched(raw: Arc<str>) -> Option<Vec<Arc<Info>>> {
    let s: &str = raw.as_ref();
    let after_open = s.trim_start().strip_prefix('[')?;
    let mut pos = s.len() - after_open.len();
    let mut list: Vec<(Head, Range<usize>)> = Vec::new();
    loop {
        pos = skip_ws(s, pos)?;
        let rest = s.get(pos..)?;
        if let Some(after_close) = rest.strip_prefix(']') {
            if !after_close.trim().is_empty() {
                return None;
            }
            break;
        }
        if rest.is_empty() {
            return None;
        }
        if !list.is_empty() {
            let after_comma = rest.strip_prefix(',')?;
            pos = skip_ws(s, s.len() - after_comma.len())?;
        }
        let rest = s.get(pos..)?;
        let mut one = serde_json::Deserializer::from_str(rest).into_iter::<Head>();
        let head = match one.next() {
            Some(Ok(head)) => head,
            Some(Err(_)) | None => return None,
        };
        let len = one.byte_offset();
        let end = pos.checked_add(len)?;
        if len == 0 || s.get(pos..end).is_none() {
            return None;
        }
        list.push((head, pos..end));
        pos = end;
    }
    if list.is_empty() {
        return None;
    }
    let asset = |range| Tokens::Asset {
        json: AssetJson::Fetched {
            raw: Arc::clone(&raw),
            range,
        },
        read: RwLock::new(None),
    };
    let default = list
        .iter()
        .find(|(h, _)| h.id == DEFAULT)
        .map_or_else(default_oc2_tokens, |(_, range)| asset(range.clone()));
    Some(
        std::iter::once(Arc::new(Info {
            id: DEFAULT.into(),
            name: "ArcNave".into(),
            source: ThemeSource::Bundled,
            tokens: default,
        }))
        .chain(
            list.into_iter()
                .filter(|(h, _)| h.id != DEFAULT)
                .map(|(h, range)| {
                    Arc::new(Info {
                        id: h.id,
                        name: h.name,
                        source: ThemeSource::Bundled,
                        tokens: asset(range),
                    })
                }),
        )
        .collect(),
    )
}

fn apply_loaded_catalog(loaded: Vec<Arc<Info>>) {
    let prev = {
        let mut guard = LIST.write().unwrap_or_else(PoisonError::into_inner);
        let existing = guard.as_deref();
        let mut merged: Vec<Arc<Info>> =
            Vec::with_capacity(loaded.len() + existing.map_or(0, <[Arc<Info>]>::len));
        for info in loaded {
            let pick = existing
                .and_then(|cur| {
                    cur.iter()
                        .find(|t| t.id == info.id && matches!(t.tokens, Tokens::Given(_)))
                })
                .map_or(info, Arc::clone);
            merged.push(pick);
        }
        if let Some(cur) = existing {
            for info in cur {
                if !merged.iter().any(|m| m.id == info.id) {
                    merged.push(Arc::clone(info));
                }
            }
        }
        guard.replace(Arc::from(merged.into_boxed_slice()))
    };
    drop(prev);
}
