---
name: pdf
description: Use this skill whenever the user wants to do anything with PDF files. This includes reading or extracting text/tables from PDFs, combining or merging multiple PDFs into one, splitting PDFs apart, rotating pages, adding watermarks, creating new PDFs, filling PDF forms, encrypting/decrypting PDFs, extracting images, and OCR on scanned PDFs to make them searchable. If the user mentions a .pdf file or asks to produce one, use this skill.
license: Complete terms in LICENSE.txt
---

# PDF Processing Guide

## Overview

This guide covers essential PDF processing operations using bundled deterministic scripts, Python libraries, and command-line tools. All Python and system dependencies are pre-installed offline — never run `pip install`. For advanced features, JavaScript libraries, and detailed examples, see REFERENCE.md. If you need to fill out a PDF form, read FORMS.md and follow its instructions.

## Universal Extraction & Verification Pipeline (Start Here)

For ANY PDF (digital, scanned, multi-column, Tamil/Unicode, encrypted, or standalone image `.png`/`.jpg`/`.tiff`) or tabular PDF analysis, ALWAYS start with the bundled deterministic pipeline from `<skill_base_dir>/scripts/` before falling back to ad-hoc `pypdf`/`pdfplumber` snippets:

### 1. Extract Text, Tables, Multi-Column Layouts, and OCR (`extract_pdf.py`)
```bash
# Digital or scanned PDF (auto-detects digital vs scanned, handles multi-column & multi-page tables)
python3 <skill_base_dir>/scripts/extract_pdf.py input.pdf ./extracted

# Password-protected PDF
python3 <skill_base_dir>/scripts/extract_pdf.py encrypted.pdf ./extracted --password "secret"

# Tamil or mixed Tamil/English scanned PDF or standalone image (.png, .jpg, .jpeg, .tiff)
python3 <skill_base_dir>/scripts/extract_pdf.py tamil_scan.pdf ./extracted --lang auto
python3 <skill_base_dir>/scripts/extract_pdf.py tamil_page.png ./extracted --lang ta
```
- Outputs clean Markdown (`./extracted/document.md`), structured tables with per-table headings (`./extracted/tables.json`), document metadata & bookmarks (`./extracted/metadata.json`), an automatic SQLite FTS5 full-document exact-word search index (`./extracted/pages.db`), and a compact section & table index.
- Uses offline PyMuPDF (`import pymupdf`, never legacy `import fitz`), pdfplumber per-table bounding-box heading extraction, RapidDoc ONNX layout/table OCR, and Tesseract (`--lang ta` / `--lang auto`) for Tamil Unicode OCR.
- **Cross-Document & Multi-PDF Verification (`search_pdf.py` & `reconcile_docs.py`):**
```bash
# Deterministic multi-PDF code/ID & label reconciliation (asserts mutually exclusive buckets sum to 100%)
python3 <skill_base_dir>/scripts/reconcile_docs.py --ref ./extracted_ref --targets ./extracted_t1 ./extracted_t2 --out reconciliation.json

# Exact full-document token lookup + near-match discovery (SQLite FTS5 + tables.json + difflib)
python3 <skill_base_dir>/scripts/search_pdf.py lookup ./extracted TOKEN1 TOKEN2 ...

# List tables by heading regex or page range (exact per-table bbox headings)
python3 <skill_base_dir>/scripts/search_pdf.py sections ./extracted --page-range 1-10
```
  When verifying multiple PDFs against a reference PDF: first verify that every named reference/truth file is actually attached (explicitly flag any missing requested file and never silently substitute an unrelated section/department as truth), extract and check **every** target PDF (never skip files by filename prefix), filter headings/Roman numerals with exact boundaries (`\b...\b`, never raw substring `'V' in hdr`), run `reconcile_docs.py` so exact mutually exclusive per-file and grand-total buckets (`sum == total`) and reference section provenance are printed deterministically without mental counting, and run `search_pdf.py lookup` on any remaining unmatched token before reporting a mismatch, single-character discrepancy, alternate section/level hit, or internal contradiction. Always verify whether a near-match flagged with `SCOPE-DIFF` comes from a different level/semester/section before calling it a mismatch.

