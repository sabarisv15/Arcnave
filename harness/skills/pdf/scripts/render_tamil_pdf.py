#!/usr/bin/env python3
"""
Universal offline bilingual Tamil + English PDF renderer.
- Converts UTF-8 Markdown (.md) or HTML (.html/.htm) into a properly shaped PDF
  preserving Tamil Unicode ligatures/vowels (never uses ReportLab).
- Uses WeasyPrint when installed, otherwise falls back to isolated headless
  LibreOffice (`soffice -env:UserInstallation=... --headless --convert-to pdf`)
  with a strict timeout and output verification.
"""

from __future__ import annotations

import argparse
import html as html_lib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


DEFAULT_CSS = """
@page {
  size: A4;
  margin: 18mm 16mm 18mm 16mm;
}
html, body {
  font-family: "Noto Sans Tamil", "Lohit Tamil", "Noto Sans", "FreeSans", sans-serif;
  font-size: 10.5pt;
  line-height: 1.55;
  color: #1a1a1a;
  margin: 0;
  padding: 0;
}
h1, h2, h3, h4 {
  color: #0f2942;
  margin-top: 1.1em;
  margin-bottom: 0.45em;
  line-height: 1.3;
  page-break-after: avoid;
}
h1 { font-size: 16pt; border-bottom: 1.5pt solid #0f2942; padding-bottom: 4pt; }
h2 { font-size: 13pt; border-bottom: 0.6pt solid #cbd5e1; padding-bottom: 2pt; }
h3 { font-size: 11.5pt; }
p { margin: 0 0 0.65em 0; }
ul, ol { margin: 0.3em 0 0.7em 1.4em; padding: 0; }
li { margin-bottom: 0.25em; }
blockquote {
  border-left: 3pt solid #94a3b8;
  margin: 0.6em 0;
  padding: 0.2em 0.8em;
  color: #334155;
  background: #f8fafc;
}
code {
  font-family: "DejaVu Sans Mono", "FreeMono", monospace;
  font-size: 9.5pt;
  background: #f1f5f9;
  padding: 1pt 3pt;
  border-radius: 2pt;
}
pre {
  background: #f1f5f9;
  padding: 8pt;
  border-radius: 3pt;
  overflow-x: auto;
  white-space: pre-wrap;
  word-break: break-word;
}
table {
  width: 100%;
  border-collapse: collapse;
  margin: 0.75em 0;
  font-size: 9.5pt;
}
th, td {
  border: 0.6pt solid #94a3b8;
  padding: 5pt 6pt;
  text-align: left;
  vertical-align: top;
  word-wrap: break-word;
}
th {
  background: #e2e8f0;
  font-weight: bold;
}
hr {
  border: none;
  border-top: 0.8pt solid #cbd5e1;
  margin: 1em 0;
}
"""


def _inline_md(text: str) -> str:
    esc = html_lib.escape(text, quote=False)
    # Inline code
    esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
    # Links [label](url)
    esc = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
        r'<a href="\2">\1</a>',
        esc,
    )
    # Bold **text**
    esc = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", esc)
    return esc


