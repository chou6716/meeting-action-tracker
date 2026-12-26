"""Generate downloads in memory. The transcript and private comments stay out."""
from io import BytesIO
from pathlib import Path
from functools import lru_cache
from xml.sax.saxutils import escape
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TextFields(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("*", mode="after")
    @classmethod
    def printable(cls, value):
        if isinstance(value, str) and re.search(r"[\x00-\x08\x0b-\x0c\x0e-\x1f\ufffe\uffff]", value):
            raise ValueError("Invalid character")
        return value


class Item(TextFields):
    task: str = Field(min_length=1, max_length=30000)
    owner: str = Field(default="", max_length=2000)
    deadline: str = Field(default="", max_length=2000)
    resolved: bool = Field(strict=True)
    removed: bool = Field(default=False, strict=True)


class Meeting(TextFields):
    title: str = Field(min_length=1, max_length=1000)
    date: str = ""
    organizer: str = ""
    department: str = ""
    participants: str = Field(default="", max_length=30000)
    items: list[Item]
    questions: list[str] = Field(default_factory=list)

    @property
    def metadata(self):
        return [(key.title(), getattr(self, key)) for key in
                ("date", "organizer", "department", "participants") if getattr(self, key)]


HEAD = ("Action item", "Owner", "Deadline", "Status")
NOTE = "Prepared with AI assistance."


def render_file(meeting, kind):
    rows = [(i.task, i.owner or "Unassigned", i.deadline or "Unspecified",
             "Removed" if i.removed else "Confirmed" if i.resolved else "Pending") for i in meeting.items]
    if not rows and not meeting.questions:
        raise ValueError("Nothing to export")
    stream = BytesIO()
    {"xlsx": spreadsheet, "docx": document, "pdf": pdf}[kind](meeting, rows, stream)
    stream.seek(0)
    return stream


def document(m, rows, stream):
    from docx import Document
    from docx.shared import Inches
    from docx.oxml import OxmlElement
    doc = Document()
    doc.add_heading(m.title, 0)
    for label, value in m.metadata:
        p = doc.add_paragraph()
        p.add_run(label + ": ").bold = True
        p.add_run(value)
    def section(heading, entries):
        doc.add_heading(heading, level=1)
        table = doc.add_table(rows=0, cols=4)
        table.style = "Light Shading Accent 1"
        table.autofit = False
        for col, size in zip(table.columns, [3, 1.15, 1.25, 1.1]):
            col.width = Inches(size)
        for row in [HEAD, *entries]:
            cells = table.add_row().cells
            for cell, value in zip(cells, row):
                cell.text = value
        table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    if confirmed := [r for r in rows if r[-1] == "Confirmed"]:
        section("Confirmed action items", confirmed)
    if m.questions:
        doc.add_heading("Outstanding questions", level=1)
        for q in m.questions:
            doc.add_paragraph(q, style="List Bullet")
    if removed := [r for r in rows if r[-1] == "Removed"]:
        section("Removed items", removed)
    if pending := [r for r in rows if r[-1] == "Pending"]:
        section("Unresolved items", pending)
    doc.add_paragraph(NOTE).runs[0].italic = True
    doc.save(stream)


def spreadsheet(m, rows, stream):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from textwrap import wrap
    wb = Workbook()
    sheet = wb.active
    sheet.title = "Action items"
    widths = [60, 24, 29, 18]
    for i, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(i)].width = width

    def add(values, accent=False):
        sheet.append(list(values))
        height = 1
        for cell, value, width in zip(sheet[sheet.max_row], values, widths):
            cell.data_type = "s"  # Treat user text, including leading =, as literal.
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            cell.font = Font(name="Calibri", size=11, bold=accent,
                             color="FFFFFF" if accent else "183448")
            cell.fill = PatternFill("solid", fgColor="08695F" if accent else "EFF6F6")
            height = max(height, sum(max(1, len(wrap(line, width-3))) for line in value.splitlines()))
        sheet.row_dimensions[sheet.max_row].height = min(405, 16*height+10)

    confirmed = [r for r in rows if r[-1] == "Confirmed"]
    if confirmed:
        add(HEAD, True)
        for row in confirmed:
            add(row)
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
    for status, heading in [("Removed", "Removed items"), ("Pending", "Unresolved items")]:
        entries = [r for r in rows if r[-1] == status]
        if entries:
            if confirmed or (status == "Pending" and any(r[-1] == "Removed" for r in rows)):
                sheet.append([""])
            add([heading], True)
            add(HEAD, True)
            for row in entries:
                add(row)
    sheet = wb.create_sheet("Meeting")
    widths = [24, 88]
    sheet.column_dimensions["A"].width, sheet.column_dimensions["B"].width = widths
    add(["Meeting", m.title], True)
    for pair in m.metadata:
        add(pair)
    for question in m.questions:
        add(["Outstanding question", question])
    add(["Notes", NOTE])
    wb.save(stream)


@lru_cache(maxsize=1)
def pdf_fonts():
    import reportlab
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    for directory, regular, bold in [
        ("C:/Windows/Fonts", "arial.ttf", "arialbd.ttf"),
        ("/usr/share/fonts/truetype/dejavu", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
        (Path(reportlab.__file__).parent / "fonts", "Vera.ttf", "VeraBd.ttf"),
    ]:
        if all((Path(directory)/f).is_file() for f in [regular, bold]):
            for name, f in zip(("Tracker", "TrackerBold"), (regular, bold)):
                pdfmetrics.registerFont(TTFont(name, str(Path(directory)/f)))
            return "Tracker", "TrackerBold"
    return "Helvetica", "Helvetica-Bold"


def pdf(m, rows, stream):
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
    from reportlab.lib.pagesizes import A4
    regular, bold = pdf_fonts()

    def line(value, size=10, heavy=False, color="#17374A"):
        style = ParagraphStyle("text", fontName=bold if heavy else regular, fontSize=size,
                               leading=size*1.4, textColor=colors.HexColor(color))
        return Paragraph(escape(value).replace("\n", "<br/>"), style)

    body = [line("MEETING FOLLOW-UP", 10, True, "#096A60"), Spacer(1, 6), line(m.title, 20, True),
            Spacer(1, 12)]
    body.extend(line(k + ": " + v) for k,v in m.metadata)
    def section(heading, entries):
        body.extend([Spacer(1, 18), line(heading, 14, True), Spacer(1, 8)])
        data = [[line(v, 9, True, "#FFFFFF") for v in HEAD]]
        data.extend([line(v, 9) for v in row] for row in entries)
        table = Table(data, colWidths=[220, 90, 105, 80], repeatRows=1, splitInRow=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#08695F")),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.HexColor("#EFF6F6"), colors.white]),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("TOPPADDING", (0,0), (-1,-1), 8), ("BOTTOMPADDING", (0,0), (-1,-1), 8)]))
        body.append(table)
    if confirmed := [r for r in rows if r[-1] == "Confirmed"]:
        section("Confirmed action items", confirmed)
    if m.questions:
        body.extend([Spacer(1, 18), line("Outstanding questions", 14, True)])
        body.extend(line("- " + q) for q in m.questions)
    if removed := [r for r in rows if r[-1] == "Removed"]:
        section("Removed items", removed)
    if pending := [r for r in rows if r[-1] == "Pending"]:
        section("Unresolved items", pending)
    body.extend([Spacer(1, 18), line(NOTE, 9)])
    SimpleDocTemplate(stream, pagesize=A4, title=m.title, leftMargin=42, rightMargin=42,
                      topMargin=42, bottomMargin=42).build(body)
