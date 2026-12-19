use super::*;
use crate::message_nav::MESSAGE_NAV;
use opencode_kit::model::{Message, Part, user_files};

static LIST: Icon = Icon {
    name: "lucide-list", view: 24.0,
    body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12h.01" /> <path d="M3 18h.01" /> <path d="M3 6h.01" /> <path d="M8 12h13" /> <path d="M8 18h13" /> <path d="M8 6h13" /></g>"#,
};
static WEB: Icon = Icon {
    name: "lucide-globe", view: 24.0,
    body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10" /> <path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20" /> <path d="M2 12h20" /></g>"#,
};
static FILE: Icon = Icon {
    name: "lucide-file-text", view: 24.0,
    body: r#"<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" /> <path d="M14 2v4a2 2 0 0 0 2 2h4" /> <path d="M10 9H8" /> <path d="M16 13H8" /> <path d="M16 17H8" /></g>"#,
};

use opencode_kit::model::{Attachment, ToolStatus};

#[derive(Default)]
struct Sources {
    query: String,
    pages: std::collections::HashMap<String, usize>,
    snippets: std::collections::HashMap<String, String>,
    web: Vec<(String, String)>,
    files: Vec<Attachment>,
}

impl Sources {
    fn add(&mut self, url: &str, title: &str) {
        if !(url.starts_with("https://") || url.starts_with("http://"))
            || url.contains(char::is_whitespace)
        {
            return;
        }
        let Some((_, key, _)) = session_view::sources_chip::page(url) else {
            return;
        };
        if let Some(index) = self.pages.get(&key) {
            let entry = &mut self.web[*index];
            if entry.1.is_empty() {
                entry.1 = title.to_owned();
            }
        } else {
            self.pages.insert(key, self.web.len());
            self.web.push((url.to_owned(), title.to_owned()));
        }
    }
    fn collect(s: &App, id: &str) -> Self {
        let mut data = Self::default();
        if let Some(t) = s.transcripts.get(id) {
            let selected = s.kernel.slots.get(&MESSAGE_NAV).sources_prompt.as_deref();
            let focus = t
                .messages
                .iter()
                .position(|m| matches!(m, Message::User {id, ..} if Some(id.as_str()) == selected));
            let messages = match focus {
                Some(start) => {
                    let tail = &t.messages[start..];
                    let end = tail
                        .iter()
                        .skip(1)
                        .position(|m| matches!(m, Message::User { .. }))
                        .map_or(tail.len(), |n| n + 1);
                    &tail[..end]
                }
                None => &t.messages[..],
            };
            for msg in messages {
                match msg {
                    Message::User { id, .. } => data.files.extend(user_files(id).iter().cloned()),
                    Message::Assistant(a) => {
                        for part in &a.parts {
                            match part {
                                Part::Tool(tool) => {
                                    data.files.extend(tool.files().iter().cloned());
                                    if !matches!(tool.status, ToolStatus::Completed) {
                                        continue;
                                    }
                                    match tool.name.as_str() {
                                        "websearch" => {
                                            if let Some(out) = tool.payload.output(&tool.status) {
                                                if let Some(query) =
                                                    tool.payload.summary().input.query()
                                                {
                                                    data.query = query.to_owned();
                                                }
                                                let mut current = None;
                                                for line in out.lines() {
                                                    if let Some((title, url)) = line
                                                        .strip_prefix("## [")
                                                        .and_then(|v| v.strip_suffix(')'))
                                                        .and_then(|v| v.rsplit_once("]("))
                                                    {
                                                        data.add(url, title);
                                                        current = Some(url);
                                                    } else if let Some(url) = current {
                                                        let line = line
                                                            .trim()
                                                            .trim_start_matches("Text: ")
                                                            .trim();
                                                        if line.is_empty()
                                                            || [
                                                                "URL:",
                                                                "Published:",
                                                                "Author:",
                                                                "Date:",
                                                            ]
                                                            .iter()
                                                            .any(|s| line.starts_with(*s))
                                                        {
                                                            continue;
                                                        }
                                                        let snippet = data
                                                            .snippets
                                                            .entry(url.to_owned())
                                                            .or_default();
                                                        if snippet.len() < 480 {
                                                            if !snippet.is_empty() {
                                                                snippet.push(' ');
                                                            }
                                                            snippet.extend(line.chars().take(400));
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                        "webfetch" => {
                                            if let Some(url) = tool.payload.summary().input.url() {
                                                data.add(url, "");
                                            }
                                        }
                                        _ => {}
                                    }
                                }
                                Part::Text { text } => text.with_str(|value| {
                                    for link in value.split([' ', '\n', '\t', '(', '<', '"']) {
                                        data.add(
                                            link.trim_end_matches([')', '>', '.', ',', ']']),
                                            "",
                                        );
                                    }
                                }),
                                _ => {}
                            }
                        }
                    }
                    _ => {}
                }
            }
        }
        data
    }
}

fn excerpt(raw: &str) -> String {
    let mut text = String::new();
    let mut rest = raw;
    while let Some((before, tail)) = rest.split_once('[') {
        text.push_str(before.trim_end_matches('!'));
        let Some((label, target)) = tail.split_once("](") else {
            text.push('[');
            rest = tail;
            continue;
        };
        if !before.ends_with('!') && !label.eq_ignore_ascii_case("download image") {
            text.push_str(label);
        }
        rest = target.split_once(')').map_or("", |(_, after)| after);
    }
    text.push_str(rest);
    text.replace(['*', '#'], "")
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
}

fn links(s: &App, p: &Pal, data: &Sources) -> El {
    let mut list = col().w_full().gap(7.0);
    if !data.query.is_empty() {
        list = list.child(
            text(format!("Results for \"{}\"", data.query))
                .font(UI_SMALL)
                .color(p.muted)
                .px(10.0)
                .py(4.0)
                .truncate(),
        );
    }
    for (i, (url, title)) in data.web.iter().enumerate() {
        let host = url
            .split_once("://")
            .map_or("", |(_, v)| v.split(['/', '?', '#']).next().unwrap_or(""));
        let site = host.strip_prefix("www.").unwrap_or(host);
        let link = url.clone();
        let desc = data.snippets.get(url).filter(|v| !v.is_empty());
        let body = col()
            .grow(1.0)
            .shrink()
            .min_w(0.0)
            .child(text(site).font(UI_SMALL).color(p.muted).truncate())
            .child(
                text(if title.is_empty() { url } else { title })
                    .font(UI_MED)
                    .color(p.text)
                    .wrap()
                    .max_lines(2)
                    .w_full(),
            )
            .children(desc.map(|v| {
                text(excerpt(v))
                    .font(UI_MED)
                    .color(p.muted)
                    .wrap()
                    .max_lines(4)
                    .w_full()
            }));
        list = list.child(
            row()
                .key(format!("web-links-{i}"))
                .w_full()
                .px(9.0)
                .py(5.0)
                .gap(6.0)
                .radius(7.0)
                .role("button")
                .label(url)
                .help(url.clone())
                .hover(p.hover)
                .focus_inset(p)
                .child(session_view::sources_chip::site_icon(s, p, site, host).mt(1.0))
                .child(body)
                .on_press(move |_: &mut App, tx: &mut Tx| {
                    crate::open_in::open_external(tx, &link);
                }),
        );
    }
    col()
        .key(format!("web-results-{}", data.query))
        .w_full()
        .max_h(275.0)
        .scroll(rune::ScrollSpec {
            stick_bottom: false,
        })
        .child(list)
        .scroll_bar_styled(opencode_ui::scroller::native_bar(p))
}

fn next_page(p: &Pal, count: usize, start: usize, limit: usize, key: &str) -> Option<El> {
    if count <= limit {
        return None;
    }
    let next = if start + limit >= count {
        0
    } else {
        start + limit
    };
    let label = if next == 0 {
        "Back to first"
    } else {
        "Show next"
    };
    Some(
        row()
            .key(format!("{key}-next"))
            .role("button")
            .label(label)
            .w_full()
            .h(28.0)
            .px(7.0)
            .center_y()
            .hover(p.hover)
            .child(text(label).font(UI_SMALL).color(p.text))
            .on_press(move |s: &mut App, _: &mut Tx| {
                s.kernel.slots.get_mut(&MESSAGE_NAV).sources_offset = next
            }),
    )
}

pub(super) fn view(s: &App, p: &Pal, id: &str, wide: bool) -> El {
    let nav = s.kernel.slots.get(&MESSAGE_NAV);
    let layer =
        col()
            .key("sources-rail")
            .paint_order(4)
            .pin(Some(0.0), Some(50.0), Some(0.0), None);
    // Header flyouts own the right rail until dismissed. Keep the parent reserve
    // unchanged so opening a menu never reflows the answer or the composer.
    let overlay = &s.plugins.overlay;
    let header_menu = s.kernel.slots.get(&crate::panels::SIDE).menu.is_open()
        || s.kernel.slots.get(&crate::session_menu::MENUS).on.as_ref()
            == Some(&crate::session_menu::Target::on(
                s.checkout.active_untracked(),
                id,
                crate::session_menu::Spot::Header,
            ))
        || overlay.popover_open("details", "main")
        || overlay.popover_open("context", "usage");
    if header_menu || (!wide && !nav.sources_popup) {
        return layer.h(0.0);
    }
    let layer = if wide {
        layer
    } else {
        layer.pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0)).child(
            el().key("sources-dismiss")
                .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
                .on_press(|s: &mut App, _: &mut Tx| {
                    let nav = s.kernel.slots.get_mut(&MESSAGE_NAV);
                    nav.sources_popup = false;
                    nav.export_preview = None;
                }),
        )
    };
    if let Some((session, name, content)) = &nav.export_preview && session == id {
        let close = |s: &mut App, _: &mut Tx| {
            let nav = s.kernel.slots.get_mut(&MESSAGE_NAV);
            nav.export_preview = None;
            nav.sources_popup = false;
        };
        let layer = if wide {
            layer.pin(None, Some(50.0), Some(0.0), Some(0.0)).w(321.0)
        } else { layer };
        return layer.child(col().key("output-preview")
            .pin(None, Some(if wide {14.0} else {48.0}), Some(14.0), Some(14.0))
            .w(if wide {293.0} else {306.0}).padding(12.0).gap(12.0)
            .fill(p.bg_base).border(1.0,p.border).radius(12.0)
            .on_key(move |s: &mut App, ev, tx: &mut Tx| {
                if ev.key != rune::Key::Escape { return false; }
                close(s,tx);
                true
            })
            .child(row().w_full().center_y().gap(6.0)
                .child(icon(&FILE,16.0).color(p.icon))
                .child(text(name.clone()).font(UI_MED).color(p.text).grow(1.0).min_w(0.0).truncate().help(name.clone()))
                .child(el().size(28.0,28.0).center().radius(6.0).hover(p.hover).role("button")
                    .label("Close preview").focusable(true).on_press(close).child(icon(&ic::CLOSE,16.0).color(p.icon))))
            .child(col().key(format!("preview-body-{name}")).w_full().min_h(0.0).justify_start()
                .scroll(rune::ScrollSpec {stick_bottom:false}).scroll_bar_styled(opencode_ui::scroller::native_bar(p))
                .child(text(content.trim().to_owned()).font(opencode_ui::style::MD).color(p.text).w_full().wrap_anywhere()))
            .child(el().grow(1.0)));
    }
    let data = Sources::collect(s, id);
    let mut card = col()
        .key("sources-card")
        .pin(
            None,
            Some(if wide { 14.0 } else { 47.0 }),
            Some(if wide { 14.0 } else { 96.0 }),
            None,
        )
        .w(if wide { 293.0 } else { 306.0 })
        .focusable(!wide)
        .tab_index(-1)
        .no_focus_ring()
        .on_key(|s: &mut App, ev, tx: &mut Tx| {
            if ev.key != rune::Key::Escape || !s.kernel.slots.get(&MESSAGE_NAV).sources_popup {
                return false;
            }
            s.kernel.slots.get_mut(&MESSAGE_NAV).sources_popup = false;
            tx.focus_when_shown("sources-toggle", true);
            true
        })
        .padding(5.0)
        .fill(if p.dark { p.layer1 } else { Color::WHITE })
        .border(1.0, p.border_muted)
        .radius(12.0)
        .child(
            row()
                .key("sources-heading")
                .role("button")
                .label("Sources")
                .h(34.0)
                .w_full()
                .px(7.0)
                .center_y()
                .radius(7.0)
                .hover(p.hover)
                .child(text("Sources").font(UI_MED).color(p.muted).grow(1.0))
                .child(icon(&ic::CHEVRON_DOWN, 14.0).color(p.muted).icon_rotation(
                    if nav.sources_hidden {
                        -std::f32::consts::FRAC_PI_2
                    } else {
                        0.0
                    },
                ))
                .on_press(|s: &mut App, _: &mut Tx| {
                    let nav = s.kernel.slots.get_mut(&MESSAGE_NAV);
                    nav.sources_hidden = !nav.sources_hidden;
                }),
        );
    if !nav.sources_hidden {
        if data.web.is_empty() && data.files.is_empty() {
            card = card.child(
                row().w_full().px(7.0).h(33.0).center_y().child(
                    text("Cited sources from search will appear here.")
                        .font(UI_MED)
                        .color(p.faint)
                        .truncate(),
                ),
            );
        }
        for (name, glyph, count) in [
            ("Web", &WEB, data.web.len()),
            ("Files", &FILE, data.files.len()),
        ] {
            if count == 0 {
                continue;
            }
            if name == "Web" {
                card = card.child(links(s, p, &data));
                continue;
            }
            let expanded = nav
                .sources_section
                .map_or(name == "Web", |section| section == name);
            let mut line = row()
                .key(name)
                .w_full()
                .h(33.0)
                .px(7.0)
                .gap(7.0)
                .center_y()
                .radius(7.0)
                .child(icon(glyph, 15.0).color(p.text))
                .child(text(name).font(UI_MED).color(p.text).grow(1.0))
                .child(text(count.to_string()).font(UI_MED).color(p.muted));
            if count > 0 {
                line = line
                    .role("button")
                    .label(name)
                    .hover(p.hover)
                    .child(icon(&ic::CHEVRON_DOWN, 12.0).color(p.muted).icon_rotation(
                        if expanded {
                            0.0
                        } else {
                            -std::f32::consts::FRAC_PI_2
                        },
                    ))
                    .on_press(move |s: &mut App, _: &mut Tx| {
                        let nav = s.kernel.slots.get_mut(&MESSAGE_NAV);
                        nav.sources_section = Some(if expanded { "" } else { name });
                        nav.sources_offset = 0;
                    });
            }
            card = card.child(line);
            if expanded && count > 0 {
                let start = if nav.sources_offset < count {
                    nav.sources_offset
                } else {
                    0
                };
                {
                    for f in data.files.iter().skip(start).take(7) {
                        card = card.child(
                            row()
                                .h(32.0)
                                .w_full()
                                .px(8.0)
                                .gap(6.0)
                                .center_y()
                                .help(f.name.clone())
                                .child(icon(&FILE, 14.0).color(p.muted))
                                .child(text(&f.name).font(UI_MED).color(p.text).truncate()),
                        );
                    }
                    card = card.children(next_page(p, count, start, 7, "files"));
                }
            }
        }
    }
    layer.child(if wide { card } else { card.elevate(p.floating) })
}

pub(in crate::shell::view) fn toggle(s: &App, p: &Pal) -> Option<El> {
    let wide = s.kernel.slots.get(&MESSAGE_NAV).sources_wide;
    (!wide).then(|| {
        row()
            .key("sources-toggle")
            .role("button")
            .label("Sources")
            .size(32.0, 29.0)
            .radius(7.0)
            .center()
            .border(1.0, p.border)
            .hover(p.hover)
            .child(icon(&LIST, 15.0).color(p.text))
            .on_press(|s: &mut App, tx: &mut Tx| {
                tx.focus_when_shown("sources-card", false);
                let n = s.kernel.slots.get_mut(&MESSAGE_NAV);
                n.sources_popup = !n.sources_popup;
            })
    })
}
