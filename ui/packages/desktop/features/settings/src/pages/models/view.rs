//! Rendering and row-interaction builders for Settings › Models (`pages::models`), isolated from
//! `models.rs` so split `wasm32` builds link them into the lazy `settings_models` chunk without
//! coercing the host type directly to `dyn SettingsHost` or `dyn PopupHost`.

#[cfg(target_arch = "wasm32")]
use std::any::Any;
use std::collections::HashSet;
use std::hash::{DefaultHasher, Hash, Hasher};
use std::rc::Rc;

use opencode_i18n::t;
use opencode_kit::model::{FreeSplit, Model};
use opencode_ui::focus::FocusExt;
use opencode_ui::model_paint::Event as PaintEvent;
use opencode_ui::palette::{Pal, kit};
use opencode_ui::popup::{Item, Menu};
#[cfg(not(target_arch = "wasm32"))]
use opencode_ui::popup::{self, PopupHost};
use opencode_ui::virtual_key::with_prefixed_key;
use opencode_ui::widgets::{self, badge};
use rune::{Align, Color, Drag, DragHandler, El, Phase, PointerButton, TextEdit, Tx, col, el, icon, row, rule, text};
use rune_kit::Switch;
use rune_theme_opencode::icons as ic;

#[cfg(target_arch = "wasm32")]
use super::split_bridge;
use super::{Folds, group_models_resolved, model_row_frame};
use crate::host::SettingsHost;
use crate::pages::{self, NAME, NAME_REGULAR, catalog, header_with, page, tab_no_results};

// Associated functions only (no `self` receiver): the `wasm32` blanket impl covers every
// `H: 'static`, so method-call autoref on `&H` / `&mut H` would select the reference type itself
// and trigger E0521. Call sites use explicit UFCS `<H as ModelsHost>::...`.
trait ModelsHost: 'static + Sized {
    fn as_settings_host(host: &Self) -> Option<&dyn SettingsHost>;
    fn with_host(host: &Self, f: impl FnOnce(&dyn SettingsHost));
    fn with_host_mut(host: &mut Self, f: impl FnOnce(&mut dyn SettingsHost));
    fn title_model_section(host: &Self, p: &Pal) -> El;
    fn switcher(host: &Self, p: &Pal) -> Option<El>;
    fn search_filter(p: &Pal, edit: &TextEdit) -> El;
    fn popup_open_at(host: &Self, anchor: &str) -> bool;
    fn dots_menu_button(
        p: &Pal,
        anchor: String,
        label: &'static str,
        size: f32,
        open: bool,
        on_open: impl Fn(&mut Self, &mut Tx) + 'static,
    ) -> El;
    fn open_menu(
        host: &mut Self,
        menu: Menu,
        anchor: String,
        tx: &mut Tx,
        on_pick: impl FnOnce(&mut dyn SettingsHost, Option<&str>, &mut Tx) + 'static,
    );
}

#[cfg(not(target_arch = "wasm32"))]
impl<H: SettingsHost + PopupHost + 'static> ModelsHost for H {
    #[inline]
    fn as_settings_host(host: &Self) -> Option<&dyn SettingsHost> { Some(host) }
    #[inline]
    fn with_host(host: &Self, f: impl FnOnce(&dyn SettingsHost)) { f(host); }
    #[inline]
    fn with_host_mut(host: &mut Self, f: impl FnOnce(&mut dyn SettingsHost)) { f(host); }
    #[inline]
    fn title_model_section(host: &Self, p: &Pal) -> El { pages::roles::title_model_section(host, p) }
    #[inline]
    fn switcher(host: &Self, p: &Pal) -> Option<El> { pages::servers::switcher(host, p) }
    #[inline]
    fn search_filter(p: &Pal, edit: &TextEdit) -> El { super::search_filter_impl::<Self>(p, edit) }
    #[inline]
    fn popup_open_at(host: &Self, anchor: &str) -> bool { host.popup().open_at(anchor) }
    #[inline]
    fn dots_menu_button(
        p: &Pal,
        anchor: String,
        label: &'static str,
        size: f32,
        open: bool,
        on_open: impl Fn(&mut Self, &mut Tx) + 'static,
    ) -> El {
        popup::dots_menu_button::<Self>(p, anchor, label, size, open, on_open)
    }
    #[inline]
    fn open_menu(
        host: &mut Self,
        menu: Menu,
        anchor: String,
        tx: &mut Tx,
        on_pick: impl FnOnce(&mut dyn SettingsHost, Option<&str>, &mut Tx) + 'static,
    ) {
        popup::open(host, menu, anchor, tx, move |s: &mut Self, picked: Option<&str>, tx: &mut Tx| {
            on_pick(s, picked, tx);
        });
    }
}

