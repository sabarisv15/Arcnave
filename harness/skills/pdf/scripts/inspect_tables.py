#!/usr/bin/env python3
"""
Universal offline tabular profiler & SQLite normalizer for the pdf skill.
Works on ANY structured PDF extracted via extract_pdf.py (tables.json), as well as
direct .xlsx workbooks and .docx documents:
- Auto-separates repeating top key-value metadata banners from actual data column headers.
- Auto-flattens 2-row grouped headers (e.g. merged category + sub-column headers).
- Stitches multi-page continuation tables (via extract_pdf.py continuation metadata or
  header-less same-width continuation matching) into unified SQLite tables (tables.db).
- Auto-detects multi-row grouped records and forward-fills leading ID columns safely.
- Auto-adds `<col>__num REAL` numeric shadow columns alongside verbatim `TEXT` columns
  for Indian/Western commas, accounting parentheses, currency symbols, and Cr/Dr suffixes.
- Uses header-agnostic wide-grid detection (>=4 repeating homogeneous value columns,
  or >=3 sequential numeric columns) to build a 1NF `<table_name>_cells` table storing
  BOTH full verbatim `cell_value` and `last_token`, always emitting `distinct_cell_values`
  and an explicit probe_note in stdout and tables_profile.json.
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path
from typing import Any

TOTAL_ROW_RE = re.compile(r"^\s*(?:grand\s+total|sub[\s-]*total|total(?:\(s\))?|summary)\b", re.I)
NUM_OR_DATE_RE = re.compile(r"^[\d,.\s/%:+-]+$|^\d{1,2}[/-]\d{1,2}[/-]\d{2,4}$")
CURRENCY_PREFIX_RE = re.compile(r"^(?:₹|rs\.?|inr|usd|eur|gbp|\$|€|£)\s*", re.I)
PURE_NUM_RE = re.compile(r"^[+-]?\d{1,3}(?:,\d{2,3})*(?:\.\d+)?$|^[+-]?\d+(?:\.\d+)?$")

PROBE_NOTE = (
    "Always inspect BOTH verbatim `cell_value` distinct counts AND `last_token` summary before filtering "
    "(composite coded strings such as '10 X Y Z' share a `last_token` even when full strings vary). "
    "Each `<table>_cells` table is SELF-CONTAINED (already includes all row identifier and `meta_*` columns): "
    "query `<table>_cells` directly and NEVER JOIN `<table>` with `<table>_cells` (causes Cartesian row multiplication)."
)


def _clean_ident(raw: str, idx: int) -> str:
    s = (raw or "").strip()
    if s in ("#", "##", "###", "S.No", "Sl.No", "S.No.", "Sl.No.", "Sr.No", "Sr.No."):
        return "row_no"
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower()
    if not s:
        return f"col_{idx + 1}"
    if s[0].isdigit():
        s = f"c_{s}"
    return s[:48]


def _make_unique_cols(names: list[str]) -> list[str]:
    seen: Counter[str] = Counter()
    out: list[str] = []
    reserved = {"page", "table_index", "table_heading", "row_in_table", "is_continuation"}
    for n in names:
        base = f"d_{n}" if n in reserved else n
        seen[base] += 1
        out.append(base if seen[base] == 1 else f"{base}_{seen[base]}")
    return out


def _parse_numeric_value(val: str) -> float | None:
    """
    Universally parse numeric/currency strings into float:
    supports Indian commas (1,23,456.78), Western commas (1,234,567.89),
    accounting parentheses ((500.00) -> -500.0), leading +/- signs,
    currency prefixes (Rs., ₹, $, INR), % suffix, and Cr/Dr suffixes.
    """
    s = (val or "").strip()
    if not s or s in ("-", "--", "—", "N/A", "NA", "nil", "NIL"):
        return None
    # Reject dates or times
    if re.search(r"\d[/-]\d|\d:\d", s):
        return None

    sign = 1.0
    # Accounting parentheses: (1,234.56)
    if s.startswith("(") and s.endswith(")"):
        sign = -1.0
        s = s[1:-1].strip()

    # Trailing Cr / Dr suffix
    m_cd = re.search(r"\s*(cr|dr)\.?\s*$", s, re.I)
    if m_cd:
        if m_cd.group(1).lower() == "dr":
            sign *= -1.0
        s = s[: m_cd.start()].strip()

    # Strip currency prefix and trailing %
    s = CURRENCY_PREFIX_RE.sub("", s).strip()
    if s.endswith("%"):
        s = s[:-1].strip()

    if not PURE_NUM_RE.fullmatch(s):
        return None
    try:
        return sign * float(s.replace(",", ""))
    except ValueError:
        return None


LONG_ID_OR_TUPLE_RE = re.compile(r"^\d{5,}$|^\d+-\d+-\d+$")


def _row_type_sig(row: list[str]) -> tuple[str, ...]:
    sig: list[str] = []
    for c in row:
        s = (c or "").strip()
        if not s:
            sig.append("")
        elif NUM_OR_DATE_RE.fullmatch(s) or LONG_ID_OR_TUPLE_RE.fullmatch(s):
            sig.append("N")
        else:
            sig.append("T")
    return tuple(sig)


def _has_sequential_pair(r1: list[str], r2: list[str]) -> bool:
    for a, b in zip(r1, r2):
        sa, sb = (a or "").strip(), (b or "").strip()
        if sa.isdigit() and sb.isdigit() and len(sa) <= 4 and len(sb) <= 4:
            if int(sb) == int(sa) + 1:
                return True
    return False


def _is_label_cell(val: str) -> bool:
    s = (val or "").strip()
    if not s or len(s) > 42:
        return False
    if LONG_ID_OR_TUPLE_RE.fullmatch(s):
        return False
    if re.fullmatch(r"\d{1,2}", s):
        return True
    if NUM_OR_DATE_RE.fullmatch(s):
        return False
    return True


def _looks_like_header_row(row: list[str]) -> bool:
    non_empty = [c.strip() for c in row if c.strip()]
    if len(non_empty) < 2:
        return False
    # Never classify a row containing long numeric IDs/codes (>=5 digits) or N-N-N tuples as column headers
    if any(LONG_ID_OR_TUPLE_RE.fullmatch(c) for c in non_empty):
        return False
    label_ok = sum(1 for c in non_empty if _is_label_cell(c))
    distinct_ratio = len(set(non_empty)) / len(non_empty)
    return (label_ok / len(non_empty)) >= 0.75 and distinct_ratio >= 0.65


def _looks_like_sub_header_row(top: list[str], sub: list[str]) -> bool:
    """Detect 2-row grouped header: top has sparse group titles, sub has short repeated sub-labels."""
    top_ne = [i for i, c in enumerate(top) if c.strip()]
    sub_ne = [i for i, c in enumerate(sub) if c.strip()]
    if len(sub_ne) < 3 or len(top_ne) >= len(sub_ne):
        return False
    sub_vals = [sub[i].strip() for i in sub_ne]
    if any(len(v) > 20 or re.fullmatch(r"[\d,]+(?:\.\d+)?", v) for v in sub_vals):
        return False
    has_repeats = len(set(sub_vals)) < len(sub_vals)
    fills_gaps = sum(1 for i in sub_ne if not top[i].strip()) >= 2
    return has_repeats or fills_gaps


def _detect_banner_and_headers(rows: list[list[str]]):
    """
    Universally separate optional top key-value banner rows + 1-or-2-row column headers from data rows.
    Returns: (banner_meta: dict[str, str], headers: list[str], data_rows: list[list[str]], has_explicit_header: bool)
    """
    if not rows:
        return {}, [], [], False

    width = max(len(r) for r in rows)
    norm = [[(r[c].strip() if c < len(r) else "") for c in range(width)] for r in rows]
    keep = [c for c in range(width) if any(r[c] for r in norm)]
    if not keep:
        return {}, [], [], False
    norm = [[r[c] for c in keep] for r in norm]
    width = len(keep)

    banner_meta: dict[str, str] = {}
    start = 0

    if len(norm) >= 4:
        r0, r1, r2 = norm[0], norm[1], norm[2]
        r0_ne = [c for c in range(width) if r0[c]]
        r2_ne = [c for c in range(width) if r2[c]]
        same_col_overlap = sum(
            1 for c in range(width) if r1[c] and r2[c] and r1[c].lower() == r2[c].lower()
        )
        r1_r2_same_shape = (set(r0_ne) == set(r2_ne)) and (_row_type_sig(r1) == _row_type_sig(r2))
        if (
            len(r0_ne) >= 2
            and _looks_like_header_row(r0)
            and _looks_like_header_row(r2)
            and len(r2_ne) >= len(r0_ne)
            and same_col_overlap == 0
            and not _has_sequential_pair(r1, r2)
            and not r1_r2_same_shape
        ):
            aligned_vals = sum(1 for c in r0_ne if r1[c])
            if aligned_vals >= max(2, int(0.6 * len(r0_ne))) and set(r0[c] for c in r0_ne) != set(r1[c] for c in r0_ne):
                for c in r0_ne:
                    k = _clean_ident(r0[c], c)
                    if r1[c]:
                        banner_meta[k] = r1[c]
                start = 2

    if start >= len(norm):
        return banner_meta, [f"col_{i+1}" for i in range(width)], [], False

    sub_rows = norm[start:]
    keep_sub = [c for c in range(width) if any(r[c] for r in sub_rows)]
    if not keep_sub:
        return banner_meta, [], [], False
    sub_rows = [[r[c] for c in keep_sub] for r in sub_rows]
    sub_w = len(keep_sub)

    if len(sub_rows) >= 3 and _looks_like_sub_header_row(sub_rows[0], sub_rows[1]):
        top_row = sub_rows[0]
        sub_row = sub_rows[1]
        combined: list[str] = []
        last_top = ""
        for c in range(sub_w):
            if top_row[c]:
                last_top = top_row[c]
            sub_val = sub_row[c]
            if last_top and sub_val and last_top != sub_val:
                combined.append(f"{last_top}_{sub_val}")
            elif sub_val:
                combined.append(sub_val)
            elif top_row[c]:
                combined.append(top_row[c])
            else:
                combined.append(f"col_{c+1}")
        headers = _make_unique_cols([_clean_ident(h, i) for i, h in enumerate(combined)])
        return banner_meta, headers, sub_rows[2:], True

    if len(sub_rows) >= 2 and _looks_like_header_row(sub_rows[0]):
        headers = _make_unique_cols([_clean_ident(h, i) for i, h in enumerate(sub_rows[0])])
        return banner_meta, headers, sub_rows[1:], True

    headers = [f"col_{i+1}" for i in range(sub_w)]
    return banner_meta, headers, sub_rows, False


def _detect_leading_id_prefix(records: list[dict], cols: list[str]) -> int:
    if len(records) < 3 or len(cols) < 3:
        return 0

    best_k = 0
    max_k = min(4, len(cols) - 2)
    for k in range(1, max_k + 1):
        full_prefix = 0
        blank_prefix_with_rest = 0
        partial_prefix = 0
        for rec in records:
            vals = rec["vals"]
            first_ne = next((v for v in vals if v), "")
            if TOTAL_ROW_RE.match(first_ne):
                continue
            pref = vals[:k]
            rest = vals[k:]
            if not any(rest):
                continue
            filled = sum(1 for v in pref if v)
            if filled == k:
                full_prefix += 1
            elif filled == 0:
                blank_prefix_with_rest += 1
            else:
                partial_prefix += 1
        if full_prefix >= 2 and blank_prefix_with_rest >= 2 and partial_prefix <= max(2, int(0.1 * (full_prefix + blank_prefix_with_rest))):
            best_k = k
    return best_k


def _last_token(val: str) -> str:
    parts = val.split()
    return parts[-1] if parts else ""


# ---------------------------------------------------------------------------
# Header-Agnostic Wide-Grid Detector
# ---------------------------------------------------------------------------
def _detect_wide_grid_columns(
    records: list[dict],
    headers: list[str],
    id_prefix_len: int,
) -> list[int]:
    """
    Universally detect repeating homogeneous value-grid columns regardless of header naming:
    1. Sequential numeric headers (c_1..c_n) when >= 3 exist.
    2. Header-agnostic matrix/grid detection: any >= 4 repeating homogeneous value columns
       (e.g., Jan..Dec, Q1..Q4, subject/branch/metric codes) sharing numeric or short-token
       value distributions, excluding leading ID columns.
    """
    # Fast-path 1: classic sequential c_1..c_n grid
    seq_ci = [ci for ci, h in enumerate(headers) if ci >= id_prefix_len and re.fullmatch(r"c_\d+", h)]
    if len(seq_ci) >= 3:
        return seq_ci

    if len(headers) - id_prefix_len < 4 or not records:
        return []

    # Profile each candidate column after leading ID prefix
    col_profiles: list[dict[str, Any]] = []
    for ci in range(id_prefix_len, len(headers)):
        vals = [rec["vals"][ci] for rec in records if rec["vals"][ci]]
        if not vals:
            continue
        num_ok = sum(1 for v in vals if _parse_numeric_value(v) is not None)
        num_ratio = num_ok / len(vals)
        avg_len = sum(len(v) for v in vals) / len(vals)
        uniq_ratio = len(set(vals)) / len(vals)
        tokens = {_last_token(v) for v in vals if _last_token(v)}
        col_profiles.append({
            "ci": ci,
            "name": headers[ci],
            "count": len(vals),
            "num_ratio": num_ratio,
            "avg_len": avg_len,
            "uniq_ratio": uniq_ratio,
            "tokens": tokens,
        })

    if len(col_profiles) < 4:
        return []

    # Check A: >= 4 homogeneous numeric value columns (e.g. Jan..Dec, Q1..Q4, metric columns)
    # Exclude leading row_no / serial / year-like ID columns by requiring them not to be pure 1..N row_no
    num_cols = [
        p["ci"]
        for p in col_profiles
        if p["num_ratio"] >= 0.80 and p["name"] not in ("row_no", "s_no", "sl_no", "sr_no")
    ]
    if len(num_cols) >= 4:
        # Prefer contiguous block of >=4 numeric columns if present
        best_run: list[int] = []
        cur_run: list[int] = [num_cols[0]]
        for ci in num_cols[1:]:
            if ci == cur_run[-1] + 1:
                cur_run.append(ci)
            else:
                if len(cur_run) > len(best_run):
                    best_run = cur_run
                cur_run = [ci]
        if len(cur_run) > len(best_run):
            best_run = cur_run
        if len(best_run) >= 4:
            return best_run

    # Check B: >= 4 homogeneous short-code / categorical value columns sharing overlapping vocabulary
    short_cols = [p for p in col_profiles if p["avg_len"] <= 20 and p["num_ratio"] < 0.80]
    if len(short_cols) >= 4:
        # Find columns that share token vocabulary with at least 2 other short columns
        shared_ci: list[int] = []
        for p in short_cols:
            peers = sum(
                1
                for q in short_cols
                if q["ci"] != p["ci"]
                and p["tokens"]
                and q["tokens"]
                and (len(p["tokens"] & q["tokens"]) / max(1, min(len(p["tokens"]), len(q["tokens"])))) >= 0.25
            )
            if peers >= 2:
                shared_ci.append(p["ci"])
        if len(shared_ci) >= 4:
            return sorted(shared_ci)

    return []


# ---------------------------------------------------------------------------
# Office (.xlsx, .docx) Table Loaders
# ---------------------------------------------------------------------------
def _load_tables_from_xlsx(xlsx_path: Path) -> list[dict[str, Any]]:
    import openpyxl

    wb = openpyxl.load_workbook(str(xlsx_path), data_only=True)
    tables: list[dict[str, Any]] = []
    t_idx = 0

    for s_idx, sheet_name in enumerate(wb.sheetnames, start=1):
        ws = wb[sheet_name]
        if hasattr(ws, "reset_dimensions"):
            ws.reset_dimensions()

        # Build merged-cell value map so merged header/label cells expand cleanly
        merged_map: dict[tuple[int, int], Any] = {}
        for mrange in list(ws.merged_cells.ranges):
            top_val = ws.cell(mrange.min_row, mrange.min_col).value
            for r in range(mrange.min_row, mrange.max_row + 1):
                for c in range(mrange.min_col, mrange.max_col + 1):
                    merged_map[(r, c)] = top_val

        rows: list[list[str]] = []
        for r_i, row_cells in enumerate(ws.iter_rows(values_only=False), start=1):
            vals: list[str] = []
            for c_i, cell in enumerate(row_cells, start=1):
                v = cell.value
                if v is None and (r_i, c_i) in merged_map:
                    v = merged_map[(r_i, c_i)]
                vals.append("" if v is None else " ".join(str(v).split()))
            if any(vals):
                rows.append(vals)

        if rows:
            t_idx += 1
            tables.append({
                "table_index": t_idx,
                "page": s_idx,
                "page_header": f"Sheet: {sheet_name}",
                "section_context": f"Sheet: {sheet_name}",
                "row_count": len(rows),
                "col_count": max(len(r) for r in rows),
                "headers": rows[0],
                "rows": rows,
            })
    wb.close()
    return tables


def _extract_docx_table_rows(tbl) -> list[list[str]]:
    rows: list[list[str]] = []
    for row in tbl.rows:
        vals = [" ".join(cell.text.split()) for cell in row.cells]
        if any(vals):
            rows.append(vals)
    return rows


def _collect_docx_tables_recursive(container, label: str, out: list[tuple[str, list[list[str]]]]):
    for tbl in getattr(container, "tables", []) or []:
        rows = _extract_docx_table_rows(tbl)
        if rows:
            out.append((label, rows))
        # Recursively capture nested tables inside cells
        for row in tbl.rows:
            seen_cells = set()
            for cell in row.cells:
                cid = id(cell._tc)
                if cid in seen_cells:
                    continue
                seen_cells.add(cid)
                if cell.tables:
                    _collect_docx_tables_recursive(cell, f"{label} (nested)", out)


def _load_tables_from_docx(docx_path: Path) -> list[dict[str, Any]]:
    import docx

    doc = docx.Document(str(docx_path))
    collected: list[tuple[str, list[list[str]]]] = []
    _collect_docx_tables_recursive(doc, "Body", collected)

    for s_idx, sec in enumerate(doc.sections, start=1):
        for attr in ("header", "footer", "first_page_header", "first_page_footer", "even_page_header", "even_page_footer"):
            part = getattr(sec, attr, None)
            if part is not None and getattr(part, "tables", None):
                _collect_docx_tables_recursive(part, f"Section {s_idx} {attr}", collected)

    tables: list[dict[str, Any]] = []
    for idx, (lbl, rows) in enumerate(collected, start=1):
        tables.append({
            "table_index": idx,
            "page": idx,
            "page_header": lbl,
            "section_context": lbl,
            "row_count": len(rows),
            "col_count": max(len(r) for r in rows),
            "headers": rows[0],
            "rows": rows,
        })
    return tables


# ---------------------------------------------------------------------------
# Column Profiling & SQLite Builder
# ---------------------------------------------------------------------------
def _profile_group_columns(
    records: list[dict],
    cols: list[str],
    meta_keys: list[str],
    grid_ci: list[int],
) -> tuple[list[str], dict[str, Any]]:
    """Build compact human/model-readable column value profiles AND structured JSON profile."""
    lines: list[str] = []
    profile_json: dict[str, Any] = {
        "meta_columns": {},
        "columns": {},
        "wide_grid": None,
        "probe_note": PROBE_NOTE,
    }

    for mk in meta_keys:
        if mk == "page":
            continue
        ctr = Counter(rec["meta"].get(mk, "") for rec in records if rec["meta"].get(mk, ""))
        if 1 <= len(ctr) <= 30:
            profile_json["meta_columns"][f"meta_{mk}"] = dict(ctr.most_common(30))
            items = ", ".join(f"{k!r} ({v})" for k, v in ctr.most_common(20))
            more = f" ... (+{len(ctr) - 20} more)" if len(ctr) > 20 else ""
            lines.append(f"  meta_{mk} [{len(ctr)} distinct]: {items}{more}")

    grid_set = set(grid_ci)
    col_stats = []
    for ci, col in enumerate(cols):
        vals = [rec["vals"][ci] for rec in records if rec["vals"][ci]]
        if not vals:
            continue
        full_ctr = Counter(vals)
        tail_ctr = Counter(_last_token(v) for v in vals)
        col_stats.append((ci, col, vals, full_ctr, tail_ctr))

    grid_stats = [s for s in col_stats if s[0] in grid_set]
    non_grid = [s for s in col_stats if s[0] not in grid_set]

    for ci, col, vals, full_ctr, _ in non_grid:
        if 1 <= len(full_ctr) <= 25:
            profile_json["columns"][col] = dict(full_ctr.most_common(25))
            items = ", ".join(f"{k!r}:{v}" for k, v in full_ctr.most_common(15))
            lines.append(f"  col {col} [{len(full_ctr)} distinct]: {items}")

    if grid_stats:
        grid_names = [s[1] for s in grid_stats]
        combined_full: Counter[str] = Counter()
        combined_tail: Counter[str] = Counter()
        for _, _, vals, _, _ in grid_stats:
            for v in vals:
                combined_full[v] += 1
                combined_tail[_last_token(v)] += 1

        profile_json["wide_grid"] = {
            "grid_columns": grid_names,
            "non_empty_cells": sum(combined_full.values()),
            "distinct_cell_values_total": len(combined_full),
            "distinct_cell_values": dict(combined_full.most_common(40)),
            "distinct_last_tokens_total": len(combined_tail),
            "distinct_last_tokens": dict(combined_tail.most_common(30)),
            "probe_note": PROBE_NOTE,
        }

        lines.append(
            f"  value grid columns {grid_names[0]}..{grid_names[-1]} "
            f"({len(grid_names)} cols, {sum(combined_full.values())} non-empty cells):"
        )
        # Always emit full verbatim distinct_cell_values FIRST!
        if len(combined_full) <= 30:
            f_items = ", ".join(f"{k!r}:{v}" for k, v in combined_full.most_common(30))
            lines.append(f"    distinct_cell_values [{len(combined_full)} ALL verbatim]: {f_items}")
        else:
            f_items = ", ".join(f"{k!r}:{v}" for k, v in combined_full.most_common(25))
            lines.append(f"    distinct_cell_values (top 25 of {len(combined_full)} verbatim): {f_items}")
            short_full = Counter({
                k: v for k, v in combined_full.items()
                if len(k) <= 22 and not re.fullmatch(r"[\d,.\s]+", k)
            })
            if short_full:
                s_items = ", ".join(f"{k!r}:{v}" for k, v in short_full.most_common(25))
                lines.append(f"    distinct non-numeric cell_values (top 25): {s_items}")

        if len(combined_tail) <= 30:
            t_items = ", ".join(f"{k!r}:{v}" for k, v in combined_tail.most_common(25))
            lines.append(f"    last_token summary [{len(combined_tail)} distinct]: {t_items}")
        else:
            t_items = ", ".join(f"{k!r}:{v}" for k, v in combined_tail.most_common(15))
            lines.append(f"    last_token summary (top 15 of {len(combined_tail)}): {t_items}")
        lines.append(f"    probe_note: {PROBE_NOTE}")

        # Universal disjoint-scheme detector (profiles BOTH verbatim cell_values and last_token per category)
        grid_indices = [s[0] for s in grid_stats]
        for ci, col, vals, full_ctr, _ in non_grid:
            if not (2 <= len(full_ctr) <= 6):
                continue
            per_cat: dict[str, Counter[str]] = {}
            per_cat_tail: dict[str, Counter[str]] = {}
            for rec in records:
                cv = rec["vals"][ci]
                if not cv:
                    continue
                ctr = per_cat.setdefault(cv, Counter())
                tctr = per_cat_tail.setdefault(cv, Counter())
                for gci in grid_indices:
                    gv = rec["vals"][gci]
                    if gv:
                        ctr[gv] += 1
                        toks = gv.split()
                        tctr[toks[-1] if toks else gv] += 1
            active_cats = [cv for cv, _ in full_ctr.most_common() if per_cat.get(cv)]
            if len(active_cats) < 2:
                continue
            min_j = 1.0
            for a_i in range(len(active_cats)):
                sa = set(per_cat[active_cats[a_i]].keys())
                for b_i in range(a_i + 1, len(active_cats)):
                    sb = set(per_cat[active_cats[b_i]].keys())
                    if sa and sb:
                        j = len(sa & sb) / len(sa | sb)
                        if j < min_j:
                            min_j = j
            if min_j < 0.5:
                lines.append(
                    f"    MULTIPLE CODING SCHEMES detected by column `{col}` "
                    f"(account for EVERY distinct token across ALL schemes — never silently drop unfamiliar codes):"
                )
                for cv in active_cats:
                    tail_ctr = per_cat_tail[cv]
                    if len(per_cat[cv]) <= 20:
                        tstr = ", ".join(f"{k!r}:{cnt}" for k, cnt in per_cat[cv].most_common(20))
                        lines.append(f"      {col}={cv!r} ({full_ctr[cv]} rows, ALL {len(per_cat[cv])} verbatim): {tstr}")
                    else:
                        tail_str = ", ".join(f"{k!r}:{cnt}" for k, cnt in tail_ctr.most_common(30))
                        samp_str = ", ".join(f"{k!r}:{cnt}" for k, cnt in per_cat[cv].most_common(5))
                        lines.append(
                            f"      {col}={cv!r} ({full_ctr[cv]} rows, {len(per_cat[cv])} raw -> "
                            f"ALL {len(tail_ctr)} last_tokens: {tail_str} | samples: {samp_str})"
                        )

    return lines, profile_json


def _detect_numeric_columns(records: list[dict], headers: list[str]) -> list[int]:
    """Return column indices whose non-empty values are >= 80% parseable as numeric/currency."""
    num_cols: list[int] = []
    for ci in range(len(headers)):
        vals = [rec["vals"][ci] for rec in records if rec["vals"][ci]]
        if len(vals) < 2:
            continue
        ok = sum(1 for v in vals if _parse_numeric_value(v) is not None)
        if (ok / len(vals)) >= 0.80:
            num_cols.append(ci)
    return num_cols


def build_sqlite_and_profile(target_path: Path) -> None:
    ext = target_path.suffix.lower()
    if ext == ".xlsx":
        tables = _load_tables_from_xlsx(target_path)
        out_dir = target_path.parent
    elif ext == ".docx":
        tables = _load_tables_from_docx(target_path)
        out_dir = target_path.parent
    else:
        tables = json.loads(target_path.read_text(encoding="utf-8"))
        out_dir = target_path.parent

    db_path = out_dir / "tables.db"
    if db_path.exists():
        db_path.unlink()

    groups: dict[tuple, dict] = {}
    group_order: list[tuple] = []
    table_idx_to_sig: dict[int, tuple] = {}
    last_sig: tuple | None = None
    last_page: int = -1

    for t in tables:
        raw_rows = t.get("rows") or []
        if not raw_rows:
            continue
        t_index = int(t.get("table_index", 0))
        pno = int(t.get("page", 0))
        cont_parent = t.get("continues_table_index")

        banner_meta, headers, data_rows, has_explicit_header = _detect_banner_and_headers(raw_rows)

        # Multi-page table stitching:
        # 1. Explicit continuation metadata from extract_pdf.py (aligned column X-edges)
        stitched_sig: tuple | None = None
        if cont_parent and int(cont_parent) in table_idx_to_sig:
            cand_sig = table_idx_to_sig[int(cont_parent)]
            parent_g = groups[cand_sig]
            width = max(len(r) for r in raw_rows)
            if width == len(parent_g["headers"]):
                stitched_sig = cand_sig
                # If continuation did NOT repeat the header row, keep all raw_rows as data_rows
                if not has_explicit_header:
                    data_rows = [[(r[c].strip() if c < len(r) else "") for c in range(width)] for r in raw_rows]
                elif headers == parent_g["headers"]:
                    # Repeated identical header was already stripped into data_rows
                    pass
                else:
                    # First row looked label-like but isn't parent's header -> keep all rows
                    data_rows = [[(r[c].strip() if c < len(r) else "") for c in range(width)] for r in raw_rows]
        # 2. Heuristic header-less continuation on same or next page with matching width
        elif (
            not has_explicit_header
            and last_sig is not None
            and pno in (last_page, last_page + 1)
            and len(headers) == len(groups[last_sig]["headers"])
        ):
            stitched_sig = last_sig

        if stitched_sig is not None:
            g = groups[stitched_sig]
            sig = stitched_sig
            meta_keys = g["meta_keys"]
            use_headers = g["headers"]
            # Carry forward last banner metadata if continuation omitted top banner
            last_meta = g["records"][-1]["meta"] if g["records"] else {}
            eff_meta = {k: (banner_meta.get(k) or last_meta.get(k, "")) for k in meta_keys}
        else:
            if not headers or not data_rows:
                continue
            meta_keys = sorted(k for k in banner_meta.keys() if k != "page")
            sig = (tuple(meta_keys), tuple(headers))
            if sig not in groups:
                groups[sig] = {
                    "meta_keys": meta_keys,
                    "headers": headers,
                    "pages": [],
                    "table_count": 0,
                    "records": [],
                }
                group_order.append(sig)
            g = groups[sig]
            use_headers = g["headers"]
            eff_meta = {k: banner_meta.get(k, "") for k in meta_keys}

        table_idx_to_sig[t_index] = sig
        last_sig = sig
        last_page = pno

        t_heading = (t.get("table_heading") or t.get("section_context") or "").strip()[:120]
        g["table_count"] += 1
        if pno not in g["pages"]:
            g["pages"].append(pno)
        for r_idx, r in enumerate(data_rows, start=1):
            padded = [r[i] if i < len(r) else "" for i in range(len(use_headers))]
            if not any(padded):
                continue
            g["records"].append({
                "page": pno,
                "table_index": t_index,
                "table_heading": t_heading,
                "row_in_table": r_idx,
                "meta": eff_meta,
                "vals": padded,
                "is_continuation": 0,
            })

    con = sqlite3.connect(str(db_path))
    con.execute("PRAGMA busy_timeout = 10000;")
    con.execute("PRAGMA journal_mode = WAL;")
    cur = con.cursor()
    cur.execute(
        """
        CREATE TABLE _schema_summary (
            table_name TEXT PRIMARY KEY,
            page_range TEXT,
            source_tables INTEGER,
            row_count INTEGER,
            continuation_rows_filled INTEGER,
            forward_filled_cols TEXT,
            columns_json TEXT
        )
        """
    )

    profile_report: dict[str, Any] = {
        "db_path": str(db_path),
        "source_path": str(target_path),
        "probe_note": PROBE_NOTE,
        "tables": [],
    }

    print(f"UNIVERSAL TABLE PROFILE COMPLETE | db={db_path} | schema_groups={len(group_order)}")
    print("Rule: ALWAYS query exact column names in tables.db (never substring-search across whole rows or names).")

    printed_blocks: list[tuple[int, int, int, str]] = []
    for idx, sig in enumerate(group_order, start=1):
        g = groups[sig]
        tname = f"t{idx}"
        meta_keys = g["meta_keys"]
        headers = g["headers"]
        records = g["records"]
        if not records:
            continue

        non_empty_ci = [ci for ci in range(len(headers)) if any(rec["vals"][ci] for rec in records)]
        if non_empty_ci and len(non_empty_ci) < len(headers):
            headers = [headers[ci] for ci in non_empty_ci]
            for rec in records:
                rec["vals"] = [rec["vals"][ci] for ci in non_empty_ci]

        id_prefix_len = _detect_leading_id_prefix(records, headers)
        ff_count = 0
        ff_cols = headers[:id_prefix_len]
        if id_prefix_len > 0:
            last_id_vals: list[str] | None = None
            last_meta_sig: tuple | None = None
            for rec in records:
                meta_sig = tuple(rec["meta"].get(k, "") for k in meta_keys)
                if meta_sig != last_meta_sig:
                    last_id_vals = None
                    last_meta_sig = meta_sig
                vals = rec["vals"]
                first_ne = next((v for v in vals if v), "")
                if TOTAL_ROW_RE.match(first_ne):
                    continue
                if all(vals[c] for c in range(id_prefix_len)):
                    last_id_vals = vals[:id_prefix_len]
                elif all(not vals[c] for c in range(id_prefix_len)) and any(vals[id_prefix_len:]) and last_id_vals is not None:
                    for c in range(id_prefix_len):
                        vals[c] = last_id_vals[c]
                    rec["is_continuation"] = 1
                    ff_count += 1

        # Detect numeric columns for `<col>__num REAL` shadow columns
        num_col_indices = _detect_numeric_columns(records, headers)
        num_col_set = set(num_col_indices)
        shadow_col_names = [f"{headers[ci]}__num" for ci in num_col_indices]

        meta_col_names = [f"meta_{k}" for k in meta_keys]
        base_cols = ["page", "table_index", "table_heading", "row_in_table", "is_continuation"] + meta_col_names
        data_col_defs: list[str] = []
        all_cols = list(base_cols)
        for ci, h in enumerate(headers):
            all_cols.append(h)
            data_col_defs.append(f'"{h}" TEXT')
            if ci in num_col_set:
                sh = f"{h}__num"
                all_cols.append(sh)
                data_col_defs.append(f'"{sh}" REAL')

        base_defs = [
            f'"{c}" INTEGER' if c in ("page", "table_index", "row_in_table", "is_continuation") else f'"{c}" TEXT'
            for c in base_cols
        ]
        cur.execute(f'CREATE TABLE "{tname}" ({", ".join(base_defs + data_col_defs)})')

        placeholders = ", ".join("?" for _ in all_cols)
        col_list_sql = ", ".join(f'"{c}"' for c in all_cols)
        batch = []
        for rec in records:
            row_vals: list[Any] = [
                rec["page"],
                rec["table_index"],
                rec.get("table_heading", ""),
                rec["row_in_table"],
                rec["is_continuation"],
                *[rec["meta"].get(k, "") for k in meta_keys],
            ]
            for ci in range(len(headers)):
                v = rec["vals"][ci]
                row_vals.append(v)
                if ci in num_col_set:
                    row_vals.append(_parse_numeric_value(v))
            batch.append(tuple(row_vals))
        cur.executemany(f'INSERT INTO "{tname}" ({col_list_sql}) VALUES ({placeholders})', batch)

        # Header-agnostic wide-grid detection & 1NF unpivoted cells table
        grid_ci = _detect_wide_grid_columns(records, headers, id_prefix_len)
        cells_table_name = ""
        cells_row_count = 0
        cell_cols: list[str] = []
        if grid_ci:
            cells_table_name = f"{tname}_cells"
            grid_set = set(grid_ci)
            non_grid_ci = [ci for ci in range(len(headers)) if ci not in grid_set]
            non_grid_headers = [headers[ci] for ci in non_grid_ci]
            cell_cols = (
                ["page", "table_index", "table_heading", "row_in_table", "is_continuation"]
                + meta_col_names
                + non_grid_headers
                + ["grid_col", "cell_value", "cell_value__num", "last_token"]
            )
            cell_defs = ", ".join(
                f'"{c}" INTEGER'
                if c in ("page", "table_index", "row_in_table", "is_continuation")
                else (f'"{c}" REAL' if c == "cell_value__num" else f'"{c}" TEXT')
                for c in cell_cols
            )
            cur.execute(f'CREATE TABLE "{cells_table_name}" ({cell_defs})')
            c_ph = ", ".join("?" for _ in cell_cols)
            c_sql = ", ".join(f'"{c}"' for c in cell_cols)
            cell_batch = []
            for rec in records:
                base_prefix = (
                    rec["page"],
                    rec["table_index"],
                    rec.get("table_heading", ""),
                    rec["row_in_table"],
                    rec["is_continuation"],
                    *[rec["meta"].get(k, "") for k in meta_keys],
                    *[rec["vals"][ci] for ci in non_grid_ci],
                )
                for gci in grid_ci:
                    val = rec["vals"][gci]
                    if not val:
                        continue
                    cell_batch.append((*base_prefix, headers[gci], val, _parse_numeric_value(val), _last_token(val)))
            cur.executemany(f'INSERT INTO "{cells_table_name}" ({c_sql}) VALUES ({c_ph})', cell_batch)
            cur.execute(f'CREATE INDEX "idx_{cells_table_name}_val" ON "{cells_table_name}" ("cell_value")')
            cur.execute(f'CREATE INDEX "idx_{cells_table_name}_tok" ON "{cells_table_name}" ("last_token")')
            cells_row_count = len(cell_batch)

        pages = sorted(g["pages"])
        p_rng = f"{pages[0]}" if len(pages) == 1 else f"{pages[0]}-{pages[-1]}"
        cur.execute(
            "INSERT INTO _schema_summary VALUES (?, ?, ?, ?, ?, ?, ?)",
            (tname, p_rng, g["table_count"], len(records), ff_count, ", ".join(ff_cols), json.dumps(all_cols)),
        )

        plines, prof_obj = _profile_group_columns(records, headers, meta_keys, grid_ci)
        profile_report["tables"].append({
            "table_name": tname,
            "page_range": p_rng,
            "source_tables": g["table_count"],
            "row_count": len(records),
            "columns": all_cols,
            "numeric_shadow_columns": shadow_col_names,
            "cells_table": cells_table_name or None,
            "cells_row_count": cells_row_count,
            "forward_filled_cols": ff_cols,
            "continuation_rows_filled": ff_count,
            **prof_obj,
        })

        t_stdout: list[str] = [
            f"\n--- Table {tname} (pages {p_rng}, {g['table_count']} source tables, {len(records)} rows) ---",
            f"  Columns ({len(all_cols)}): {', '.join(all_cols)}",
        ]
        if shadow_col_names:
            t_stdout.append(f"  Numeric shadow REAL columns (use for SUM/AVG/ORDER BY): {', '.join(shadow_col_names)}")
        if cells_table_name:
            t_stdout.append(
                f"  NORMALIZED CELL TABLE (SELF-CONTAINED): `{cells_table_name}` ({cells_row_count} rows) — Columns: {', '.join(cell_cols)}"
            )
            t_stdout.append(
                f"  CELL-COUNTING RULE: Query `{cells_table_name}` DIRECTLY by itself (NEVER JOIN `{tname}` with `{cells_table_name}` — `{cells_table_name}` already contains ALL metadata & ID columns). {PROBE_NOTE}"
            )
        if id_prefix_len > 0 and ff_count > 0:
            def _id_score(ci: int) -> tuple[int, int]:
                vals = {rec["vals"][ci] for rec in records if rec["vals"][ci]}
                is_serial = bool(vals) and all(v.isdigit() and int(v) <= len(records) for v in vals)
                return (0 if is_serial else 1, len(vals))

            best_id_ci = max(range(id_prefix_len), key=_id_score)
            best_id_col = headers[best_id_ci]
            distinct_entities = len({rec["vals"][best_id_ci] for rec in records if rec["vals"][best_id_ci]})
            avg_rows = len(records) / max(1, distinct_entities)
            t_stdout.append(
                f"  MULTI-ROW ENTITIES: {len(records)} rows belong to {distinct_entities} distinct `{best_id_col}` entities "
                f"(avg {avg_rows:.2f} rows/entity; {ff_count} continuation rows forward-filled across [{', '.join(ff_cols)}], 0 'Unknown' IDs)."
            )
            t_stdout.append(
                f"  AGGREGATION RULE: ALWAYS use GROUP BY {best_id_col} / COUNT(DISTINCT {best_id_col}) for per-entity counts & totals; NEVER treat 1 row = 1 entity!"
            )
        t_stdout.extend(plines)
        sample_p = records[0]
        p_preview = {headers[i]: sample_p["vals"][i] for i in range(len(headers)) if sample_p["vals"][i]}
        t_stdout.append(f"  Sample primary row (p{sample_p['page']}): {json.dumps(p_preview, ensure_ascii=False)[:180]}")
        cont_sample = next((r for r in records if r["is_continuation"] == 1), None)
        if cont_sample:
            c_preview = {headers[i]: cont_sample["vals"][i] for i in range(len(headers)) if cont_sample["vals"][i]}
            t_stdout.append(f"  Sample continuation row (p{cont_sample['page']}): {json.dumps(c_preview, ensure_ascii=False)[:180]}")

        printed_blocks.append((len(records), g["table_count"], idx, "\n".join(t_stdout)))

    con.commit()
    con.close()

    # Keep stdout compact & high-signal (never flood context with 50KB of tiny schema noise)
    MAX_PRINT_GROUPS = 10
    MAX_STDOUT_CHARS = 9000
    if len(printed_blocks) <= MAX_PRINT_GROUPS:
        selected = printed_blocks
    else:
        # Pick top schema groups by row_count (tie-break by original order), then display in table order
        top_blocks = sorted(printed_blocks, key=lambda x: (-x[0], -x[1], x[2]))[:MAX_PRINT_GROUPS]
        selected = sorted(top_blocks, key=lambda x: x[2])

    emitted_chars = 0
    shown = 0
    for _, _, _, blk in selected:
        if emitted_chars + len(blk) > MAX_STDOUT_CHARS and shown >= 3:
            break
        print(blk)
        emitted_chars += len(blk)
        shown += 1

    omitted = len(printed_blocks) - shown
    if omitted > 0:
        print(
            f"\n... ({omitted} additional schema groups omitted from stdout to keep context clean; "
            f"ALL {len(printed_blocks)} tables are stored in {db_path} — query `_schema_summary` or use search_pdf.py lookup)"
        )

    prof_path = out_dir / "tables_profile.json"
    prof_path.write_text(json.dumps(profile_report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f'\nProfile JSON: {prof_path}')
    print(f'SQLite usage: python3 -c "import sqlite3; con=sqlite3.connect(\'{db_path}\'); print(con.execute(\'SELECT * FROM _schema_summary\').fetchall())"')


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 inspect_tables.py <tables.json|extracted_dir|file.xlsx|file.docx>", file=sys.stderr)
        sys.exit(2)
    target = Path(sys.argv[1]).resolve()
    tables_path = (target / "tables.json") if target.is_dir() else target
    if not tables_path.exists():
        print(f"Error: input file not found: {tables_path}", file=sys.stderr)
        sys.exit(1)
    build_sqlite_and_profile(tables_path)


if __name__ == "__main__":
    main()
