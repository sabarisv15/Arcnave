#!/usr/bin/env python3
"""Universal offline full-document search & table section inspector for extracted PDFs.

Works on any output directory produced by extract_pdf.py (containing pages.db,
tables.json, and/or document.md). Uses Python standard library only (sqlite3 FTS5,
re word-boundary matching, difflib near-match discovery).

Subcommands:
  lookup <extract_dir> <term1> [term2 ...] [--terms-file FILE] [--json]
      Exact whole-token search across pages.db (SQLite FTS5 + exact boundary regex)
      and tables.json cells. When a term has 0 exact hits, reports closest
      alphanumeric candidate tokens in the document via difflib so typos, OCR slips,
      or internal discrepancies surface immediately.

  sections <extract_dir> [--heading REGEX] [--page-range START-END] [--limit N]
      Compact table/section index with exact table_index, page, table_heading,
      row_count, and headers (regex matched cleanly with re.IGNORECASE).
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any


TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/\-]{2,}")


def _exact_boundary_pattern(term: str) -> re.Pattern[str]:
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])", re.IGNORECASE)


def _snippet(text: str, match: re.Match[str], radius: int = 75) -> str:
    start = max(0, match.start() - radius)
    end = min(len(text), match.end() + radius)
    s = re.sub(r"\s+", " ", text[start:end]).strip()
    return s


def _load_tables(extract_dir: Path) -> list[dict[str, Any]]:
    tp = extract_dir / "tables.json"
    if not tp.exists():
        return []
    try:
        data = json.loads(tp.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _collect_vocab(tables: list[dict[str, Any]], conn: sqlite3.Connection | None) -> set[str]:
    vocab: set[str] = set()
    for t in tables:
        for row in t.get("rows") or []:
            for cell in row:
                for tok in TOKEN_RE.findall(str(cell or "")):
                    if len(tok) >= 4:
                        vocab.add(tok)
    if conn is not None:
        try:
            for (txt,) in conn.execute("SELECT content FROM pages"):
                for tok in TOKEN_RE.findall(txt or ""):
                    if len(tok) >= 4 and any(c.isdigit() for c in tok):
                        vocab.add(tok)
        except Exception:
            pass
    return vocab


def _search_term(
    term: str,
    tables: list[dict[str, Any]],
    conn: sqlite3.Connection | None,
    vocab: list[str],
    max_pages: int = 12,
    max_tables: int = 8,
) -> dict[str, Any]:
    pat = _exact_boundary_pattern(term)
    page_hits: list[dict[str, Any]] = []
    seen_pages: set[int] = set()

    if conn is not None:
        fts_term = term.replace('"', '""')
        candidate_rows: list[tuple[int, str, str]] = []
        try:
            candidate_rows = conn.execute(
                "SELECT p.page, p.header, p.content "
                "FROM pages_fts f JOIN pages p ON p.page = f.page "
                "WHERE pages_fts MATCH ? ORDER BY p.page",
                (f'"{fts_term}"',),
            ).fetchall()
        except sqlite3.OperationalError:
            candidate_rows = []

        # Fallback scan if punctuation/hyphen prevented FTS5 match
        if not candidate_rows:
            candidate_rows = conn.execute(
                "SELECT page, header, content FROM pages WHERE instr(lower(content), lower(?)) > 0 ORDER BY page",
                (term,),
            ).fetchall()

        for pno, hdr, content in candidate_rows:
            m = pat.search(content or "")
            if m and pno not in seen_pages:
                seen_pages.add(pno)
                page_hits.append({
                    "page": int(pno),
                    "header": (hdr or "")[:80],
                    "snippet": _snippet(content or "", m),
                })

    table_hits: list[dict[str, Any]] = []
    for t in tables:
        for r_idx, row in enumerate(t.get("rows") or []):
            if any(pat.search(str(c or "")) for c in row):
                table_hits.append({
                    "table_index": t.get("table_index"),
                    "page": t.get("page"),
                    "heading": (t.get("table_heading") or t.get("section_context") or "")[:80],
                    "row_index": r_idx,
                    "row": " | ".join(str(c or "").strip() for c in row if str(c or "").strip())[:140],
                })
                if len(table_hits) >= max_tables:
                    break
        if len(table_hits) >= max_tables:
            break

    near_matches: list[dict[str, Any]] = []
    if not page_hits and not table_hits and vocab:
        # Restrict candidates to comparable length for fast, high-precision near-matching
        tlen = len(term)
        pool = [v for v in vocab if abs(len(v) - tlen) <= 2 and v.lower() != term.lower()]
        close = difflib.get_close_matches(term, pool, n=5, cutoff=0.75)
        for cand in close:
            cpat = _exact_boundary_pattern(cand)
            cpages: list[int] = []
            cheadings: list[str] = []
            for t in tables:
                for row in t.get("rows") or []:
                    if any(cpat.search(str(c or "")) for c in row):
                        cpages.append(int(t.get("page", 0)))
                        h = (t.get("table_heading") or "").strip()
                        if h and len(h) <= 45 and h not in cheadings:
                            cheadings.append(h)
                        break
            if not cpages and conn is not None:
                for (pno,) in conn.execute(
                    "SELECT page FROM pages WHERE instr(lower(content), lower(?)) > 0 ORDER BY page LIMIT 8",
                    (cand,),
                ):
                    cpages.append(int(pno))
            near_matches.append({
                "candidate": cand,
                "pages": sorted(set(cpages))[:6],
                "headings": cheadings[:2],
            })

    return {
        "term": term,
        "found": bool(page_hits or table_hits),
        "page_count": len(page_hits),
        "pages": [h["page"] for h in page_hits[:max_pages]],
        "page_hits": page_hits[:max_pages],
        "table_hits": table_hits,
        "near_matches": near_matches,
    }


def cmd_lookup(args: argparse.Namespace) -> int:
    extract_dir = Path(args.extract_dir).resolve()
    if not extract_dir.exists():
        print(f"ERROR: directory not found: {extract_dir}", file=sys.stderr)
        return 1

    terms = list(args.terms)
    if args.terms_file:
        tf = Path(args.terms_file)
        for line in tf.read_text(encoding="utf-8").splitlines():
            t = line.strip()
            if t and not t.startswith("#"):
                terms.append(t)

    # Deduplicate preserving order
    seen: set[str] = set()
    uniq_terms: list[str] = []
    for t in terms:
        if t and t not in seen:
            seen.add(t)
            uniq_terms.append(t)

    if not uniq_terms:
        print("ERROR: provide at least one search term.", file=sys.stderr)
        return 1

    tables = _load_tables(extract_dir)
    db_path = extract_dir / "pages.db"
    conn = sqlite3.connect(str(db_path)) if db_path.exists() else None
    try:
        vocab = sorted(_collect_vocab(tables, conn))
        results = [_search_term(t, tables, conn, vocab) for t in uniq_terms]
    finally:
        if conn is not None:
            conn.close()

    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
        return 0

    print(f"LOOKUP in {extract_dir.name} ({len(results)} terms):")
    for r in results:
        if r["found"]:
            pages_str = ",".join(str(p) for p in r["pages"])
            if r["page_count"] > len(r["pages"]):
                pages_str += f" (+{r['page_count'] - len(r['pages'])} more)"
            print(f"  [FOUND] {r['term']} | pages=[{pages_str}] | table_hits={len(r['table_hits'])}")
            for th in r["table_hits"][:3]:
                print(f"      T{th['table_index']} p.{th['page']} ({th['heading']}): {th['row']}")
            if not r["table_hits"] and r["page_hits"]:
                ph = r["page_hits"][0]
                print(f"      p.{ph['page']} ({ph['header']}): {ph['snippet']}")
        else:
            print(f"  [NOT FOUND] {r['term']} (0 exact matches across full document)")
            for nm in r["near_matches"]:
                pstr = ",".join(str(p) for p in nm["pages"])
                hstr = "; ".join(nm["headings"])
                print(f"      near-match: {nm['candidate']} | pages=[{pstr}] | {hstr}")
    return 0


def cmd_sections(args: argparse.Namespace) -> int:
    extract_dir = Path(args.extract_dir).resolve()
    tables = _load_tables(extract_dir)
    if not tables:
        print(f"No tables found in {extract_dir}")
        return 0

    heading_re = re.compile(args.heading, re.IGNORECASE) if args.heading else None
    p_start, p_end = None, None
    if args.page_range:
        parts = args.page_range.split("-")
        p_start = int(parts[0])
        p_end = int(parts[1]) if len(parts) > 1 else p_start

    matched = []
    for t in tables:
        pno = int(t.get("page", 0))
        if p_start is not None and (pno < p_start or pno > p_end):
            continue
        hdg = (t.get("table_heading") or t.get("section_context") or "").strip()
        if heading_re and not heading_re.search(hdg):
            continue
        matched.append(t)

    print(f"SECTIONS in {extract_dir.name}: {len(matched)} matching tables (of {len(tables)} total)")
    for t in matched[: args.limit]:
        hdg = (t.get("table_heading") or t.get("section_context") or "(no heading)")[:60]
        hdr = " | ".join(str(h) for h in (t.get("headers") or []) if str(h).strip())[:90]
        print(f"  T{t['table_index']:03d} p.{t['page']:03d} rows={t['row_count']:02d} cols={t['col_count']} | {hdg} || {hdr}")
    if len(matched) > args.limit:
        print(f"  ... ({len(matched) - args.limit} more; use --heading or --page-range or --limit)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Universal offline PDF search & section inspector")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_lookup = sub.add_parser("lookup", help="Exact full-document token lookup (+ near-match discovery)")
    p_lookup.add_argument("extract_dir", help="Output directory produced by extract_pdf.py")
    p_lookup.add_argument("terms", nargs="*", help="Tokens/codes/terms to search")
    p_lookup.add_argument("--terms-file", help="Optional newline-separated file of terms")
    p_lookup.add_argument("--json", action="store_true", help="Emit JSON output")
    p_lookup.set_defaults(func=cmd_lookup)

    p_sec = sub.add_parser("sections", help="List tables by heading regex or page range")
    p_sec.add_argument("extract_dir", help="Output directory produced by extract_pdf.py")
    p_sec.add_argument("--heading", help="Regex matched against table_heading / section_context")
    p_sec.add_argument("--page-range", help="Inclusive page range, e.g. 1-10 or 5")
    p_sec.add_argument("--limit", type=int, default=40, help="Max tables to display")
    p_sec.set_defaults(func=cmd_sections)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