#[cfg(target_arch = "wasm32")]
impl<H: 'static> ModelsHost for H {
    #[inline]
    fn as_settings_host(host: &Self) -> Option<&dyn SettingsHost> { split_bridge::as_settings_host(host) }
    #[inline]
    fn with_host(host: &Self, f: impl FnOnce(&dyn SettingsHost)) { split_bridge::with_settings_host(host, f); }
    #[inline]
    fn with_host_mut(host: &mut Self, f: impl FnOnce(&mut dyn SettingsHost)) { split_bridge::with_settings_host_mut(host, f); }
    #[inline]
    fn title_model_section(host: &Self, p: &Pal) -> El { split_bridge::title_model_section(host, p) }
    #[inline]
    fn switcher(host: &Self, p: &Pal) -> Option<El> { split_bridge::switcher(host, p) }
    #[inline]
    fn search_filter(p: &Pal, edit: &TextEdit) -> El { split_bridge::search_filter(p, edit) }
    #[inline]
    fn popup_open_at(host: &Self, anchor: &str) -> bool { split_bridge::popup_open_at(host, anchor) }
    #[inline]
    fn dots_menu_button(
        p: &Pal,
        anchor: String,
        label: &'static str,
        size: f32,
        open: bool,
        on_open: impl Fn(&mut Self, &mut Tx) + 'static,
    ) -> El {
        split_bridge::dots_menu_button(
            p,
            anchor,
            label,
            size,
            open,
            Box::new(move |host: &mut dyn Any, tx: &mut Tx| {
                if let Some(s) = host.downcast_mut::<Self>() {
                    on_open(s, tx);
                }
            }),
        )
    }
    #[inline]
    fn open_menu(
        host: &mut Self,
        menu: Menu,
        anchor: String,
        tx: &mut Tx,
        on_pick: impl FnOnce(&mut dyn SettingsHost, Option<&str>, &mut Tx) + 'static,
    ) {
        split_bridge::open_menu(host, menu, anchor, tx, Box::new(on_pick));
    }
}

#[cfg(not(target_arch = "wasm32"))]
#[inline]
pub(super) fn view_impl<H: SettingsHost + PopupHost + 'static>(s: &H, p: &Pal) -> El {
    view_inner(s, p)
}

#[cfg(target_arch = "wasm32")]
#[inline]
pub(super) fn view_any<H: 'static>(host: &dyn Any, p: &Pal) -> El {
    let Some(s) = host.downcast_ref::<H>() else {
        return el();
    };
    view_inner(s, p)
}

/// The models the search finds, each provider's together by name.
fn groups(s: &dyn SettingsHost) -> Vec<(String, Vec<&Model>)> {
    let query = s.settings_pages().search.text.trim();
    group_models_resolved(s.models(), query)
}

fn toggle_provider_fold(s: &mut dyn SettingsHost, provider: &str, tx: &mut Tx) {
    tx.instant();
    Folds::toggle(s, provider);
}

