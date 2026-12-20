//! Compact tool-call image strip shown right beside/beneath the working/activity summary row:
//! renders short 44 pt clickable thumbnails (opening the full-resolution lightbox on click)
//! so model-inspected page images never dominate the chat transcript above the final reply.

use std::sync::Arc;

use opencode_kit::model::Attachment;
use opencode_ui::virtual_key::with_prefixed_key;
use rune::{El, SurfaceFit, col, el, icon, row, text};

use crate::TimelineHost;
use crate::images::{
    OUTLINE_PHOTO, Strip as LightboxStrip, TileState, classify_tile, failed_tile_icon,
    failed_tile_label, opens, shows, tile_ring, unavailable_chip,
};
use crate::media::turn::shown_tool_images;
use crate::palette::Pal;
use crate::style::{HOVER_FADE, UI_SMALL};

const TILE_H: f32 = 44.0;
const TILE_RADIUS: f32 = 6.0;

pub(crate) fn gallery_for_tool<S: TimelineHost>(
    s: &S,
    p: &Pal,
    key: &str,
    files: &[Attachment],
    named: &[String],
) -> Option<El> {
    let images: Vec<&Attachment> = shown_tool_images(files, named)
        .into_iter()
        .filter(|&f| shows(std::slice::from_ref(f)))
        .collect();
    if images.is_empty() {
        return None;
    }
    let count = images.len();
    let caption = if count == 1 {
        "Viewed 1 image".to_owned()
    } else {
        format!("Viewed {count} images")
    };
    let strip: Arc<[Attachment]> = images.iter().map(|&f| f.clone()).collect();
    let store = s.media_store();
    let label = row()
        .key(format!("{key}-label"))
        .gap(5.0)
        .center_y()
        .child(icon(&OUTLINE_PHOTO, 13.0).color(p.icon_faint))
        .child(text(caption).font(UI_SMALL).color(p.muted));
    let mut items = row()
        .key(key.to_owned())
        .w_full()
        .gap(6.0)
        .flex_wrap()
        .center_y()
        .child(label);
    let mut has_tiles = false;
    let mut chips = Vec::new();
    for (i, f) in images.into_iter().enumerate() {
        let k = format!("img-{i}");
        let (nat_w, nat_h) = store.thumbnail_size(f);
        let aspect = (nat_w / nat_h.max(1.0)).clamp(0.6, 2.0);
        let max_w = crate::genui::width(s).max(TILE_H);
        let w = (TILE_H * aspect).clamp(TILE_H * 0.7, max_w).round();
        let h = TILE_H;
        let max_pt = w.max(h).max(160.0);
        let ring = tile_ring("border", p.border);
        let base = el()
            .key(k.clone())
            .label(f.name.clone())
            .size(w, h)
            .radius(TILE_RADIUS)
            .fill(p.layer2);
        match classify_tile(store, f, max_pt) {
            TileState::Ready(img) => {
                has_tiles = true;
                let thumb = base
                    .pixels_fit(img.pixels(), SurfaceFit::Fill)
                    .hover_group()
                    .hover_motion(HOVER_FADE, HOVER_FADE)
                    .child(tile_ring("border", p.border).group_opacity(1.0, 0.0))
                    .child(tile_ring("hover-border", p.q.border_strong).group_opacity(0.0, 1.0));
                let held = with_prefixed_key(&k, "-held", |hk| el().key(hk)).size(w, h);
                items = items.child(opens(
                    s,
                    thumb,
                    held,
                    LightboxStrip::new(key, strip.clone(), i),
                    img,
                    None,
                ));
            }
            TileState::Loading => {
                has_tiles = true;
                items = items.child(base.child(ring));
            }
            TileState::Failed => {
                has_tiles = true;
                let err_label = failed_tile_label();
                let failed = base.center().child(failed_tile_icon(p)).child(ring);
                if f.media.is_some() {
                    let retry = f.clone();
                    items = items.child(
                        failed
                            .role("button")
                            .label(err_label)
                            .cursor(rune::Cursor::Pointer)
                            .on_press(move |s: &mut S, tx: &mut rune::Tx| {
                                tx.instant();
                                s.media_store().retry(&retry);
                            }),
                    );
                } else {
                    items = items.child(failed.role("img").label(err_label));
                }
            }
            TileState::Unavailable => chips.push(unavailable_chip(p, k, f)),
        }
    }
    let mut out = col().w_full().pb(4.0).gap(6.0);
    if has_tiles {
        out = out.child(items);
    }
    if !chips.is_empty() {
        out = out.child(
            with_prefixed_key(key, "-chips", |k| row().key(k))
                .w_full()
                .gap(6.0)
                .flex_wrap()
                .children(chips),
        );
    }
    Some(out)
}
