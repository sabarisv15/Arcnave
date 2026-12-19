//! Shared muted-tab and unsent-draft indicator helpers for sidebar rows, tabs, and pinned items.

use opencode_kit::servers::ServerKey;
use rune_kit::shell::TabItemStatus;

use super::*;
use opencode_i18n::t;

/// Display-only check for non-whitespace composer draft text on an existing inactive session.
/// Read strictly untracked and O(1) without decompressing settled drafts (`draft_first_line`).
pub(crate) fn session_has_draft(s: &App, server: &ServerKey, session_id: &str, active: bool) -> bool {
    if active || session_id.starts_with("draft_") { return false; }
    let r = s.kernel.slots.untracked(&crate::restore::RESTORE);
    let active_server = s.checkout.active_untracked();
    if r.shown.as_deref() == Some(session_id) && r.shown_server().map_or(server == active_server, |sv| sv == server) {
        return s.settings_open() && !rune::Tracked::untracked(&s.composer).text.trim().is_empty();
    }
    if r.draft_first_line(session_id).is_none() { return false; }
    r.draft_owner(session_id).map_or(server == active_server, |owner| owner == server)
}

pub(crate) fn draft_mark(p: &Pal) -> El {
    icon(&crate::view::tab_strip::DRAFT_PENCIL, 12.0).key("unsent-draft").color(p.icon_faint).help(t!("rune.sidebar.unsentDraft"))
}

/// Narrow untracked draft-indicator stamp for titlebar and tab-strip cache gates: reads
/// `s.composer` only while Settings covers a session so active typing never invalidates.
pub(crate) fn draft_stamp(s: &App) -> (u64, bool) {
    let r = s.kernel.slots.untracked(&crate::restore::RESTORE);
    let shown_under_settings = s.settings_open()
        && r.shown.as_deref().is_some_and(|sh| !sh.starts_with("draft_"))
        && !rune::Tracked::untracked(&s.composer).text.trim().is_empty();
    (r.parked_drafts_version(), shown_under_settings)
}

/// Whether any inactive existing session tab in `indices` has unsent composer draft text.
pub(crate) fn any_hidden_tab_draft(s: &App, indices: &[usize]) -> bool {
    let current = if s.settings_open() { None } else { s.current_tab_str() };
    indices.iter().any(|&i| {
        s.tabs.get(i).is_some_and(|t| {
            !t.is_draft() && current != Some(t.uid_str()) && session_has_draft(s, &t.server, &t.id, false)
        })
    })
}

/// Compact corner pencil badge for icon-only, compressed horizontal, and horizontal pinned tabs.
/// Inert and a11y-hidden so it never steals clicks, drags, or close targets.
pub(crate) fn corner_draft_badge(p: &Pal) -> El {
    el().key("draft-corner")
        .size(12.0, 12.0)
        .radius(6.0)
        .fill(p.bg_deep)
        .center()
        .inert()
        .a11y_hidden()
        .child(icon(&crate::view::tab_strip::DRAFT_PENCIL, 9.0).color(p.icon_muted))
}

pub(crate) fn muted_mark(p: &Pal) -> El {
    // `MutedIcon`, tab-nav.tsx.
    static BELL: Icon = Icon {
    name: "lucide-bell", view: 24.0,
    body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.268 21a2 2 0 0 0 3.464 0" /> <path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326" /></g>"#,
};
    icon(&BELL, 14.0).key("muted").color(p.icon_faint).help(t!("sidebar.recent.muted"))
}

/// Accessible description combining underlying status, muted state, and unsent-draft state.
pub(crate) fn row_description(mark: Option<TabItemStatus>, muted: bool, has_draft: bool) -> String {
    let words = super::super::tab_strip::tab_words();
    let status = match mark {
        Some(TabItemStatus::Busy) => Some(words.busy),
        Some(TabItemStatus::Attention) => Some(words.attention),
        Some(TabItemStatus::Unread) => Some(words.unread),
        Some(TabItemStatus::Failed) => Some(words.failed),
        Some(TabItemStatus::Saved) => Some(words.saved),
        None => None,
    };
    let mut parts = [""; 3];
    let mut n = 0;
    if let Some(st) = status { parts[n] = st; n += 1; }
    if muted { parts[n] = t!("sidebar.recent.muted"); n += 1; }
    if has_draft { parts[n] = t!("rune.sidebar.unsentDraft"); n += 1; }
    parts[..n].join(", ")
}

/// Accessible description for a muted `role("tab")`: preserves both `"Muted"` and any underlying
/// status (`Needs attention`, `Unread`, `Failed`, `Working`) that the muted bell replaced visually.
pub(crate) fn muted_description(mark: Option<TabItemStatus>) -> String { row_description(mark, true, false) }

/// The kit's decorated element wraps the entire tab. Reserve a column beside the
/// pill so its title and close button keep their own space.
pub(crate) fn marked_slot(slot: El, mark: El, status: Option<TabItemStatus>) -> El {
    slot.description(muted_description(status))
        .pr(22.0)
        .child(el().pin(None, Some(0.0), Some(4.0), Some(0.0)).w(16.0).center().child(mark))
}

/// Which browser pages you hear, as a stamp (`App::note_browser_heard`).
pub(crate) static HEARD: opencode_kernel::Slot<u64> = opencode_kernel::Slot::new();

/// A speaker drawn like the other 16 pt outline icons.
pub(crate) static SPEAKER: Icon = Icon {
    name: "lucide-volume-2", view: 24.0,
    body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z" /> <path d="M16 9a5 5 0 0 1 0 6" /> <path d="M19.364 18.364a9 9 0 0 0 0-12.728" /></g>"#,
};

/// A speaker on a session's row while you hear one of its browser pages: pressing it opens the
/// session on that page.
pub(crate) fn speaker_mark(p: &Pal, id: u64) -> El {
    let label = t!("rune.browser.audio.playing");
    row().key("speaker").role("button").label(label).help(label).focusable(true)
        .size(16.0, 16.0).center().radius(4.0).focus_inset(p).hover(p.hover).press(p.pressed)
        .on_press(move |s: &mut App, tx: &mut Tx| s.reveal_browser_tab(id, tx))
        .child(icon(&SPEAKER, 14.0).color(p.icon_muted))
}

pub(crate) const fn slot_marks_pad(muted: bool, has_draft: bool) -> f32 {
    match (muted, has_draft) { (true, true) => 40.0, (true, false) | (false, true) => 22.0, (false, false) => 0.0 }
}

pub(crate) fn decorate_slot_marks(slot: El, p: &Pal, muted: bool, has_draft: bool, status: Option<TabItemStatus>) -> El {
    if !muted && !has_draft { return slot; }
    let mut slot = slot.description(row_description(status, muted, has_draft)).pr(slot_marks_pad(muted, has_draft));
    if has_draft {
        let end = if muted { 22.0 } else { 4.0 };
        slot = slot.child(el().key("draft-slot").pin(None, Some(0.0), Some(end), Some(0.0)).w(16.0).center().child(draft_mark(p)));
    }
    if muted {
        slot = slot.child(el().key("muted-slot").pin(None, Some(0.0), Some(4.0), Some(0.0)).w(16.0).center().child(muted_mark(p)));
    }
    slot
}