fn toggle_model_visibility(s: &mut dyn SettingsHost, key: &str, visible: bool, tx: &mut Tx) {
    // Only a pointer click can duplicate a painted press. A drag ending away from its
    // origin produces no click, so never consume the next keyboard or accessibility action.
    if tx.press_point().is_some() && !tx.touch_tap() && consume_paint_click(s) {
        return;
    }
    tx.instant();
    s.set_model_visibility(key, visible);
}

fn consume_paint_click(s: &mut dyn SettingsHost) -> bool {
    let paint = &mut s.settings_pages_mut().models_paint;
    if !paint.suppresses_click() {
        return false;
    }
    let _ = paint.step(PaintEvent::ClickConsumed);
    true
}

fn paint_model_drag(s: &mut dyn SettingsHost, key: &str, shown: bool, d: &mut Drag, tx: &mut Tx) {
    if d.touch() || tx.button() != PointerButton::Primary {
        return tx.live_only();
    }
    let point = d.window_point();
    let from = d.data_xy();
    d.set_data_xy(point);
    match d.phase {
        Phase::Down => {
            let paint = &mut s.settings_pages_mut().models_paint;
            if let Some(effect) = paint.step(PaintEvent::RowPressed { key, visible: shown }) {
                tx.instant();
                s.set_model_visibility(&effect.key, effect.visible);
            }
            return;
        }
        Phase::Up if d.cancelled() => {
            let _ = s.settings_pages_mut().models_paint.step(PaintEvent::PointerCancelled);
            return tx.live_only();
        }
        Phase::Move | Phase::Up => {}
    }

    // A release can carry the last bit of travel, even without a preceding Move.
    let effects = s.settings_pages().models_paint.sweep(from, point, &|key, visible| {
        s.models().iter().find(|m| m.key.as_ref() == key).is_some_and(|m| s.model_visible(m) != visible)
    });
    if d.phase == Phase::Up {
        let _ = s.settings_pages_mut().models_paint.step(PaintEvent::PointerReleased);
    }
    if effects.is_empty() {
        return tx.live_only();
    }
    tx.instant();
    for effect in effects {
        s.set_model_visibility(&effect.key, effect.visible);
    }
}

fn set_provider_visibility(s: &mut dyn SettingsHost, provider: &str, visible: bool, free: bool, tx: &mut Tx) {
    tx.instant();
    let keys: Vec<String> = s
        .models()
        .iter()
        .filter(|m| !m.is_speed() && m.provider() == provider && m.free() == free)
        .map(|m| m.key.to_string())
        .collect();
    for key in keys {
        s.set_model_visibility(&key, visible);
    }
}

#[inline(never)]
fn retain_mounted_models(s: &dyn SettingsHost, split: &FreeSplit<'_>, searching: bool) {
    let pages = s.settings_pages();
    pages.collapsed.with(s, |collapsed| {
        let open = |key: &str| searching || !collapsed.contains(key);
        let mut h = DefaultHasher::new();
        let mut count = 0usize;
        for g in split.groups.iter().chain(&split.free) {
            if open(&g.category) {
                for m in &g.items {
                    m.key.hash(&mut h);
                    count += 1;
                }
            }
        }
        let stamp = (count, h.finish());
        if pages.collapsed.last_mounted.get() != Some(stamp) {
            // A search or fold can put a new row at an unmounted row's old coordinates.
            if count == 0 {
                pages.models_paint.retain_keys(|_| false);
            } else {
                let mut mounted: HashSet<&str> = HashSet::with_capacity(count);
                for g in split.groups.iter().chain(&split.free) {
                    if open(&g.category) {
                        mounted.extend(g.items.iter().map(|m| m.key.as_ref()));
                    }
                }
                pages.models_paint.retain_keys(|key| mounted.contains(key));
            }
            pages.collapsed.last_mounted.set(Some(stamp));
        }
    });
}