### 1b. Selective Page Image Rendering & Zoom Crop (`render_pages.py`)
For visual cross-checking (scanned headers, OCR typos, stamps, signatures, logos, or ambiguous rows), pair **Image + Extracted Text** (always read the **page image FIRST**, then cross-check exact codes/amounts against `document.md` / `tables.json`):
- For scanned PDFs up to 20 pages, `extract_pdf.py` automatically saves upright crisp page images in `./extracted/pages/page_01.jpg ...` (open ONLY the specific pages you need — never dump all pages at once).
- Whenever OCR output has a missing/blank date (`n/a`), garbled party/entity spelling, or an `UNRESOLVED` / mismatched row in any scanned PDF, open that exact page image (and `--crop` dense regions if needed) BEFORE stating dates, names, or mismatch causes — never guess an approximate date when the page image is available.
- Keep chat context lean: never open an entire large `document.md` or `tables.json` with the file reader when `search_pdf.py`, `tables.db`, or `ledger_verified.json` already exists — query specific rows/pages via Python so follow-ups stay fast.
- For large PDFs (20+ pages), search text/tables first, then render ONLY the 1–5 relevant/noisy/mismatched pages on demand:
```bash
# Render specific pages (crisp upright 1568px max-edge JPEG)
python3 <skill_base_dir>/scripts/render_pages.py input.pdf ./extracted/pages --pages 1,12-13

# Zoom-crop a dense header or table region (normalized x0,y0,x1,y1 from 0.0 to 1.0)
python3 <skill_base_dir>/scripts/render_pages.py input.pdf ./extracted/pages --pages 1 --crop 0,0,1,0.35
```

### 2. Profile & Normalize ANY Extracted PDF Table (`inspect_tables.py`)
For ANY tabular PDF (exam results, invoices, registers, telecom tables, multi-page reports), run `inspect_tables.py` FIRST:
```bash
python3 <skill_base_dir>/scripts/inspect_tables.py ./extracted/tables.json
```
- Automatically separates repeating metadata banners into `meta_*` columns, flattens grouped headers, forward-fills blank leading identifier cells on multi-row continuation records (eliminating `"Unknown"` IDs), builds `./extracted/tables.db` (SQLite), and prints ALL distinct column values, multi-row entity cardinality, and any disjoint coding schemes across columns.
- Before querying `./extracted/tables.db`:
  - Always follow **Probe -> Query -> Verify**: run `SELECT DISTINCT <col>, COUNT(*) FROM <table> GROUP BY <col>` on target columns first.
  - When a normalized `*_cells` table is created for a multi-column value grid, **ALWAYS** query `*_cells` using `trailing_token` (and full `cell_value` to preserve prefixes/qualifiers) rather than wide `c_1..c_n` OR-chains — that way `COUNT(*)` counts exact grid cells/entries (not rows).
  - When `MULTI-ROW ENTITIES` is reported, **ALWAYS** aggregate per-entity totals with `GROUP BY <id_col>` / `COUNT(DISTINCT <id_col>)` — **NEVER** treat 1 table row as 1 entity.
  - When `MULTIPLE CODING SCHEMES` or multiple distinct status tokens appear (e.g., old vs new formats/regulations), explicitly check and include **ALL** matching tokens across every scheme (and show the breakdown by scheme when helpful).
  - Always query **exact column names** (`meta_*` and data columns) — **NEVER** run substring searches (`"X" in row`) across whole rows or name columns.

### 3. Reconcile Bank & Account Statements (`verify_ledger.py`)
For bank / account statements with running balances, run `verify_ledger.py` on `./extracted/tables.json`:
```bash
python3 <skill_base_dir>/scripts/verify_ledger.py ./extracted/tables.json
```
- Produces `ledger_verified.json` with verified debit/credit counts, sums, and running-balance math.
- If ANY section reports `Status: NEEDS_REVIEW` (`unresolved > 0` or `endpoint_diff != 0`), NEVER present its counts as final. Always disclose the unresolved row count, page/row details, and any Printed Summary mismatch upfront in your very first reply.

### 4. Generate Tamil & Unicode PDFs (`render_tamil_pdf.py`)
**CRITICAL:** Never use ReportLab or Matplotlib to render Tamil text into PDFs (complex Unicode shaping breaks and renders corrupted glyphs). Always use `render_tamil_pdf.py` (powered by WeasyPrint/Pango + Noto Sans Tamil) or LibreOffice with an isolated `-env:UserInstallation=file:///tmp/lo_profile_$$` profile:
```bash
python3 <skill_base_dir>/scripts/render_tamil_pdf.py input_report.md output_report.pdf
```

## Quick Start (Basic Low-Level Operations)

```python
from pypdf import PdfReader, PdfWriter

# Read a PDF
reader = PdfReader("document.pdf")
print(f"Pages: {len(reader.pages)}")

# Extract text
text = ""
for page in reader.pages:
    text += page.extract_text()
```

## Python Libraries

### pypdf - Basic Operations

#### Merge PDFs
```python
from pypdf import PdfWriter, PdfReader

writer = PdfWriter()
for pdf_file in ["doc1.pdf", "doc2.pdf", "doc3.pdf"]:
    reader = PdfReader(pdf_file)
    for page in reader.pages:
        writer.add_page(page)

with open("merged.pdf", "wb") as output:
    writer.write(output)
```

