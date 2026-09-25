# documents.py
import ast, json, os, tempfile
from . import config

def generate_document(content_json: dict, doc_type: str, out_path: str) -> str:
    """
    Write the document to out_path and return it. Path is already validated.

    Written atomically: built into a temp file next to out_path, then moved
    into place only once generation fully succeeds. Some document libraries
    (reportlab in particular) stream directly to the destination file as they
    build it — if content_json triggers an error partway through, without this
    the half-written file would still be sitting at out_path, and would look
    like a "successful" but corrupted document to anything that finds it later.
    """
    content_json = _normalize(content_json)

    out_path  = str(out_path)
    directory = os.path.dirname(out_path) or "."
    suffix    = os.path.splitext(out_path)[1]
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".tmp_", suffix=suffix)
    os.close(fd)
    try:
        if doc_type == "pdf":
            _pdf(content_json, tmp_path)
        elif doc_type == "docx":
            _docx(content_json, tmp_path)
        elif doc_type == "xlsx":
            _xlsx(content_json, tmp_path)
        elif doc_type == "html":
            _html(content_json, tmp_path)
        else:
            raise ValueError(f"Unknown doc_type: {doc_type}")
        os.replace(tmp_path, out_path)   # atomic on the same filesystem
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise
    return out_path


def _normalize(content_json: dict) -> dict:
    """Coerce every table section's content into a real list of row-lists.

    The model is supposed to send table content as a JSON array of arrays —
    [[1000, 0.5, 60], [2000, 1.0, 60]] — but a model that drifts from the
    schema can instead send it as a plain string, e.g. the literal text
    "[[1000, 0.5, 60], ...]" or a CSV-style blob. Every writer below just
    does `for row in section["content"]`; handed a string, Python iterates
    it one CHARACTER at a time, silently producing hundreds of one-character
    garbage rows instead of failing loudly. This is exactly what produced
    the corrupted-looking reports — the file itself was valid, the data
    inside it wasn't. Recovering the real rows here, once, means every
    writer downstream always gets a clean list of lists.
    """
    sections = content_json.get("sections", [])
    fixed = []
    for s in sections:
        s = dict(s)
        if s.get("type") == "table":
            s["content"] = _coerce_rows(s.get("content"))
        fixed.append(s)
    out = dict(content_json)
    out["sections"] = fixed
    return out


def _coerce_rows(content) -> list:
    # Already the right shape.
    if isinstance(content, list) and all(isinstance(r, (list, tuple)) for r in content):
        return [list(r) for r in content]

    if isinstance(content, str):
        text = content.strip()
        # A JSON- or Python-literal-encoded table sent as text.
        for parser in (json.loads, ast.literal_eval):
            try:
                parsed = parser(text)
                if isinstance(parsed, list) and all(isinstance(r, (list, tuple)) for r in parsed):
                    return [list(r) for r in parsed]
            except Exception:
                pass
        # CSV-style fallback: one row per line, split on commas.
        lines = [ln for ln in text.splitlines() if ln.strip()]
        if lines:
            return [[cell.strip() for cell in ln.split(",")] for ln in lines]
        return [[text]] if text else [[""]]

    # A flat list of scalars — treat it as a single row.
    if isinstance(content, list):
        return [content]

    return [[content]]


# ── PDF ──────────────────────────────────────────────────────────────────────

def _pdf(data: dict, path: str):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib            import colors
    from reportlab.lib.styles     import ParagraphStyle
    from reportlab.lib.units      import cm
    from reportlab.lib.enums      import TA_CENTER
    from reportlab.platypus       import (SimpleDocTemplate, Paragraph, Spacer,
                                           Table, TableStyle, PageBreak, Preformatted)

    BLUE  = colors.HexColor("#1A3C5E")
    GRAY  = colors.HexColor("#F5F5F5")
    CGRAY = colors.HexColor("#F4F4F4")

    title_s   = ParagraphStyle("T", fontSize=22, textColor=BLUE, alignment=TA_CENTER,
                                fontName="Helvetica-Bold", spaceAfter=16)
    heading_s = ParagraphStyle("H", fontSize=13, textColor=BLUE,
                                fontName="Helvetica-Bold", spaceBefore=14, spaceAfter=6)
    body_s    = ParagraphStyle("B", fontSize=11, leading=15, spaceAfter=6)
    code_s    = ParagraphStyle("C", fontSize=9,  fontName="Courier",
                                backColor=CGRAY, leftIndent=8, spaceAfter=6)

    doc   = SimpleDocTemplate(path, pagesize=A4,
                              leftMargin=2*cm, rightMargin=2*cm,
                              topMargin=2*cm,  bottomMargin=2*cm)
    story = [Spacer(1, 3*cm),
             Paragraph(data.get("title", "Report"), title_s),
             PageBreak()]

    for s in data.get("sections", []):
        story.append(Paragraph(s["heading"], heading_s))
        t = s.get("type", "text")
        if t == "text":
            story.append(Paragraph(str(s["content"]), body_s))
        elif t == "code":
            story.append(Preformatted(str(s["content"]), code_s))
        elif t == "table":
            rows  = [s.get("columns", [])] + s["content"]
            tbl   = Table(rows)
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0,0),(-1,0), BLUE),
                ("TEXTCOLOR",  (0,0),(-1,0), colors.white),
                ("FONTNAME",   (0,0),(-1,0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white, GRAY]),
                ("GRID",(0,0),(-1,-1),0.4,colors.lightgrey),
                ("FONTSIZE",(0,0),(-1,-1),10),
            ]))
            story.append(tbl)
        story.append(Spacer(1, 0.2*cm))

    doc.build(story)