#[inline(never)]
fn models_empty_state(p: &Pal, searching: bool, query: &str) -> El {
    if searching {
        tab_no_results(p, "settings-models-empty", query)
    } else {
        row().key("settings-models-empty").w_full().py(48.0).center().child(text(t!("dialog.model.empty")).font(NAME_REGULAR).color(p.muted))
    }
}

#[inline(never)]
fn models_page_frame(p: &Pal, switcher: Option<El>, filter: El, sections: Vec<El>) -> El {
    let body = col().key("settings-models").w_full().gap(12.0).children(sections);
    let head = col().w_full().gap(24.0)
        .child(header_with(p, t!("settings.models.title"), t!("settings.models.description"), switcher))
        .child(filter);
    page(p, "settings-models-page", head, body)
}

#[inline(never)]
fn is_section_open(s: &dyn SettingsHost, key: &str, searching: bool) -> bool {
    searching || !s.settings_pages().collapsed.with(s, |collapsed| collapsed.contains(key))
}

const PROVIDER_KEY_PREFIX: &str = "settings-models-provider-";
const GROUP_MENU_KEY_PREFIX: &str = "settings-models-group-menu-";

#[inline(never)]
fn provider_trigger_key(category: &str) -> String {
    format!("settings-models-trigger-{category}")
}

#[inline(never)]
fn apply_provider_visibility_pick(s: &mut dyn SettingsHost, pid: &str, free: bool, picked: Option<&str>, tx: &mut Tx) {
    match picked {
        Some("enable") => set_provider_visibility(s, pid, true, free, tx),
        Some("disable") => set_provider_visibility(s, pid, false, free, tx),
        _ => {}
    }
}

#[inline(never)]
fn record_model_rect(s: &dyn SettingsHost, key: &str, rect: [f32; 4], tx: &mut Tx) {
    s.settings_pages().models_paint.record_rect(key, rect);
    tx.live_only();
}

#[inline(never)]
fn view_inner<H: ModelsHost>(s: &H, p: &Pal) -> El {
    let Some(host) = <H as ModelsHost>::as_settings_host(s) else {
        return el();
    };
    let searching = !host.settings_pages().search.text.trim().is_empty();
    let split = opencode_kit::model::split_free_models(groups(host));
    retain_mounted_models(host, &split, searching);
    let mut sections = Vec::new();
    if !host.settings().model_roles() {
        sections.push(<H as ModelsHost>::title_model_section(s, p));
    }
    if split.groups.is_empty() && split.free.is_none() {
        sections.push(models_empty_state(p, searching, &host.settings_pages().search.text));
    } else {
        for g in &split.groups {
            sections.push(group(s, host, p, &g.category, &g.items, false, is_section_open(host, &g.category, searching), searching));
        }
        if let Some(free) = &split.free {
            sections.push(group(s, host, p, &free.category, &free.items, true, is_section_open(host, &free.category, searching), searching));
        }
    }
    let filter = <H as ModelsHost>::search_filter(p, &host.settings_pages().search);
    models_page_frame(p, <H as ModelsHost>::switcher(s, p), filter, sections)
}

#[inline(never)]
fn section_header_trigger_face(p: &Pal, key: &str, icon_el: El, title: &str, badge_text: Option<&str>, open: bool) -> El {
    let mut label = row().gap(8.0).center_y().child(icon_el).child(text(title.to_owned()).font(NAME).color(p.text));
    if let Some(ws) = badge_text {
        label = label.child(badge(p, ws));
    }
    row().key(key.to_owned()).role("button").label(title.to_owned()).expanded(open)
        .shrink().min_w(0.0).h(28.0).pt(4.0).pr(8.0).pb(4.0).pl(4.0).gap(4.0).center_y().radius(4.0).focus_default(p)
        .child(
            el().size(20.0, 20.0).center()
                // `.settings-models-group-chevron` (`provider-group.tsx:100`): default 16 pt `<Icon name="chevron-down" />`.
                .child(opencode_ui::style::turn_icon(icon(&ic::CHEVRON_DOWN, 16.0).color(p.icon_muted), if open { 0.0 } else { -std::f32::consts::FRAC_PI_2 }).mirror_in_rtl()),
        )
        .child(label)
}