def _markdown_to_html_body(md_text: str) -> str:
    try:
        import markdown  # type: ignore

        return markdown.markdown(
            md_text,
            extensions=["tables", "fenced_code", "nl2br"],
        )
    except Exception:
        pass

    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)

    def _split_pipe_row(line: str) -> list[str]:
        s = line.strip()
        if s.startswith("|"):
            s = s[1:]
        if s.endswith("|"):
            s = s[:-1]
        return [c.strip() for c in s.split("|")]

    while i < n:
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue

        # Fenced code block
        if s.startswith("```"):
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            out.append("<pre><code>" + html_lib.escape("\n".join(code_lines)) + "</code></pre>")
            continue

        # Horizontal rule
        if re.fullmatch(r"[-*_]{3,}", s):
            out.append("<hr/>")
            i += 1
            continue

        # Heading
        m_h = re.match(r"^(#{1,4})\s+(.+)$", s)
        if m_h:
            lvl = len(m_h.group(1))
            out.append(f"<h{lvl}>{_inline_md(m_h.group(2).strip())}</h{lvl}>")
            i += 1
            continue

        # GFM Table
        if "|" in s and i + 1 < n and re.fullmatch(r"[\s|:-]+", lines[i + 1].strip()) and "-" in lines[i + 1]:
            hdr_cells = _split_pipe_row(s)
            i += 2
            body_rows: list[list[str]] = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                body_rows.append(_split_pipe_row(lines[i]))
                i += 1
            tbl = ["<table><thead><tr>"]
            tbl.extend(f"<th>{_inline_md(c)}</th>" for c in hdr_cells)
            tbl.append("</tr></thead><tbody>")
            for r in body_rows:
                tbl.append("<tr>")
                for ci in range(max(len(hdr_cells), len(r))):
                    val = r[ci] if ci < len(r) else ""
                    tbl.append(f"<td>{_inline_md(val)}</td>")
                tbl.append("</tr>")
            tbl.append("</tbody></table>")
            out.append("".join(tbl))
            continue

        # Blockquote
        if s.startswith(">"):
            q_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote><p>" + "<br/>".join(_inline_md(q) for q in q_lines) + "</p></blockquote>")
            continue

        # Unordered list
        if re.match(r"^[-*+]\s+", s):
            items: list[str] = []
            while i < n and re.match(r"^\s*[-*+]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*+]\s+", "", lines[i]).strip())
                i += 1
            out.append("<ul>" + "".join(f"<li>{_inline_md(it)}</li>" for it in items) + "</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+[.)]\s+", s):
            items = []
            while i < n and re.match(r"^\s*\d+[.)]\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+[.)]\s+", "", lines[i]).strip())
                i += 1
            out.append("<ol>" + "".join(f"<li>{_inline_md(it)}</li>" for it in items) + "</ol>")
            continue

        # Paragraph
        p_lines: list[str] = [s]
        i += 1
        while (
            i < n
            and lines[i].strip()
            and not re.match(r"^(#{1,4}\s+|[-*+]\s+|\d+[.)]\s+|```|>|[-*_]{3,}$)", lines[i].strip())
        ):
            p_lines.append(lines[i].strip())
            i += 1
        out.append("<p>" + "<br/>".join(_inline_md(p) for p in p_lines) + "</p>")

    return "\n".join(out)


def _wrap_html(body_or_doc: str, is_full_html: bool, title: str) -> str:
    if is_full_html:
        doc = body_or_doc
        if "charset" not in doc.lower():
            doc = re.sub(
                r"(<head\b[^>]*>)",
                r'\1<meta charset="utf-8">',
                doc,
                count=1,
                flags=re.I,
            )
        if "noto sans tamil" not in doc.lower():
            style_tag = f"<style>{DEFAULT_CSS}</style>"
            if "</head>" in doc.lower():
                doc = re.sub(r"</head>", style_tag + "</head>", doc, count=1, flags=re.I)
            else:
                doc = style_tag + doc
        return doc

    safe_title = html_lib.escape(title or "Document")
    return (
        "<!DOCTYPE html>\n"
        '<html lang="ta">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        f"  <title>{safe_title}</title>\n"
        f"  <style>{DEFAULT_CSS}</style>\n"
        "</head>\n"
        "<body>\n"
        f"{body_or_doc}\n"
        "</body>\n"
        "</html>\n"
    )


def _render_with_weasyprint(html_str: str, base_url: str, out_pdf: Path) -> bool:
    try:
        from weasyprint import HTML  # type: ignore

        HTML(string=html_str, base_url=base_url).write_pdf(str(out_pdf))
        return out_pdf.exists() and out_pdf.stat().st_size > 100
    except Exception:
        return False