#### Split PDF
```python
reader = PdfReader("input.pdf")
for i, page in enumerate(reader.pages):
    writer = PdfWriter()
    writer.add_page(page)
    with open(f"page_{i+1}.pdf", "wb") as output:
        writer.write(output)
```

#### Extract Metadata
```python
reader = PdfReader("document.pdf")
meta = reader.metadata
print(f"Title: {meta.title}")
print(f"Author: {meta.author}")
print(f"Subject: {meta.subject}")
print(f"Creator: {meta.creator}")
```

#### Rotate Pages
```python
reader = PdfReader("input.pdf")
writer = PdfWriter()

page = reader.pages[0]
page.rotate(90)  # Rotate 90 degrees clockwise
writer.add_page(page)

with open("rotated.pdf", "wb") as output:
    writer.write(output)
```

### pdfplumber - Text and Table Extraction

#### Extract Text with Layout
```python
import pdfplumber

with pdfplumber.open("document.pdf") as pdf:
    for page in pdf.pages:
        text = page.extract_text()
        print(text)
```

#### Extract Tables
```python
with pdfplumber.open("document.pdf") as pdf:
    for i, page in enumerate(pdf.pages):
        tables = page.extract_tables()
        for j, table in enumerate(tables):
            print(f"Table {j+1} on page {i+1}:")
            for row in table:
                print(row)
```

#### Advanced Table Extraction
```python
import pandas as pd

with pdfplumber.open("document.pdf") as pdf:
    all_tables = []
    for page in pdf.pages:
        tables = page.extract_tables()
        for table in tables:
            if table:  # Check if table is not empty
                df = pd.DataFrame(table[1:], columns=table[0])
                all_tables.append(df)

# Combine all tables
if all_tables:
    combined_df = pd.concat(all_tables, ignore_index=True)
    combined_df.to_excel("extracted_tables.xlsx", index=False)
```

### reportlab - Create PDFs

#### Basic PDF Creation
```python
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

c = canvas.Canvas("hello.pdf", pagesize=letter)
width, height = letter

# Add text
c.drawString(100, height - 100, "Hello World!")
c.drawString(100, height - 120, "This is a PDF created with reportlab")

# Add a line
c.line(100, height - 140, 400, height - 140)

# Save
c.save()
```

#### Create PDF with Multiple Pages
```python
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet

doc = SimpleDocTemplate("report.pdf", pagesize=letter)
styles = getSampleStyleSheet()
story = []

# Add content
title = Paragraph("Report Title", styles['Title'])
story.append(title)
story.append(Spacer(1, 12))

body = Paragraph("This is the body of the report. " * 20, styles['Normal'])
story.append(body)
story.append(PageBreak())

# Page 2
story.append(Paragraph("Page 2", styles['Heading1']))
story.append(Paragraph("Content for page 2", styles['Normal']))

# Build PDF
doc.build(story)
```

#### Subscripts and Superscripts

**IMPORTANT**: Never use Unicode subscript/superscript characters (₀₁₂₃₄₅₆₇₈₉, ⁰¹²³⁴⁵⁶⁷⁸⁹) in ReportLab PDFs. The built-in fonts do not include these glyphs, causing them to render as solid black boxes.

Instead, use ReportLab's XML markup tags in Paragraph objects:
```python
from reportlab.platypus import Paragraph
from reportlab.lib.styles import getSampleStyleSheet

styles = getSampleStyleSheet()

# Subscripts: use <sub> tag
chemical = Paragraph("H<sub>2</sub>O", styles['Normal'])

# Superscripts: use <super> tag
squared = Paragraph("x<super>2</super> + y<super>2</super>", styles['Normal'])
```

For canvas-drawn text (not Paragraph objects), manually adjust font the size and position rather than using Unicode subscripts/superscripts.

**Wrapping Long Unbroken Strings in ReportLab Tables (SHA-256 Hashes, URLs, Reference IDs):**
Per ReportLab's Platypus documentation, plain strings inside `Table` cells do not wrap. Always pass explicit `colWidths` (at least `270pt` for a 64-char SHA-256 hash at `Courier 6.5pt` so it fits cleanly on one line without orphan characters) and wrap long unbroken tokens in a `Paragraph` with `wordWrap="CJK"` and `splitLongWords=1`:
```python
from reportlab.lib.styles import ParagraphStyle
hash_style = ParagraphStyle("HashCell", fontName="Courier", fontSize=6.5, leading=8.5, wordWrap="CJK", splitLongWords=1)
cell = Paragraph(sha256_hex, hash_style)
```