#[inline(never)]
#[allow(clippy::too_many_arguments)]
fn section_header_trigger<H: ModelsHost>(
    p: &Pal,
    key: &str,
    fold_key: String,
    icon_el: El,
    title: String,
    badge_text: Option<&str>,
    open: bool,
    searching: bool,
) -> El {
    let trigger = section_header_trigger_face(p, key, icon_el, &title, badge_text, open);
    if searching {
        trigger.disabled(true)
    } else {
        trigger.hover(p.layer2).on_press(move |s: &mut H, tx: &mut Tx| <H as ModelsHost>::with_host_mut(s, |h| toggle_provider_fold(h, &fold_key, tx)))
    }
}

#[inline(never)]
fn models_digest(s: &dyn SettingsHost, models: &[&Model]) -> u64 {
    let mut h = DefaultHasher::new();
    models.len().hash(&mut h);
    for m in models {
        (&*m.key, &*m.name, s.model_visible(m)).hash(&mut h);
    }
    h.finish()
}

#[inline(never)]
fn build_provider_visibility_menu() -> Menu {
    Menu::new(t!("common.moreOptions")).align(Align::End).gap(4.0)
        .item(Item::new("enable", t!("settings.models.enableAll")))
        .item(Item::new("disable", t!("settings.models.disableAll")))
}

/// Provider header `⋯` menu offering bulk Enable all / Disable all models
/// (`ProviderVisibilityMenu`, `provider-group.tsx:250-271`, `opencode#67756`).
#[inline(never)]
fn provider_visibility_menu<H: ModelsHost>(p: &Pal, anchor: String, provider: &str, free: bool, menu_open: bool) -> El {
    let (provider_for_menu, anchor_click) = (provider.to_owned(), anchor.clone());
    <H as ModelsHost>::dots_menu_button(p, anchor, t!("common.moreOptions"), 24.0, menu_open, move |s: &mut H, tx: &mut Tx| {
        let pid = provider_for_menu.clone();
        <H as ModelsHost>::open_menu(
            s,
            build_provider_visibility_menu(),
            anchor_click.clone(),
            tx,
            move |h: &mut dyn SettingsHost, picked: Option<&str>, tx: &mut Tx| {
                apply_provider_visibility_pick(h, &pid, free, picked, tx);
            },
        );
    })
    .label(format!("{}: {provider}", t!("common.moreOptions")))
}

/// A direct provider's section: its header folds it and offers the bulk visibility menu; its models
/// sit in a catalog list with their switches (`provider-group.tsx`, `opencode#67756`).
#[inline(never)]
#[allow(clippy::too_many_arguments)]
fn group<H: ModelsHost>(
    s: &H,
    host: &dyn SettingsHost,
    p: &Pal,
    category: &str,
    models: &[&Model],
    free: bool,
    open: bool,
    searching: bool,
) -> El {
    let menu_open = with_prefixed_key(GROUP_MENU_KEY_PREFIX, category, |a| <H as ModelsHost>::popup_open_at(s, a));
    let provider_id = models.first().map_or(category, |m| m.provider());
    let group_name = (!free).then(|| models.first().map(|m| m.group.as_str()));
    let rows_hash = open.then(|| models_digest(host, models));
    let version = (
        category,
        provider_id,
        free,
        group_name,
        open,
        searching,
        menu_open,
        rows_hash,
        pages::pal_key(p),
        opencode_i18n::locale().id(),
        opencode_ui::style::settled_software(),
    );
    with_prefixed_key(PROVIDER_KEY_PREFIX, category, |key| {
        rune::memo(key, version, || {
            let anchor = format!("{GROUP_MENU_KEY_PREFIX}{category}");
            build_group::<H>(host, p, category, models, free, open, searching, anchor, menu_open)
        })
    })
}

