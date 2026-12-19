//! `icon-lab` monochrome glyphs, `8 pt` corner status pip icons, and notched `22 pt` tile frame
//! silhouettes for timeline event tiles.
//!
//! `Kind::Mono` bodies, `currentColor` only, zero `<mask>`, zero `#hex`.

use rune::Icon;

use super::TileKind;

pub static ANTENNA_TWIN_O_14: Icon = Icon { name: "tiles-antenna-twin-14", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 10v3" /> <path d="M6 6v11" /> <path d="M10 3v18" /> <path d="M14 8v7" /> <path d="M18 5v13" /> <path d="M22 10v3" /></g>"# };

pub static BOLT_SF_F_14: Icon = Icon { name: "tiles-bolt-sf-filled-14", view: 24.0, body: r#"<path d="M14 2 4 14h7l-1 8 10-12h-7Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>"# };

pub static PROMPT_O_14: Icon = Icon { name: "tiles-prompt-14", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 9a2 2 0 0 1-2 2H6l-4 4V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2z" /> <path d="M18 9h2a2 2 0 0 1 2 2v11l-4-4h-6a2 2 0 0 1-2-2v-1" /></g>"# };

pub static SHIELD_CHECK_O_14: Icon = Icon { name: "tiles-shield-check-14", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" /></g>"# };

pub static IMAGE_O_14: Icon = Icon { name: "tiles-image-14", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2" ry="2" /> <circle cx="9" cy="9" r="2" /> <path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21" /></g>"# };

pub static VIDEO_O_14: Icon = Icon { name: "tiles-video-14", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m16 13 5.223 3.482a.5.5 0 0 0 .777-.416V7.87a.5.5 0 0 0-.752-.432L16 10.5" /> <rect x="2" y="6" width="14" height="12" rx="2" /></g>"# };

pub static INFO_O_14: Icon = Icon { name: "tiles-info-14", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10" /> <path d="M12 16v-4" /> <path d="M12 8h.01" /></g>"# };

pub(super) static RUN_RING: Icon = Icon {
    name: "tiles-pip-running-ring",
    view: 8.0,
    body: r#"<circle cx="4" cy="4" r="3.25" fill="none" stroke="currentColor" stroke-width="1.5"/>"#,
};

pub(super) static RUN_ARC: Icon = Icon {
    name: "tiles-pip-running-arc",
    view: 8.0,
    body: r#"<path d="M4 0.75A3.25 3.25 0 0 1 6.815 5.625" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>"#,
};

pub(super) static DONE_CHECK: Icon = Icon { name: "tiles-pip-done-check", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5" /></g>"# };

pub(super) static UPDATE_RING: Icon = Icon {
    name: "tiles-pip-updated-ring",
    view: 8.0,
    body: r#"<circle cx="4" cy="4" r="2.75" fill="none" stroke="currentColor" stroke-width="1.35"/><circle cx="4" cy="4" r="1.1" fill="currentColor"/>"#,
};

/// Bottom-right corner notch geometry for a `22 x 22` (`rx = 6.5`) tile carrying a corner badge,
/// keeping a `1.5 pt` transparent clearance gap on any underlying hover, popover, or card surface.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Cutout {
    /// `8 pt` circular badge at `(20, 20)` (`R = 5.5` circular notch).
    Pip,
    /// `5 pt` circular `SoftDot` at `(20, 20)` (`R = 4.0` circular notch).
    Dot,
    /// `5 x 5` rounded-square `Stopped` mark at `(20, 20)` (`[16, 24]^2`, `r = 2.2` notch).
    Stop,
    /// `6.25 x 6.25` 2x2 micro-grid at `(19.75, 19.75)` (`[15.125, 24.375]^2`, `r = 2.6` notch).
    Grid2,
}

static TILE_FILL_PIP: Icon = Icon {
    name: "tiles-fill-cut-pip",
    view: 22.0,
    body: r#"<path fill="currentColor" d="M6.5 0H15.5A6.5 6.5 0 0 1 22 6.5V14.877A5.5 5.5 0 0 0 14.877 22H6.5A6.5 6.5 0 0 1 0 15.5V6.5A6.5 6.5 0 0 1 6.5 0Z"/>"#,
};
static TILE_BORDER_PIP: Icon = Icon {
    name: "tiles-border-cut-pip",
    view: 22.0,
    body: r#"<path fill="none" stroke="currentColor" stroke-width="1" stroke-linecap="round" d="M21.5 14.191V6.5A6 6 0 0 0 15.5 0.5H6.5A6 6 0 0 0 0.5 6.5V15.5A6 6 0 0 0 6.5 21.5H14.191"/>"#,
};

static TILE_FILL_DOT: Icon = Icon {
    name: "tiles-fill-cut-dot",
    view: 22.0,
    body: r#"<path fill="currentColor" d="M6.5 0H15.5A6.5 6.5 0 0 1 22 6.5V15.5A6.5 6.5 0 0 1 21.924 16.493A4 4 0 0 0 16.493 21.924A6.5 6.5 0 0 1 15.5 22H6.5A6.5 6.5 0 0 1 0 15.5V6.5A6.5 6.5 0 0 1 6.5 0Z"/>"#,
};
static TILE_BORDER_DOT: Icon = Icon {
    name: "tiles-border-cut-dot",
    view: 22.0,
    body: r#"<path fill="none" stroke="currentColor" stroke-width="1" stroke-linecap="round" d="M21.495 15.755A6 6 0 0 0 21.5 15.5V6.5A6 6 0 0 0 15.5 0.5H6.5A6 6 0 0 0 0.5 6.5V15.5A6 6 0 0 0 6.5 21.5H15.5A6 6 0 0 0 15.755 21.495"/>"#,
};

static TILE_FILL_STOP: Icon = Icon {
    name: "tiles-fill-cut-stop",
    view: 22.0,
    body: r#"<path fill="currentColor" d="M6.5 0H15.5A6.5 6.5 0 0 1 22 6.5V15.5A6.5 6.5 0 0 1 21.981 16H18.2A2.2 2.2 0 0 0 16 18.2V21.981A6.5 6.5 0 0 1 15.5 22H6.5A6.5 6.5 0 0 1 0 15.5V6.5A6.5 6.5 0 0 1 6.5 0Z"/>"#,
};
static TILE_BORDER_STOP: Icon = Icon {
    name: "tiles-border-cut-stop",
    view: 22.0,
    body: r#"<path fill="none" stroke="currentColor" stroke-width="1" stroke-linecap="round" d="M21.5 15.5V6.5A6 6 0 0 0 15.5 0.5H6.5A6 6 0 0 0 0.5 6.5V15.5A6 6 0 0 0 6.5 21.5H15.5"/>"#,
};

static TILE_FILL_GRID2: Icon = Icon {
    name: "tiles-fill-cut-grid2",
    view: 22.0,
    body: r#"<path fill="currentColor" d="M6.5 0H15.5A6.5 6.5 0 0 1 22 6.5V15.125H17.725A2.6 2.6 0 0 0 15.125 17.725V22H6.5A6.5 6.5 0 0 1 0 15.5V6.5A6.5 6.5 0 0 1 6.5 0Z"/>"#,
};
static TILE_BORDER_GRID2: Icon = Icon {
    name: "tiles-border-cut-grid2",
    view: 22.0,
    body: r#"<path fill="none" stroke="currentColor" stroke-width="1" stroke-linecap="round" d="M21.5 14.625V6.5A6 6 0 0 0 15.5 0.5H6.5A6 6 0 0 0 0.5 6.5V15.5A6 6 0 0 0 6.5 21.5H14.625"/>"#,
};

impl Cutout {
    pub(super) const fn fill_icon(self) -> &'static Icon {
        match self {
            Self::Pip => &TILE_FILL_PIP,
            Self::Dot => &TILE_FILL_DOT,
            Self::Stop => &TILE_FILL_STOP,
            Self::Grid2 => &TILE_FILL_GRID2,
        }
    }

    pub(super) const fn border_icon(self) -> &'static Icon {
        match self {
            Self::Pip => &TILE_BORDER_PIP,
            Self::Dot => &TILE_BORDER_DOT,
            Self::Stop => &TILE_BORDER_STOP,
            Self::Grid2 => &TILE_BORDER_GRID2,
        }
    }
}

pub fn glyph_of(kind: TileKind) -> &'static Icon {
    match kind {
        TileKind::Subagent => &ANTENNA_TWIN_O_14,
        TileKind::Script => &BOLT_SF_F_14,
        TileKind::Shell => &PROMPT_O_14,
        TileKind::Rule => &SHIELD_CHECK_O_14,
        TileKind::Image => &IMAGE_O_14,
        TileKind::Video => &VIDEO_O_14,
        TileKind::Info => &INFO_O_14,
    }
}
