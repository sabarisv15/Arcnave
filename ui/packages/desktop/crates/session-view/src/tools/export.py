"""Convert chat content in memory after Save As. Never interpret it as code."""
import csv
import io
import sys

kind = sys.argv[1]
body = sys.stdin.buffer.read().decode("utf-8").replace("\r\n", "\n")
out = io.BytesIO()
if kind == "docx":
    from docx import Document
    doc = Document()
    for i, line in enumerate(body.splitlines()):
        line = line.rstrip()
        if line.startswith("**") and line.endswith("**"):
            line = line[2:-2]
        if line.startswith("#") or (i == 0 and len(line) < 80):
            doc.add_heading(line.lstrip("# "), 0 if i == 0 else 1)
        else:
            doc.add_paragraph(line)
    doc.save(out)
elif kind == "pptx":
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor
    deck = Presentation()
    deck.slide_width = Inches(13.333)
    for page in body.split("\n---\n"):
        lines = page.strip().splitlines()
        if not lines:
            continue
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = RGBColor(16, 43, 54)
        for top, size, value in [(0.65, 34, lines[0].lstrip("# ")), (2, 21, "\n".join(lines[1:]))]:
            box = slide.shapes.add_textbox(Inches(0.85), Inches(top), Inches(11.6), Inches(1.3 if top < 1 else 5))
            box.text_frame.word_wrap = True
            box.text = value
            for para in box.text_frame.paragraphs:
                para.font.size = Pt(size)
                para.font.color.rgb = RGBColor(124, 227, 213) if top < 1 else RGBColor(246, 248, 249)
    deck.save(out)
elif kind == "xlsx":
    from openpyxl import Workbook
    book = Workbook()
    sheet = book.active
    for r, values in enumerate(csv.reader(io.StringIO(body)), 1):
        for c, value in enumerate(values, 1):
            cell = sheet.cell(r, c, value)
            cell.data_type = "s"
    sheet.freeze_panes = "A2"
    book.save(out)
elif kind == "pdf":
    import pymupdf as fitz
    import html
    writer = fitz.DocumentWriter(out)
    story = fitz.Story(html="<p>" + html.escape(body).replace("\n","<br>") + "</p>")
    rect = fitz.paper_rect("a4")
    for _ in range(1000):
        device = writer.begin_page(rect)
        more, _ = story.place(rect + (50,50,-50,-50))
        story.draw(device)
        writer.end_page()
        if not more:
            break
    else:
        raise ValueError("Too many pages")
    writer.close()
sys.stdout.buffer.write(out.getvalue())