#[inline(never)]
fn group_display_name(category: &str, models: &[&Model], free: bool) -> String {
    // Free models sit in their own section labeled "OpenCode Free"; paid providers keep their own name (`provider-group.tsx:106-107`).
    if free {
        t!("provider.connect.opencode.freeName").to_owned()
    } else {
        models.first().map_or_else(|| category.to_owned(), |m| m.group.to_string())
    }
}

#[inline(never)]
fn group_frame(p: &Pal, trigger: El, dots: El, rows: Option<Vec<El>>) -> El {
    let mut section = col().w_full().gap(12.0).pb(if rows.is_some() { 12.0 } else { 0.0 })
        .child(row().key("settings-models-group-header").w_full().h(28.0).gap(8.0).center_y().justify_between().child(trigger).child(dots));
    if let Some(rows) = rows {
        section = section.child(catalog(p, "settings-models-list", rows));
    }
    section
}

#[inline(never)]
#[allow(clippy::too_many_arguments)]
fn build_group<H: ModelsHost>(
    host: &dyn SettingsHost, p: &Pal, category: &str, models: &[&Model], free: bool, open: bool, searching: bool, anchor: String, menu_open: bool,
) -> El {
    let provider_id = models.first().map_or(category, |m| m.provider());
    let name = group_display_name(category, models, free);
    let trigger = section_header_trigger::<H>(p, &provider_trigger_key(category), category.to_owned(), widgets::provider_mark(provider_id, p.icon), name, None, open, searching);
    let dots = provider_visibility_menu::<H>(p, anchor, provider_id, free, menu_open);
    let rows = open.then(|| models.iter().map(|m| model_row::<H>(host, p, m)).collect());
    group_frame(p, trigger, dots, rows)
}

#[inline(never)]
fn model_row<H: ModelsHost>(host: &dyn SettingsHost, p: &Pal, m: &Model) -> El {
    let shown = host.model_visible(m);
    let version = (&*m.key, &*m.name, shown, pages::pal_key(p), opencode_i18n::locale().id());
    with_prefixed_key("settings-model-", &m.key, |key| {
        rune::memo(key, version, || build_model_row::<H>(p, m, shown))
    })
}

#[inline(never)]
fn build_model_row<H: ModelsHost>(p: &Pal, m: &Model, shown: bool) -> El {
    let key: Rc<str> = Rc::from(m.key.as_ref());
    let (press_key, layout_key, drag_key) = (key.clone(), key.clone(), key.clone());
    // Rune delivers the drag to the innermost press target. Cover the switch itself as
    // well as its row, like the delegated pointerdown in packages/app/src/providers/models/paint.ts.
    let drag = DragHandler::new(move |s: &mut H, d: &mut Drag, tx: &mut Tx| {
        <H as ModelsHost>::with_host_mut(s, |h| paint_model_drag(h, &drag_key, shown, d, tx));
    });
    let switch = Switch::new(shown).web().label(m.name.to_string()).hide_label()
        .on_toggle_tx(move |s: &mut H, tx: &mut Tx| <H as ModelsHost>::with_host_mut(s, |h| toggle_model_visibility(h, &key, !shown, tx)))
        .build(&kit(p))
        .on_drag_handler(drag.clone())
        .touch_drag_axis(true);
    model_row_frame(p, &m.name, switch)
        .on_layout_tx(move |s: &mut H, rect: [f32; 4], tx: &mut Tx| <H as ModelsHost>::with_host(&*s, |h| record_model_rect(h, &layout_key, rect, tx)))
        .on_drag_handler(drag)
        .touch_drag_axis(true)
        .on_press(move |s: &mut H, tx: &mut Tx| <H as ModelsHost>::with_host_mut(s, |h| toggle_model_visibility(h, &press_key, !shown, tx)))
}