def _render_with_soffice(html_str: str, out_pdf: Path, timeout: int) -> None:
    soffice_bin = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice_bin:
        raise RuntimeError("Neither weasyprint nor LibreOffice (soffice) is installed.")

    # Reuse docx skill's sandbox-safe run_soffice helper when available
    run_soffice_fn = None
    docx_office = Path(__file__).resolve().parents[2] / "docx" / "scripts" / "office"
    if (docx_office / "soffice.py").exists():
        try:
            sys.path.insert(0, str(docx_office.parent))
            from office.soffice import run_soffice as run_soffice_fn  # type: ignore
        except Exception:
            run_soffice_fn = None

    with tempfile.TemporaryDirectory(prefix="tamil_pdf_") as tmp_dir:
        tmp = Path(tmp_dir)
        in_html = tmp / "document.html"
        in_html.write_text(html_str, encoding="utf-8")
        out_dir = tmp / "out"
        out_dir.mkdir()
        profile_dir = tmp / f"lo_profile_{os.getpid()}"
        profile_dir.mkdir()

        args = [
            f"-env:UserInstallation={profile_dir.as_uri()}",
            "--headless",
            "--norestore",
            "--convert-to",
            "pdf",
            "--outdir",
            str(out_dir),
            str(in_html),
        ]

        if run_soffice_fn is not None:
            proc = run_soffice_fn(args, capture_output=True, text=True, timeout=timeout)
        else:
            env = os.environ.copy()
            env["SAL_USE_VCLPLUGIN"] = "svp"
            proc = subprocess.run(
                [soffice_bin] + args,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
            )

        generated = out_dir / "document.pdf"
        if not generated.exists():
            pdfs = list(out_dir.glob("*.pdf"))
            generated = pdfs[0] if pdfs else generated
        if not generated.exists() or generated.stat().st_size < 100:
            raise RuntimeError(
                f"LibreOffice PDF conversion failed (rc={proc.returncode}): "
                f"{(proc.stderr or proc.stdout or '').strip()[:400]}"
            )

        out_pdf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(generated, out_pdf)


def _verify_pdf(pdf_path: Path) -> tuple[int, int]:
    if not pdf_path.exists():
        raise RuntimeError(f"Output PDF not created: {pdf_path}")
    size = pdf_path.stat().st_size
    if size < 100:
        raise RuntimeError(f"Output PDF is unexpectedly small ({size} bytes): {pdf_path}")
    with pdf_path.open("rb") as f:
        magic = f.read(5)
    if magic != b"%PDF-":
        raise RuntimeError(f"Output file does not have a valid %PDF- header: {pdf_path}")
    pages = 0
    try:
        import pymupdf

        with pymupdf.open(str(pdf_path)) as doc:
            pages = len(doc)
    except Exception:
        pass
    return size, pages


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Universal offline bilingual Tamil + English Markdown/HTML to PDF renderer."
    )
    parser.add_argument("pos_input", nargs="?", help="Input .md or .html file")
    parser.add_argument("pos_output", nargs="?", help="Output .pdf file")
    parser.add_argument("-i", "--input", dest="opt_input", help="Input .md or .html file")
    parser.add_argument("-o", "--output", dest="opt_output", help="Output .pdf file")
    parser.add_argument("--title", default="", help="Optional HTML document title")
    parser.add_argument("--timeout", type=int, default=120, help="Subprocess timeout in seconds (default: 120)")
    args = parser.parse_args()

    in_arg = args.opt_input or args.pos_input
    out_arg = args.opt_output or args.pos_output
    if not in_arg or not out_arg:
        parser.error("Provide --input <file.md|file.html> --output <file.pdf>")

    in_path = Path(in_arg).resolve()
    out_path = Path(out_arg).resolve()
    if not in_path.exists():
        print(f"Error: input file not found: {in_path}", file=sys.stderr)
        sys.exit(1)

    raw_text = in_path.read_text(encoding="utf-8")
    ext = in_path.suffix.lower()
    is_html = ext in (".html", ".htm") or bool(re.search(r"<html\b|<!doctype\s+html", raw_text[:500], re.I))
    if is_html:
        html_str = _wrap_html(raw_text, is_full_html=True, title=args.title or in_path.stem)
    else:
        body = _markdown_to_html_body(raw_text)
        html_str = _wrap_html(body, is_full_html=False, title=args.title or in_path.stem)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    backend = "weasyprint"
    if not _render_with_weasyprint(html_str, str(in_path.parent), out_path):
        backend = "libreoffice"
        _render_with_soffice(html_str, out_path, timeout=args.timeout)

    size, pages = _verify_pdf(out_path)
    print(f"TAMIL PDF RENDERED | backend={backend} | output={out_path} | bytes={size} | pages={pages}")


if __name__ == "__main__":
    main()
