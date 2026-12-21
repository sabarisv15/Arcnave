#!/usr/bin/env python3
"""Universal offline cross-document code/ID & label reconciliation for PDFs.

Compares structured (code/ID, label/name) records across one or more target
documents against one or more reference documents. Accepts either extract_pdf.py
output directories (containing tables.json / pages.db / document.md) OR raw
.pdf files (auto-extracted into a temporary cache using extract_pdf.py).

Design principles (100% domain-agnostic):
  - Works on any tabular or text-listed code+label PDFs (catalogues, invoices,
    registries, course/subject sheets, manifests, statutory/audit schedules).
  - Automatically separates top metadata banners from inner table headers so
    multi-band tables preserve exact section/group context (department, branch,
    semester, category, region, period, etc.).
  - Classifies EVERY target entry into mutually exclusive, exhaustive buckets
    with a hard Python assertion: sum(buckets) == total_target_entries (and the
    same invariant for unique target codes).
  - Tracks exact file, page, and section/header context for every match and
    near-match so cross-section hits or distinct-level near-matches are never
    silently mislabeled as mismatches.
  - Emits a compact, non-truncated reconciliation summary table + full JSON.

Usage:
  python3 reconcile_docs.py \\
      --ref <ref_dir_or_pdf> [--ref ...] \\
      --targets <target_dir_or_pdf> [<target_dir_or_pdf> ...] \\
      [--ref-section REGEX] [--code-regex REGEX] [--out reconciliation.json]
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any


# Universal alphanumeric code/ID token pattern:
# Matches structured identifiers such as 1040235110, IBIN12-1, SKU-4092A,
# INV/2026/001, CS301, 2040237274, etc.
# Excludes pure dates, pure years, plain currency/decimals, and short serials.
DEFAULT_CODE_RE = re.compile(
    r"^(?:"
    r"[A-Za-z]{1,6}[-_/]?[0-9]{2,}[A-Za-z0-9._/\-]*"
    r"|[0-9]{5,}[A-Za-z0-9._/\-]*"
    r"|[A-Za-z]{1,4}[0-9]{1,4}[-_/][A-Za-z0-9._/\-]+"
    r")$"
)

DATE_LIKE_RE = re.compile(
    r"^(?:\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|\d{4}[-/.]\d{1,2}[-/.]\d{1,2})$"
)
MONEY_LIKE_RE = re.compile(r"^\d{1,3}(?:,\d{2,3})+(?:\.\d+)?$|^\d+\.\d{1,4}$")
PURE_YEAR_RE = re.compile(r"^(?:19|20)\d{2}(?:[-/]\d{2,4})?$")

CODE_HEADER_RE = re.compile(
    r"(?:^|[\s_\-/])(?:[a-z]{0,8}code|sku|part\s*no|item\s*(?:no|id)|ref\s*(?:no|id)|[a-z]{0,8}_?id|symbol|hsn|sac)(?:$|[\s_\-/:.])",
    re.IGNORECASE,
)
LABEL_HEADER_RE = re.compile(
    r"(?:^|[\s_\-/])(?:[a-z]{0,8}name|title|desc(?:ription)?|particulars?|subject|course|product|label|item\s*desc|details?)(?:$|[\s_\-/:.])",
    re.IGNORECASE,
)
PERSON_ID_HEADER_RE = re.compile(
    r"\b(?:reg(?:ister)?\s*no|roll\s*no|enroll(?:ment)?|admission\s*no|student|candidate|employee\s*id|ins\s*code|ccode)\b",
    re.IGNORECASE,
)
GENERIC_HEADER_TOKEN_RE = re.compile(
    r"(?:code|name|title|desc|type|no|id|qty|amount|rate|total|status|remark|pass|date|unit|credit|hour|mark|grade|page|col)",
    re.IGNORECASE,
)

# Generic scope-level patterns (numbers attached to level/section words in headings)
SCOPE_LEVEL_RE = re.compile(
    r"\b(?:sem(?:ester)?|part|level|phase|stage|tier|grade|year|unit|module|section|vol(?:ume)?)\s*[-:=.#]?\s*([A-Z0-9]{1,6})\b",
    re.IGNORECASE,
)
ROMAN_MAP = {
    "I": "1",
    "II": "2",
    "III": "3",
    "IV": "4",
    "V": "5",
    "VI": "6",
    "VII": "7",
    "VIII": "8",
    "IX": "9",
    "X": "10",
}


@dataclass
class Record:
    file: str
    page: int
    code: str
    label: str
    norm_code: str
    norm_label: str
    section: str
    source: str  # "table" | "cell_pair" | "text_line"


def _clean_ws(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").replace("\u00a0", " ")).strip()


def _norm_code(code: str) -> str:
    return re.sub(r"\s+", "", code.strip()).upper()


def _norm_label(label: str) -> str:
    s = _clean_ws(label).lower()
    s = s.replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _is_valid_code(token: str, code_re: re.Pattern[str]) -> bool:
    t = token.strip()
    if not t or len(t) < 4 or len(t) > 32:
        return False
    if DATE_LIKE_RE.match(t) or MONEY_LIKE_RE.match(t) or PURE_YEAR_RE.match(t):
        return False
    if not any(ch.isdigit() for ch in t):
        return False
    return bool(code_re.match(t))


def _is_plausible_label(text: str) -> bool:
    s = _clean_ws(text)
    if len(s) < 3:
        return False
    if sum(ch.isalpha() for ch in s) < 3:
        return False
    if s.lower() in {"pass", "fail", "absent", "total", "grand total", "nil", "none", "n/a", "yes", "no"}:
        return False
    return True


def _extract_page_headers(extract_dir: Path) -> dict[int, str]:
    """Read compact top-of-page context lines from pages.db."""
    headers: dict[int, str] = {}
    db_path = extract_dir / "pages.db"
    if db_path.exists():
        try:
            conn = sqlite3.connect(str(db_path))
            for pno, hdr, content in conn.execute("SELECT page, header, content FROM pages ORDER BY page"):
                lines = [_clean_ws(ln) for ln in (content or "").splitlines() if _clean_ws(ln)]
                top = " | ".join(lines[:4])[:220]
                h = _clean_ws(hdr or "")
                headers[int(pno)] = f"{h} | {top}".strip(" |") if h and h not in top else (top or h)
            conn.close()
        except Exception:
            pass
    return headers


def _extract_banner_meta(banner_rows: list[list[Any]]) -> str:
    """Convert key/value banner rows (e.g. [keys], [values]) into compact metadata string."""
    pairs: list[str] = []
    i = 0
    while i < len(banner_rows):
        row = [_clean_ws(str(c or "")) for c in banner_rows[i]]
        if i + 1 < len(banner_rows):
            nxt = [_clean_ws(str(c or "")) for c in banner_rows[i + 1]]
            non_empty_r = [(idx, v) for idx, v in enumerate(row) if v]
            # Check if row looks like header keys and nxt has aligned non-header values
            if (
                len(non_empty_r) >= 2
                and sum(1 for _, v in non_empty_r if GENERIC_HEADER_TOKEN_RE.search(v) or len(v) <= 25) >= 2
                and any(idx < len(nxt) and nxt[idx] and nxt[idx].lower() != v.lower() for idx, v in non_empty_r)
            ):
                row_pairs: list[str] = []
                for idx, k in non_empty_r:
                    val = nxt[idx] if idx < len(nxt) else ""
                    if val and k.lower() not in {"page", "inscode", "s.no", "sl.no"}:
                        row_pairs.append(f"{k}={val}")
                if row_pairs:
                    pairs.extend(row_pairs)
                    i += 2
                    continue
        non_empty = [v for v in row if v]
        if non_empty and len(non_empty) <= 6:
            pairs.append(" ".join(non_empty))
        i += 1
    return " | ".join(pairs)[:220]


def _split_banner_and_header(
    headers: list[str], rows: list[list[Any]], code_re: re.Pattern[str]
) -> tuple[list[str], list[list[Any]], str]:
    """Separate optional top metadata banner rows from the real inner table header row."""
    if not rows:
        return headers, rows, ""

    # Look at first up to 6 rows to find an inner header row containing both code & label header hints
    best_hdr_idx: int | None = None
    for idx in range(min(6, len(rows))):
        r = [_clean_ws(str(c or "")) for c in rows[idx]]
        non_empty = [v for v in r if v]
        if len(non_empty) < 2:
            continue
        # Must not contain actual structured item codes
        if any(_is_valid_code(v, code_re) for v in non_empty):
            continue
        has_code_hdr = any(CODE_HEADER_RE.search(v) and not PERSON_ID_HEADER_RE.search(v) for v in non_empty)
        has_lbl_hdr = any(LABEL_HEADER_RE.search(v) and not PERSON_ID_HEADER_RE.search(v) for v in non_empty)
        if has_code_hdr and has_lbl_hdr:
            # Prefer the LAST (innermost) header row within the top 6 rows
            best_hdr_idx = idx

    if best_hdr_idx is not None:
        banner_meta = _extract_banner_meta(rows[:best_hdr_idx]) if best_hdr_idx > 0 else ""
        eff_headers = [_clean_ws(str(c or "")) for c in rows[best_hdr_idx]]
        data_rows = rows[best_hdr_idx + 1 :]
        return eff_headers, data_rows, banner_meta

    # If row 0 duplicates headers, drop it from data_rows
    norm_h = [_clean_ws(str(c or "")) for c in headers]
    norm_r0 = [_clean_ws(str(c or "")) for c in rows[0]]
    if norm_h and norm_r0 == norm_h:
        return norm_h, rows[1:], ""

    return norm_h, rows, ""


def _best_section_context(
    table: dict[str, Any], banner_meta: str, page_headers: dict[int, str], fallback_file: str
) -> str:
    pno = int(table.get("page") or 0)
    parts: list[str] = []
    if banner_meta:
        parts.append(banner_meta)
    for key in ("table_heading", "section_context"):
        v = _clean_ws(str(table.get(key) or ""))
        if v and all(v[:40].lower() not in p.lower() for p in parts):
            parts.append(v)
    if not banner_meta:
        ph = _clean_ws(page_headers.get(pno, ""))
        if ph and all(ph[:40].lower() not in p.lower() for p in parts):
            parts.append(ph)
    joined = " | ".join(parts)[:240]
    return joined or fallback_file


def _parse_inline_code_label(cell: str, code_re: re.Pattern[str]) -> list[tuple[str, str]]:
    """Extract (code, label) pairs embedded in a single cell or multi-line block."""
    results: list[tuple[str, str]] = []
    raw_lines = [ln.strip() for ln in (cell or "").splitlines() if ln.strip()]
    for idx, ln in enumerate(raw_lines):
        m = re.match(r"^([A-Za-z0-9._/\-]{4,32})\s*(?:[-–—:|]+|\s{1,})\s*(.+)$", ln)
        if m:
            cand_code, cand_label = m.group(1).strip(), _clean_ws(m.group(2))
            if _is_valid_code(cand_code, code_re) and _is_plausible_label(cand_label):
                cand_label = re.sub(r"\s+(?:\d+(?:\.\d+)?(?:\s+|$)){2,}$", "", cand_label).strip()
                if _is_plausible_label(cand_label):
                    results.append((cand_code, cand_label))
                    continue
        if _is_valid_code(ln, code_re) and idx + 1 < len(raw_lines):
            nxt = _clean_ws(raw_lines[idx + 1])
            if not _is_valid_code(nxt, code_re) and _is_plausible_label(nxt):
                results.append((ln, nxt))
    return results


def _detect_columns(
    headers: list[str], rows: list[list[Any]], code_re: re.Pattern[str]
) -> tuple[int | None, int | None]:
    """Detect (code_col, label_col) universally via headers + cell value profiling."""
    ncols = max([len(headers)] + [len(r) for r in rows[:40]], default=0)
    if ncols < 2:
        return None, None

    norm_headers = [_clean_ws(str(headers[i])) if i < len(headers) else "" for i in range(ncols)]
    sample = rows[:60]

    code_scores: list[tuple[float, int]] = []
    label_scores: list[tuple[float, int]] = []

    for c in range(ncols):
        h = norm_headers[c]
        is_person_or_meta = bool(PERSON_ID_HEADER_RE.search(h))
        vals = [_clean_ws(str(r[c])) for r in sample if c < len(r) and _clean_ws(str(r[c]))]
        if not vals:
            continue

        code_hits = sum(1 for v in vals if _is_valid_code(v, code_re))
        label_hits = sum(1 for v in vals if not _is_valid_code(v, code_re) and _is_plausible_label(v))
        code_ratio = code_hits / len(vals)
        label_ratio = label_hits / len(vals)

        hs_code = 12.0 if (CODE_HEADER_RE.search(h) and not is_person_or_meta) else 0.0
        hs_label = 12.0 if (LABEL_HEADER_RE.search(h) and not is_person_or_meta) else 0.0

        if not is_person_or_meta and (code_ratio >= 0.45 or (hs_code > 0 and code_hits >= 1)):
            code_scores.append((hs_code + code_ratio * 10.0 + min(code_hits, 20) * 0.1, c))
        if not is_person_or_meta and (label_ratio >= 0.45 or (hs_label > 0 and label_hits >= 1)):
            avg_len = sum(len(v) for v in vals) / len(vals)
            len_bonus = min(avg_len / 12.0, 3.0)
            label_scores.append((hs_label + label_ratio * 10.0 + len_bonus, c))

    if not code_scores or not label_scores:
        return None, None

    code_scores.sort(reverse=True)
    best_code_col = code_scores[0][1]

    best_label_col: int | None = None
    best_label_val = -1e9
    for sc, c in label_scores:
        if c == best_code_col:
            continue
        # Allow 1-2 blank merged spacer columns to the right of code_col
        dist = c - best_code_col
        adj_bonus = 2.0 if 1 <= dist <= 3 else (0.5 if -2 <= dist <= -1 else 0.0)
        if sc + adj_bonus > best_label_val:
            best_label_val = sc + adj_bonus
            best_label_col = c

    return best_code_col, best_label_col


def _extract_records_from_dir(
    extract_dir: Path,
    display_name: str,
    code_re: re.Pattern[str],
    section_filter: re.Pattern[str] | None = None,
) -> list[Record]:
    """Extract all (code, label, page, section) records from an extract_pdf.py directory."""
    records: list[Record] = []
    page_headers = _extract_page_headers(extract_dir)
    tables_path = extract_dir / "tables.json"
    tables: list[dict[str, Any]] = []
    if tables_path.exists():
        try:
            loaded = json.loads(tables_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                tables = loaded
        except Exception:
            tables = []

    seen_keys: set[tuple[int, str, str]] = set()

    for t in tables:
        pno = int(t.get("page") or 0)
        raw_headers = [str(h or "") for h in (t.get("headers") or [])]
        raw_rows = t.get("rows") or []

        eff_headers, data_rows, banner_meta = _split_banner_and_header(raw_headers, raw_rows, code_re)
        sec = _best_section_context(t, banner_meta, page_headers, display_name)
        if section_filter and not section_filter.search(sec):
            continue

        # 1) Embedded pairs in headers themselves (common in consolidated grids)
        for hcell in eff_headers:
            for code, label in _parse_inline_code_label(hcell, code_re):
                nc, nl = _norm_code(code), _norm_label(label)
                k = (pno, nc, nl)
                if k not in seen_keys:
                    seen_keys.add(k)
                    records.append(Record(display_name, pno, code, label, nc, nl, sec, "cell_pair"))

        # 2) Structured (code_col, label_col) table rows
        code_col, label_col = _detect_columns(eff_headers, data_rows, code_re)
        if code_col is not None and label_col is not None:
            for row in data_rows:
                if code_col >= len(row) or label_col >= len(row):
                    continue
                raw_c = _clean_ws(str(row[code_col] or ""))
                raw_l = _clean_ws(str(row[label_col] or ""))
                if not raw_c or not raw_l:
                    continue
                if _is_valid_code(raw_c, code_re) and _is_plausible_label(raw_l):
                    nc, nl = _norm_code(raw_c), _norm_label(raw_l)
                    k = (pno, nc, nl)
                    if k not in seen_keys:
                        seen_keys.add(k)
                        records.append(Record(display_name, pno, raw_c, raw_l, nc, nl, sec, "table"))
                    continue
                for code, label in _parse_inline_code_label(str(row[code_col] or ""), code_re):
                    nc, nl = _norm_code(code), _norm_label(label)
                    k = (pno, nc, nl)
                    if k not in seen_keys:
                        seen_keys.add(k)
                        records.append(Record(display_name, pno, code, label, nc, nl, sec, "cell_pair"))
        else:
            # 3) Fallback: scan individual cells for embedded "CODE - LABEL" / "CODE\nLABEL" pairs
            for row in data_rows:
                for cell in row:
                    for code, label in _parse_inline_code_label(str(cell or ""), code_re):
                        nc, nl = _norm_code(code), _norm_label(label)
                        k = (pno, nc, nl)
                        if k not in seen_keys:
                            seen_keys.add(k)
                            records.append(Record(display_name, pno, code, label, nc, nl, sec, "cell_pair"))

    # 4) Fallback text-line scan in pages.db for "CODE - LABEL" / "CODE : LABEL" legend blocks
    db_path = extract_dir / "pages.db"
    if db_path.exists():
        try:
            conn = sqlite3.connect(str(db_path))
            for pno, hdr, content in conn.execute("SELECT page, header, content FROM pages ORDER BY page"):
                pno_i = int(pno)
                sec = page_headers.get(pno_i) or _clean_ws(hdr or "") or display_name
                if section_filter and not section_filter.search(sec):
                    continue
                for line in (content or "").splitlines():
                    ln = _clean_ws(line)
                    if not ln or len(ln) < 8:
                        continue
                    for m in re.finditer(
                        r"(?<![A-Za-z0-9])([A-Z0-9][A-Za-z0-9._/\-]{3,28})\s*[-–—:|]\s*([A-Za-z][A-Za-z0-9 &().,/'\-]{2,110}?)(?=\s{2,}[A-Z0-9]{4,}|\s*[-–—:|]\s*[A-Z0-9]{4,}|$)",
                        ln,
                    ):
                        cand_c, cand_l = m.group(1).strip(), _clean_ws(m.group(2))
                        if _is_valid_code(cand_c, code_re) and _is_plausible_label(cand_l):
                            cand_l = re.sub(r"\s+(?:\d+(?:\.\d+)?(?:\s+|$)){2,}$", "", cand_l).strip()
                            if not _is_plausible_label(cand_l):
                                continue
                            nc, nl = _norm_code(cand_c), _norm_label(cand_l)
                            k = (pno_i, nc, nl)
                            if k not in seen_keys:
                                seen_keys.add(k)
                                records.append(Record(display_name, pno_i, cand_c, cand_l, nc, nl, sec, "text_line"))
            conn.close()
        except Exception:
            pass

    return records


def _resolve_input(path_str: str, cache_root: Path) -> tuple[Path, str]:
    """Accept either an extract_pdf.py directory or a raw .pdf file."""
    p = Path(path_str).resolve()
    if not p.exists():
        raise FileNotFoundError(f"Input not found: {path_str}")
    if p.is_dir():
        meta = p / "metadata.json"
        name = p.name
        if meta.exists():
            try:
                m = json.loads(meta.read_text(encoding="utf-8"))
                src = m.get("source_file") or m.get("filename") or ""
                if src:
                    name = Path(src).name
            except Exception:
                pass
        return p, name

    h = hashlib.sha1(str(p).encode("utf-8")).hexdigest()[:10]
    out_dir = cache_root / f"{p.stem}_{h}"
    if not (out_dir / "tables.json").exists() and not (out_dir / "pages.db").exists():
        extract_script = Path(__file__).resolve().parent / "extract_pdf.py"
        if not extract_script.exists():
            raise FileNotFoundError(f"Sibling extract_pdf.py not found at {extract_script}")
        out_dir.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(
            [sys.executable, str(extract_script), str(p), str(out_dir)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"extract_pdf.py failed for {p.name}: {proc.stderr[:400]}")
    return out_dir, p.name


def _labels_match(norm_a: str, norm_b: str) -> bool:
    if not norm_a or not norm_b:
        return False
    if norm_a == norm_b:
        return True
    if norm_a.replace(" ", "") == norm_b.replace(" ", ""):
        return True
    return False


def _extract_scope_levels(text: str) -> set[str]:
    levels: set[str] = set()
    for m in SCOPE_LEVEL_RE.finditer(text or ""):
        val = m.group(1).upper().lstrip("0") or "0"
        if val in ROMAN_MAP:
            val = ROMAN_MAP[val]
        levels.add(val)
    return levels


def _short_section(sec: str) -> str:
    s = _clean_ws(sec)
    if "=" in s:
        kv_parts = []
        for p in s.split("|"):
            p = p.strip()
            if "=" in p:
                k, v = p.split("=", 1)
                v = v.strip()
                if len(v) > 48:
                    v = v[:45] + "..."
                kv_parts.append(f"{k.strip()}={v}")
        if kv_parts:
            s = " | ".join(kv_parts)
    return s[:160] + ("..." if len(s) > 160 else "")


def _find_near_matches(
    rec: Record,
    ref_by_code: dict[str, list[Record]],
    ref_all: list[Record],
    ref_codes_sorted: list[str],
) -> list[dict[str, Any]]:
    candidates: dict[str, tuple[str, float, Record]] = {}
    t_tokens = set(rec.norm_label.split())

    clen = len(rec.norm_code)
    pool = [c for c in ref_codes_sorted if abs(len(c) - clen) <= 2 and c != rec.norm_code]
    for close_c in difflib.get_close_matches(rec.norm_code, pool, n=6, cutoff=0.80):
        sample = ref_by_code[close_c][0]
        r_tokens = set(sample.norm_label.split())
        lbl_overlap = (len(t_tokens & r_tokens) / max(len(t_tokens), len(r_tokens))) if (t_tokens and r_tokens) else 0.0
        lbl_ratio = difflib.SequenceMatcher(None, rec.norm_label, sample.norm_label).ratio()
        # Filter out unrelated sequential IDs that happen to share a common prefix
        if lbl_overlap >= 0.35 or lbl_ratio >= 0.55:
            sim = difflib.SequenceMatcher(None, rec.norm_code, close_c).ratio()
            candidates[close_c] = ("close_code+label", round(max(sim, lbl_ratio), 3), sample)

    if t_tokens:
        seen_c: set[str] = set()
        for r in ref_all:
            if r.norm_code == rec.norm_code or r.norm_code in seen_c:
                continue
            seen_c.add(r.norm_code)
            r_tokens = set(r.norm_label.split())
            if not r_tokens:
                continue
            overlap = len(t_tokens & r_tokens) / max(len(t_tokens), len(r_tokens))
            ratio = difflib.SequenceMatcher(None, rec.norm_label, r.norm_label).ratio()
            if overlap >= 0.66 or ratio >= 0.80:
                score = round(max(overlap, ratio), 3)
                prev = candidates.get(r.norm_code)
                if prev is None or score > prev[1]:
                    reason = "close_code+label" if prev else "close_label"
                    candidates[r.norm_code] = (reason, score, r)

    out: list[dict[str, Any]] = []
    t_levels = _extract_scope_levels(f"{rec.file} {rec.section}")
    for _, (reason, score, r) in sorted(candidates.items(), key=lambda kv: -kv[1][1])[:4]:
        r_levels = _extract_scope_levels(f"{r.file} {r.section}")
        scope_diff = bool(t_levels and r_levels and t_levels.isdisjoint(r_levels))
        out.append({
            "reason": reason,
            "similarity": score,
            "ref_code": r.code,
            "ref_label": r.label,
            "ref_file": r.file,
            "ref_page": r.page,
            "ref_section": _short_section(r.section),
            "target_levels": sorted(t_levels),
            "ref_levels": sorted(r_levels),
            "scope_diff_warning": scope_diff,
            "note": (
                "Different section/level scope detected — likely a distinct item, not a mismatch; verify scope before flagging."
                if scope_diff
                else "Similar code or label in reference — inspect both contexts before calling it a mismatch."
            ),
        })
    return out


def _dedupe_records_per_file(records: list[Record]) -> list[Record]:
    """Deduplicate identical (file, norm_code) keeping richest structured table label & earliest page."""
    by_key: dict[tuple[str, str], Record] = {}
    for r in records:
        key = (r.file, r.norm_code)
        prev = by_key.get(key)
        if prev is None:
            by_key[key] = r
        else:
            prev_prio = 2 if prev.source == "table" else (1 if prev.source == "cell_pair" else 0)
            cur_prio = 2 if r.source == "table" else (1 if r.source == "cell_pair" else 0)
            if cur_prio > prev_prio or (cur_prio == prev_prio and len(r.label) > len(prev.label)):
                by_key[key] = Record(
                    file=r.file,
                    page=min(prev.page, r.page),
                    code=r.code,
                    label=r.label,
                    norm_code=r.norm_code,
                    norm_label=r.norm_label,
                    section=r.section if len(r.section) >= len(prev.section) else prev.section,
                    source=r.source,
                )
    return sorted(by_key.values(), key=lambda x: (x.file, x.page, x.code))


def reconcile(
    ref_inputs: list[str],
    target_inputs: list[str],
    ref_section_regex: str | None = None,
    code_regex: str | None = None,
    keep_duplicates: bool = False,
) -> dict[str, Any]:
    code_re = re.compile(code_regex) if code_regex else DEFAULT_CODE_RE
    sec_re = re.compile(ref_section_regex, re.IGNORECASE) if ref_section_regex else None

    with tempfile.TemporaryDirectory(prefix="reconcile_docs_") as tmp:
        cache_root = Path(tmp)

        ref_files_loaded: list[str] = []
        ref_records: list[Record] = []
        for ri in ref_inputs:
            rdir, rname = _resolve_input(ri, cache_root)
            ref_files_loaded.append(rname)
            ref_records.extend(_extract_records_from_dir(rdir, rname, code_re, sec_re))

        # Index all reference occurrences by normalized code (prefer structured table rows first)
        ref_by_code: dict[str, list[Record]] = defaultdict(list)
        for r in sorted(
            ref_records,
            key=lambda x: (0 if x.source == "table" else (1 if x.source == "cell_pair" else 2), x.page),
        ):
            ref_by_code[r.norm_code].append(r)

        target_files_loaded: list[str] = []
        raw_targets: list[Record] = []
        for ti in target_inputs:
            tdir, tname = _resolve_input(ti, cache_root)
            target_files_loaded.append(tname)
            recs = _extract_records_from_dir(tdir, tname, code_re, None)
            raw_targets.extend(recs if keep_duplicates else _dedupe_records_per_file(recs))

        target_by_code: dict[str, list[Record]] = defaultdict(list)
        for tr in raw_targets:
            target_by_code[tr.norm_code].append(tr)

        ref_codes_sorted = sorted(ref_by_code.keys())

        buckets: dict[str, list[dict[str, Any]]] = {
            "exact_match_in_ref": [],
            "code_match_label_diff_in_ref": [],
            "not_in_ref_cross_matched_in_targets": [],
            "not_in_ref_target_label_conflict": [],
            "not_in_ref_single_file_only": [],
        }
        near_matches_review: list[dict[str, Any]] = []
        ref_section_counter: Counter[str] = Counter()
        per_file_counts: dict[str, dict[str, int]] = {
            fn: {
                "total": 0,
                "exact_match_in_ref": 0,
                "code_match_label_diff_in_ref": 0,
                "not_in_ref_cross_matched_in_targets": 0,
                "not_in_ref_target_label_conflict": 0,
                "not_in_ref_single_file_only": 0,
            }
            for fn in target_files_loaded
        }

        for tr in raw_targets:
            if tr.file not in per_file_counts:
                per_file_counts[tr.file] = {k: 0 for k in next(iter(per_file_counts.values())).keys()}
            per_file_counts[tr.file]["total"] += 1

            ref_hits = ref_by_code.get(tr.norm_code, [])
            if ref_hits:
                matched_hits = [h for h in ref_hits if _labels_match(tr.norm_label, h.norm_label)]
                if matched_hits:
                    primary = matched_hits[0]
                    sec_key = _short_section(primary.section)
                    ref_section_counter[sec_key] += 1
                    all_secs = sorted({_short_section(h.section) for h in matched_hits})
                    all_pages = sorted({h.page for h in matched_hits})
                    item = {
                        "file": tr.file,
                        "page": tr.page,
                        "code": tr.code,
                        "label": tr.label,
                        "target_section": _short_section(tr.section),
                        "ref_file": primary.file,
                        "ref_page": primary.page,
                        "ref_pages": all_pages,
                        "ref_label": primary.label,
                        "ref_section": sec_key,
                        "all_ref_sections": all_secs,
                    }
                    buckets["exact_match_in_ref"].append(item)
                    per_file_counts[tr.file]["exact_match_in_ref"] += 1
                else:
                    best = max(
                        ref_hits,
                        key=lambda h: difflib.SequenceMatcher(None, tr.norm_label, h.norm_label).ratio(),
                    )
                    sec_key = _short_section(best.section)
                    ref_section_counter[sec_key] += 1
                    item = {
                        "file": tr.file,
                        "page": tr.page,
                        "code": tr.code,
                        "target_label": tr.label,
                        "target_section": _short_section(tr.section),
                        "ref_file": best.file,
                        "ref_page": best.page,
                        "ref_label": best.label,
                        "ref_section": sec_key,
                        "similarity": round(
                            difflib.SequenceMatcher(None, tr.norm_label, best.norm_label).ratio(), 3
                        ),
                    }
                    buckets["code_match_label_diff_in_ref"].append(item)
                    per_file_counts[tr.file]["code_match_label_diff_in_ref"] += 1
            else:
                others = [o for o in target_by_code[tr.norm_code] if o.file != tr.file]
                if others:
                    all_labels_agree = all(_labels_match(tr.norm_label, o.norm_label) for o in others)
                    other_refs = [{"file": o.file, "page": o.page, "label": o.label} for o in others]
                    item = {
                        "file": tr.file,
                        "page": tr.page,
                        "code": tr.code,
                        "label": tr.label,
                        "target_section": _short_section(tr.section),
                        "other_target_files": other_refs,
                    }
                    if all_labels_agree:
                        buckets["not_in_ref_cross_matched_in_targets"].append(item)
                        per_file_counts[tr.file]["not_in_ref_cross_matched_in_targets"] += 1
                    else:
                        buckets["not_in_ref_target_label_conflict"].append(item)
                        per_file_counts[tr.file]["not_in_ref_target_label_conflict"] += 1
                else:
                    item = {
                        "file": tr.file,
                        "page": tr.page,
                        "code": tr.code,
                        "label": tr.label,
                        "target_section": _short_section(tr.section),
                    }
                    buckets["not_in_ref_single_file_only"].append(item)
                    per_file_counts[tr.file]["not_in_ref_single_file_only"] += 1

                nms = _find_near_matches(tr, ref_by_code, ref_records, ref_codes_sorted)
                if nms:
                    near_matches_review.append({
                        "file": tr.file,
                        "page": tr.page,
                        "code": tr.code,
                        "label": tr.label,
                        "target_section": _short_section(tr.section),
                        "candidates": nms,
                    })

        # HARD MATHEMATICAL ASSERTIONS (zero silent drops, zero mental subtraction)
        total_entries = len(raw_targets)
        bucket_sum = sum(len(v) for v in buckets.values())
        assert bucket_sum == total_entries, (
            f"Entry bucket invariant failed: {bucket_sum} != {total_entries}"
        )
        for fn, fc in per_file_counts.items():
            row_sum = (
                fc["exact_match_in_ref"]
                + fc["code_match_label_diff_in_ref"]
                + fc["not_in_ref_cross_matched_in_targets"]
                + fc["not_in_ref_target_label_conflict"]
                + fc["not_in_ref_single_file_only"]
            )
            assert row_sum == fc["total"], f"Per-file invariant failed for {fn}: {row_sum} != {fc['total']}"

        unique_buckets: dict[str, list[str]] = {
            "exact_match_in_ref": [],
            "code_match_label_diff_in_ref": [],
            "not_in_ref_cross_matched_in_targets": [],
            "not_in_ref_target_label_conflict": [],
            "not_in_ref_single_file_only": [],
        }
        for nc, recs in sorted(target_by_code.items()):
            ref_hits = ref_by_code.get(nc, [])
            if ref_hits:
                if all(any(_labels_match(r.norm_label, h.norm_label) for h in ref_hits) for r in recs):
                    unique_buckets["exact_match_in_ref"].append(nc)
                else:
                    unique_buckets["code_match_label_diff_in_ref"].append(nc)
            else:
                distinct_files = {r.file for r in recs}
                if len(distinct_files) > 1:
                    first = recs[0]
                    if all(_labels_match(first.norm_label, r.norm_label) for r in recs[1:]):
                        unique_buckets["not_in_ref_cross_matched_in_targets"].append(nc)
                    else:
                        unique_buckets["not_in_ref_target_label_conflict"].append(nc)
                else:
                    unique_buckets["not_in_ref_single_file_only"].append(nc)

        unique_total = len(target_by_code)
        assert sum(len(v) for v in unique_buckets.values()) == unique_total, (
            "Unique-code bucket invariant failed"
        )

        multi_section_warning = len(ref_section_counter) > 1

        return {
            "inventory": {
                "ref_files_loaded": ref_files_loaded,
                "target_files_loaded": target_files_loaded,
                "ref_section_filter": ref_section_regex,
                "ref_unique_codes_indexed": len(ref_by_code),
            },
            "summary": {
                "total_target_entries": total_entries,
                "in_ref_total": len(buckets["exact_match_in_ref"]) + len(buckets["code_match_label_diff_in_ref"]),
                "not_in_ref_total": (
                    len(buckets["not_in_ref_cross_matched_in_targets"])
                    + len(buckets["not_in_ref_target_label_conflict"])
                    + len(buckets["not_in_ref_single_file_only"])
                ),
                "entry_buckets": {k: len(v) for k, v in buckets.items()},
                "entry_bucket_invariant_ok": True,
                "unique_target_codes": unique_total,
                "unique_code_buckets": {k: len(v) for k, v in unique_buckets.items()},
                "unique_code_invariant_ok": True,
                "ref_sections_distribution": dict(ref_section_counter.most_common()),
                "multi_section_ref_warning": multi_section_warning,
            },
            "per_file": per_file_counts,
            "buckets": buckets,
            "near_matches_for_review": near_matches_review,
        }


def _print_compact_report(report: dict[str, Any]) -> None:
    inv = report["inventory"]
    sm = report["summary"]
    eb = sm["entry_buckets"]
    ub = sm["unique_code_buckets"]

    print("=== RECONCILIATION INVENTORY ===")
    print(f"Ref files loaded ({len(inv['ref_files_loaded'])}): {', '.join(inv['ref_files_loaded'])}")
    print(f"Target files loaded ({len(inv['target_files_loaded'])}): {', '.join(inv['target_files_loaded'])}")
    print(f"Ref unique codes indexed: {inv['ref_unique_codes_indexed']}")
    if inv["ref_section_filter"]:
        print(f"Ref section filter: {inv['ref_section_filter']}")

    print("\n=== VERIFIED BUCKET TOTALS (ASSERTED 100% SUM) ===")
    print(
        f"Total target entries: {sm['total_target_entries']} "
        f"(In ref: {sm['in_ref_total']} | Not in ref: {sm['not_in_ref_total']})"
    )
    print(f"  1. exact_match_in_ref                  : {eb['exact_match_in_ref']} entries | {ub['exact_match_in_ref']} unique codes")
    print(f"  2. code_match_label_diff_in_ref        : {eb['code_match_label_diff_in_ref']} entries | {ub['code_match_label_diff_in_ref']} unique codes")
    print(f"  3. not_in_ref_cross_matched_in_targets : {eb['not_in_ref_cross_matched_in_targets']} entries | {ub['not_in_ref_cross_matched_in_targets']} unique codes")
    print(f"  4. not_in_ref_target_label_conflict    : {eb['not_in_ref_target_label_conflict']} entries | {ub['not_in_ref_target_label_conflict']} unique codes")
    print(f"  5. not_in_ref_single_file_only         : {eb['not_in_ref_single_file_only']} entries | {ub['not_in_ref_single_file_only']} unique codes")
    print(f"  SUM CHECK: {sum(eb.values())} == {sm['total_target_entries']} (entries) | {sum(ub.values())} == {sm['unique_target_codes']} (unique codes) [OK]")

    print("\n=== PER-FILE BREAKDOWN ===")
    print(f"{'File':<32} {'Total':>5} {'RefOK':>5} {'LblDf':>5} {'XMtch':>5} {'XConf':>5} {'Only1':>5}")
    for fn, fc in report["per_file"].items():
        print(
            f"{fn[:32]:<32} {fc['total']:>5} {fc['exact_match_in_ref']:>5} "
            f"{fc['code_match_label_diff_in_ref']:>5} {fc['not_in_ref_cross_matched_in_targets']:>5} "
            f"{fc['not_in_ref_target_label_conflict']:>5} {fc['not_in_ref_single_file_only']:>5}"
        )

    if sm["ref_sections_distribution"]:
        print("\n=== REFERENCE SECTION PROVENANCE ===")
        if sm["multi_section_ref_warning"]:
            print("WARNING: Matched codes came from MULTIPLE reference sections — verify whether every section belongs to the requested scope!")
        for sec, cnt in sm["ref_sections_distribution"].items():
            print(f"  [{cnt:>2} hits] {sec}")

    buckets = report["buckets"]
    if buckets["code_match_label_diff_in_ref"]:
        print("\n=== CODE MATCH WITH LABEL DIFFERENCE IN REF ===")
        for it in buckets["code_match_label_diff_in_ref"]:
            print(
                f"  {it['code']} | {it['file']} p.{it['page']}: '{it['target_label']}' "
                f"vs REF ({it['ref_file']} p.{it['ref_page']}): '{it['ref_label']}' | ref_sec={it['ref_section']}"
            )

    if buckets["not_in_ref_target_label_conflict"]:
        print("\n=== NOT IN REF: LABEL CONFLICT ACROSS TARGET FILES ===")
        for it in buckets["not_in_ref_target_label_conflict"]:
            others = ", ".join(f"{o['file']} p.{o['page']}: '{o['label']}'" for o in it["other_target_files"])
            print(f"  {it['code']} | {it['file']} p.{it['page']}: '{it['label']}' vs [{others}]")

    if buckets["not_in_ref_single_file_only"]:
        print("\n=== NOT IN REF: SINGLE TARGET FILE ONLY (ZERO CROSS-MATCH) ===")
        for it in buckets["not_in_ref_single_file_only"]:
            print(f"  {it['code']} | {it['file']} p.{it['page']}: '{it['label']}'")

    if buckets["not_in_ref_cross_matched_in_targets"]:
        print("\n=== NOT IN REF: CROSS-MATCHED ACROSS TARGET FILES ===")
        for it in buckets["not_in_ref_cross_matched_in_targets"]:
            others = ", ".join(f"{o['file']} p.{o['page']}" for o in it["other_target_files"])
            print(f"  {it['code']} | {it['file']} p.{it['page']}: '{it['label']}' <-> [{others}]")

    if report["near_matches_for_review"]:
        print("\n=== NEAR-MATCHES FOR SCOPE REVIEW (NOT AUTO-COUNTED AS MISMATCHES) ===")
        for nm in report["near_matches_for_review"]:
            print(f"  TARGET: {nm['code']} ('{nm['label']}') | {nm['file']} p.{nm['page']} | sec={nm['target_section']}")
            for c in nm["candidates"]:
                flag = "SCOPE-DIFF" if c["scope_diff_warning"] else "REVIEW"
                print(
                    f"    [{flag}] {c['reason']} ({c['similarity']}) -> REF {c['ref_code']} ('{c['ref_label']}') "
                    f"| {c['ref_file']} p.{c['ref_page']} | sec={c['ref_section']}"
                )


def main() -> int:
    ap = argparse.ArgumentParser(description="Universal cross-document PDF code/label reconciler")
    ap.add_argument("--ref", action="append", required=True, help="Reference extract dir or PDF (repeatable)")
    ap.add_argument("--targets", nargs="+", required=True, help="One or more target extract dirs or PDFs")
    ap.add_argument("--ref-section", help="Optional regex restricting reference records to matching section/heading")
    ap.add_argument("--code-regex", help="Optional custom regex for code/ID tokens")
    ap.add_argument("--keep-duplicates", action="store_true", help="Keep repeated codes within the same target file")
    ap.add_argument("--out", help="Optional output path for full JSON reconciliation report")
    ap.add_argument("--json", action="store_true", help="Print JSON instead of compact text summary")
    args = ap.parse_args()

    report = reconcile(
        ref_inputs=args.ref,
        target_inputs=args.targets,
        ref_section_regex=args.ref_section,
        code_regex=args.code_regex,
        keep_duplicates=args.keep_duplicates,
    )

    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        _print_compact_report(report)
        if args.out:
            print(f"\nFull JSON written to: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