**Preventing Orphaned Headings in ReportLab Platypus:**
Per ReportLab's Platypus documentation, set `keepWithNext=True` on all heading `ParagraphStyle` definitions (`Heading1`/`Heading2`/`Heading3`) so headings never appear orphaned alone at the bottom of a page, and wrap short heading + intro/table groups in `KeepTogether([...])` when they must stay on the same page.

## Command-Line Tools

### pdftotext (poppler-utils)
```bash
# Extract text
pdftotext input.pdf output.txt

# Extract text preserving layout
pdftotext -layout input.pdf output.txt

# Extract specific pages
pdftotext -f 1 -l 5 input.pdf output.txt  # Pages 1-5
```

### qpdf
```bash
# Merge PDFs
qpdf --empty --pages file1.pdf file2.pdf -- merged.pdf

# Split pages
qpdf input.pdf --pages . 1-5 -- pages1-5.pdf
qpdf input.pdf --pages . 6-10 -- pages6-10.pdf

# Rotate pages
qpdf input.pdf output.pdf --rotate=+90:1  # Rotate page 1 by 90 degrees

# Remove password
qpdf --password=mypassword --decrypt encrypted.pdf decrypted.pdf
```

### pdftk (if available)
```bash
# Merge
pdftk file1.pdf file2.pdf cat output merged.pdf

# Split
pdftk input.pdf burst

# Rotate
pdftk input.pdf rotate 1east output rotated.pdf
```

## Common Tasks

### Direct Python Usage with RapidDoc (Offline ONNX)
`rapid-doc-rust` is preinstalled offline (never run `pip install`):
```python
from rapid_doc_rust import RapidDoc

engine = RapidDoc(formula_enable=False)
outputs = engine("scanned.pdf", output_dir="./extracted")
md = outputs[0].markdown if isinstance(outputs, list) else outputs.markdown
```

### Add Watermark
```python
from pypdf import PdfReader, PdfWriter

# Create watermark (or load existing)
watermark = PdfReader("watermark.pdf").pages[0]

# Apply to all pages
reader = PdfReader("document.pdf")
writer = PdfWriter()

for page in reader.pages:
    page.merge_page(watermark)
    writer.add_page(page)

with open("watermarked.pdf", "wb") as output:
    writer.write(output)
```

### Extract Images
```bash
# Using pdfimages (poppler-utils)
pdfimages -j input.pdf output_prefix

# This extracts all images as output_prefix-000.jpg, output_prefix-001.jpg, etc.
```

### Password Protection
```python
from pypdf import PdfReader, PdfWriter

reader = PdfReader("input.pdf")
writer = PdfWriter()

for page in reader.pages:
    writer.add_page(page)

# Add password
writer.encrypt("userpassword", "ownerpassword")

with open("encrypted.pdf", "wb") as output:
    writer.write(output)
```

## Quick Reference

| Task | Best Tool | Command/Code |
|------|-----------|--------------|
| Merge PDFs | pypdf | `writer.add_page(page)` |
| Split PDFs | pypdf | One page per file |
| Extract text | pdfplumber | `page.extract_text()` |
| Extract tables | pdfplumber | `page.extract_tables()` |
| Create PDFs | reportlab | Canvas or Platypus |
| Command line merge | qpdf | `qpdf --empty --pages ...` |
| OCR scanned PDFs, Tamil, & images | RapidDoc + Tesseract (`scripts/extract_pdf.py`) | Auto-detects digital/scanned PDFs, supports `--password`, `--lang ta`/`auto`, multi-column & standalone image OCR |
| Full-document exact & near-match PDF search | `scripts/search_pdf.py` | Exact SQLite FTS5 + table cell lookup, section/heading index, and `difflib` near-match discrepancy detection |
| Cross-document PDF code/label reconciliation | `scripts/reconcile_docs.py` | Deterministic multi-PDF reconciliation into mutually exclusive buckets (`sum == total`), per-file counts, ref section provenance, and scope-diff near-match review |
| Profile & normalize ANY PDF tables | `scripts/inspect_tables.py` | Auto-splits banners/headers, forward-fills continuation IDs, profiles column tokens, exports SQLite `tables.db` |
| Verify bank/ledger statements | `scripts/verify_ledger.py` | Auto-splits multi-bank PDFs; verifies debit/credit counts & sums via running-balance math |
| Generate Tamil & Unicode PDFs | `scripts/render_tamil_pdf.py` | Renders Markdown/HTML with proper Tamil Unicode shaping via WeasyPrint/Pango + Noto Sans Tamil |
| Fill PDF forms | pdf-lib or pypdf (see FORMS.md) | See FORMS.md |

## Next Steps

- For advanced pypdfium2 usage, see REFERENCE.md
- For JavaScript libraries (pdf-lib), see REFERENCE.md
- If you need to fill out a PDF form, follow the instructions in FORMS.md
- For troubleshooting guides, see REFERENCE.md