# ── DOCX ─────────────────────────────────────────────────────────────────────

def _docx(data: dict, path: str):
    from docx           import Document
    from docx.shared    import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    BLUE = RGBColor(0x1A, 0x3C, 0x5E)
    doc  = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    p   = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(data.get("title", "Report"))
    run.bold = True; run.font.size = Pt(22); run.font.color.rgb = BLUE
    doc.add_page_break()

    for s in data.get("sections", []):
        h = doc.add_heading(s["heading"], level=1)
        h.runs[0].font.color.rgb = BLUE
        t = s.get("type", "text")
        if t == "text":
            doc.add_paragraph(str(s["content"]))
        elif t == "code":
            p = doc.add_paragraph()
            r = p.add_run(str(s["content"]))
            r.font.name = "Courier New"; r.font.size = Pt(9)
        elif t == "table":
            cols = s.get("columns", [])
            tbl  = doc.add_table(rows=1+len(s["content"]), cols=len(cols))
            tbl.style = "Table Grid"
            for i, col in enumerate(cols):
                tbl.rows[0].cells[i].text = col
                tbl.rows[0].cells[i].paragraphs[0].runs[0].bold = True
            for ri, row in enumerate(s["content"]):
                for ci, val in enumerate(row):
                    tbl.rows[ri+1].cells[ci].text = str(val)
    doc.save(path)


# ── XLSX ─────────────────────────────────────────────────────────────────────

def _xlsx(data: dict, path: str):
    from openpyxl        import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils  import get_column_letter

    BLUE = "1A3C5E"
    ALT  = "EEF4FA"
    wb   = Workbook()
    ws   = wb.active
    ws.title = data.get("title", "Report")[:31]
    r = 1

    ws.cell(r,1, data.get("title","Report")).font = Font(bold=True, size=16, color="FFFFFF")
    ws.cell(r,1).fill = PatternFill("solid", fgColor=BLUE)
    r += 2

    for s in data.get("sections", []):
        ws.cell(r,1, s["heading"]).font = Font(bold=True, size=12, color=BLUE)
        r += 1
        t = s.get("type","text")
        if t == "text":
            ws.cell(r,1, str(s["content"])).alignment = Alignment(wrap_text=True)
            r += 2
        elif t == "table":
            cols = s.get("columns",[])
            for ci, col in enumerate(cols,1):
                cell = ws.cell(r,ci,col)
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor=BLUE)
            r += 1
            for ri, row in enumerate(s["content"]):
                fill = ALT if ri%2==0 else "FFFFFF"
                for ci, val in enumerate(row,1):
                    ws.cell(r,ci,val).fill = PatternFill("solid", fgColor=fill)
                r += 1
            r += 1

    for col in ws.columns:
        w = max((len(str(c.value or "")) for c in col), default=10)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(w+4,50)
    wb.save(path)


# ── HTML ─────────────────────────────────────────────────────────────────────

HTML_TMPL = """<!DOCTYPE html><html><head><meta charset="utf-8">
<title>{title}</title><style>
body{{font-family:Calibri,sans-serif;max-width:900px;margin:40px auto;color:#333}}
h1{{color:#1A3C5E;border-bottom:2px solid #1A3C5E;padding-bottom:6px}}
h2{{color:#1A3C5E;margin-top:28px}}
pre{{background:#F4F4F4;padding:10px;border-radius:4px;overflow-x:auto;font-size:13px}}
table{{border-collapse:collapse;width:100%;margin:12px 0}}
th{{background:#1A3C5E;color:#fff;padding:9px;text-align:left}}
td{{padding:7px 9px;border-bottom:1px solid #ddd}}
tr:nth-child(even){{background:#EEF4FA}}
.cover{{text-align:center;padding:50px 0 30px}}
</style></head><body>
<div class="cover"><h1>{title}</h1></div>
{sections}
</body></html>"""

def _html(data: dict, path: str):
    parts = []
    for s in data.get("sections", []):
        parts.append(f"<h2>{s['heading']}</h2>")
        t = s.get("type","text")
        if t == "text":
            parts.append(f"<p>{s['content']}</p>")
        elif t == "code":
            parts.append(f"<pre><code>{s['content']}</code></pre>")
        elif t == "table":
            cols = s.get("columns",[])
            th   = "".join(f"<th>{c}</th>" for c in cols)
            rows = "".join(
                "<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>"
                for row in s["content"]
            )
            parts.append(f"<table><tr>{th}</tr>{rows}</table>")
    html = HTML_TMPL.format(title=data.get("title","Report"), sections="\n".join(parts))
    with open(path,"w",encoding="utf-8") as f:
        f.write(html)
