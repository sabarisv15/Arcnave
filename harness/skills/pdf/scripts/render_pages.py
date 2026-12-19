#!/usr/bin/env python3
"""
Universal selective PDF page-to-image renderer (with optional zoom crop)
for multimodal Image + Extracted Text verification.

Follows official Gemma 4, vLLM, and Vision best practices:
- Renders crisp, upright pages (respects PDF page rotation) via offline PyMuPDF
- Keeps long edge <= 1568 px by default (configurable up to 2000 px) to preserve
  dense text legibility while staying within vision token & payload budgets
- Supports selective page ranges (--pages 1,3-5) so large PDFs never flood context
- Supports normalized zoom crops (--crop x0,y0,x1,y1) for dense tables/headers
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pymupdf
from PIL import Image


def parse_page_spec(spec: str | None, total_pages: int, default_limit: int = 5) -> list[int]:
    """Parse 1-based page specification like '1,3-5' into sorted unique page numbers."""
    if not spec or not spec.strip():
        return list(range(1, min(total_pages, default_limit) + 1))

    pages: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a_str, b_str = part.split("-", 1)
            a = max(1, int(a_str.strip()))
            b = min(total_pages, int(b_str.strip()))
            if a <= b:
                pages.update(range(a, b + 1))
        else:
            p = int(part)
            if 1 <= p <= total_pages:
                pages.add(p)
    return sorted(pages)


def parse_crop(spec: str | None) -> tuple[float, float, float, float] | None:
    """Parse normalized crop box 'x0,y0,x1,y1' with values in [0.0, 1.0]."""
    if not spec:
        return None
    parts = [float(x.strip()) for x in spec.split(",")]
    if len(parts) != 4:
        raise ValueError("--crop must have 4 comma-separated floats: x0,y0,x1,y1 (0.0 to 1.0)")
    x0, y0, x1, y1 = parts
    if not (0.0 <= x0 < x1 <= 1.0 and 0.0 <= y0 < y1 <= 1.0):
        raise ValueError("--crop values must satisfy 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1")
    return (x0, y0, x1, y1)


def render_pdf_pages(
    pdf_path: Path,
    out_dir: Path,
    pages: list[int] | None = None,
    *,
    max_edge: int = 1568,
    dpi: int = 180,
    fmt: str = "jpg",
    quality: int = 92,
    crop: tuple[float, float, float, float] | None = None,
    password: str | None = None,
) -> list[dict]:
    """Render selected 1-based PDF pages into out_dir and return metadata list."""
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(str(pdf_path))
    try:
        if doc.is_encrypted:
            if not password or not doc.authenticate(password):
                raise RuntimeError("PDF is password-protected; supply --password.")

        total_pages = len(doc)
        target_pages = pages if pages is not None else list(range(1, min(total_pages, 5) + 1))
        ext = "png" if fmt.lower() == "png" else "jpg"
        results: list[dict] = []

        for pno in target_pages:
            if pno < 1 or pno > total_pages:
                continue
            page = doc[pno - 1]
            rect = page.rect
            clip = None
            suffix = ""
            if crop is not None:
                x0, y0, x1, y1 = crop
                clip = pymupdf.Rect(
                    rect.x0 + rect.width * x0,
                    rect.y0 + rect.height * y0,
                    rect.x0 + rect.width * x1,
                    rect.y0 + rect.height * y1,
                )
                suffix = f"_crop_{int(x0*100)}_{int(y0*100)}_{int(x1*100)}_{int(y1*100)}"

            scale = dpi / 72.0
            pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip, alpha=False)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            # Cap long edge cleanly with high-quality Lanczos resampling
            w, h = img.size
            longest = max(w, h)
            if max_edge > 0 and longest > max_edge:
                ratio = max_edge / float(longest)
                img = img.resize((max(1, int(round(w * ratio))), max(1, int(round(h * ratio)))), Image.LANCZOS)

            out_path = out_dir / f"page_{pno:02d}{suffix}.{ext}"
            if ext == "png":
                img.save(out_path, format="PNG", optimize=True)
            else:
                img.save(out_path, format="JPEG", quality=quality, subsampling=0)

            size_bytes = out_path.stat().st_size
            results.append({
                "page": pno,
                "path": str(out_path),
                "width": img.size[0],
                "height": img.size[1],
                "bytes": size_bytes,
                "cropped": crop is not None,
            })
        return results
    finally:
        doc.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Render selective PDF pages to crisp images for visual verification.")
    ap.add_argument("input_pdf", help="Path to source PDF file")
    ap.add_argument("output_dir", help="Directory to write page images")
    ap.add_argument("--pages", default=None, help="1-based page list/ranges, e.g. '1,3-5' (default: first 5 pages)")
    ap.add_argument("--max-edge", type=int, default=1568, help="Max width/height in pixels (default: 1568)")
    ap.add_argument("--dpi", type=int, default=180, help="Render DPI before max-edge cap (default: 180)")
    ap.add_argument("--format", choices=["jpg", "png"], default="jpg", help="Image format (default: jpg)")
    ap.add_argument("--quality", type=int, default=92, help="JPEG quality 1-100 (default: 92)")
    ap.add_argument("--crop", default=None, help="Normalized zoom crop 'x0,y0,x1,y1' in 0.0..1.0 (e.g. '0,0,1,0.35')")
    ap.add_argument("--password", default=None, help="Password for encrypted PDF")
    args = ap.parse_args()

    pdf_path = Path(args.input_pdf).resolve()
    if not pdf_path.exists():
        print(f"ERROR: File not found: {pdf_path}", file=sys.stderr)
        return 1

    doc = pymupdf.open(str(pdf_path))
    if doc.is_encrypted and args.password:
        doc.authenticate(args.password)
    total_pages = len(doc)
    doc.close()

    pages = parse_page_spec(args.pages, total_pages, default_limit=5)
    crop = parse_crop(args.crop)

    rendered = render_pdf_pages(
        pdf_path,
        Path(args.output_dir).resolve(),
        pages=pages,
        max_edge=args.max_edge,
        dpi=args.dpi,
        fmt=args.format,
        quality=args.quality,
        crop=crop,
        password=args.password,
    )

    print(f"Rendered {len(rendered)} image(s) from {pdf_path.name} (total pages={total_pages}):")
    for r in rendered:
        print(f"  p.{r['page']:02d}: {r['path']} ({r['width']}x{r['height']}, {r['bytes'] // 1024} KB)")
    print("TIP: Open the page image FIRST, then cross-check exact codes/numbers against document.md / tables.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
