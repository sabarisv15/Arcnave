//! Desktop's icons the core panels draw that the theme's set doesn't name: the review toolbar's
//! file arrows and its segmented controls' marks (`review-arrow-left`, `review-arrow-right`,
//! `review-unified`, `review-split`, `review-expand-lines`, `review-collapse-lines`,
//! `select-chevron`), under the names plugins pass to `ui.icon` and `ui.segmented`.

use rune::Icon;

static ARROW_LEFT: Icon = Icon { name: "review-arrow-left", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m12 19-7-7 7-7" /> <path d="M19 12H5" /></g>"# };
static ARROW_RIGHT: Icon = Icon { name: "review-arrow-right", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14" /> <path d="m12 5 7 7-7 7" /></g>"# };
static UNIFIED: Icon = Icon { name: "review-unified", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2" /> <path d="M3 12h18" /></g>"# };
static SPLIT: Icon = Icon { name: "review-split", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2" /> <path d="M12 3v18" /></g>"# };
static EXPAND_LINES: Icon = Icon { name: "review-expand-lines", view: 24.0, body: r#"<path d="M4 12h16 M9 6l3-3 3 3 M9 18l3 3 3-3" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>"# };
static COLLAPSE_LINES: Icon = Icon { name: "review-collapse-lines", view: 24.0, body: r#"<path d="M4 12h16 M9 3l3 3 3-3 M9 21l3-3 3 3" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>"# };

/// select-v2's chevron (`ChevronDown`, turned to point down).
static SELECT_CHEVRON: Icon = Icon { name: "select-chevron", view: 24.0, body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6" /></g>"# };

const ALL: [&Icon; 7] = [&ARROW_LEFT, &ARROW_RIGHT, &UNIFIED, &SPLIT, &EXPAND_LINES, &COLLAPSE_LINES, &SELECT_CHEVRON];

/// The icon named `name`, if it is one of these.
pub fn named(name: &str) -> Option<&'static Icon> {
    ALL.iter().copied().find(|i| i.name == name)
}
