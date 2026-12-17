import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


SUBMISSION_DATE = "13 October 2026"
OUTPUT_NAME = "Grovan_Vision_AI_Final_Dissertation_Report.docx"
script = Path(r"D:\mushroom-farm-ai\docs\report\build_grovan_dissertation.ps1")
report_dir = script.parent
text = script.read_text(encoding="utf-8-sig")
body = text[text.index("Add-Heading 'DECLARATION'"):text.index("# Headers/footers and section numbering")]
lines = body.splitlines()
events = []


def strings(line):
    return [m.group(1).replace("''", "'") for m in re.finditer(r"'((?:[^']|'')*)'", line)]


def clean_value(value):
    value = value.replace("supplied Review 2 material", "available project evidence")
    value = value.replace("Review 2 screenshots", "interface screenshots")
    value = value.replace("Review 2 UI evidence", "interface screenshots")
    value = value.replace("the Review 2 project material", "the project literature list")
    value = value.replace("references supplied with the Review 2 project material", "verified project and foundational sources")
    value = value.replace("Review 2 and the project checklist identify", "Project records identify")
    value = value.replace("Review 2 identifies DHT22", "Project records identify DHT22")
    value = value.replace("Review 2", "")
    value = value.replace("  ", " ")
    value = value.replace("[1–5]", "[1–3]")
    value = value.replace("[18]", "[5]")
    value = value.replace("[19]", "[6]")
    value = value.replace("[10]", "[4]")
    value = value.replace("[8,9,12]", "[7]")
    value = value.replace("[6,14]", "")
    value = value.replace("[13,16]", "")
    value = value.replace("[13]", "")
    value = value.replace("[16]", "")
    value = value.replace("[11]", "")
    value = re.sub(r"review\s*2", "", value, flags=re.IGNORECASE)
    if value.startswith("Submission date:"):
        return f"Submission date: {SUBMISSION_DATE}"
    if value.startswith("The mushroom-industry review"):
        return (
            "Chen and colleagues applied an improved YOLOv5s detector to "
            "Agaricus bisporus images collected in a growing house [4]. The "
            "study illustrates that detector design and evaluation depend on "
            "the crop and image conditions. For Grovan Vision AI, the important "
            "lesson is to keep image detections, environmental readings, and "
            "biological conclusions distinct."
        )
    if value.startswith("Research in mushroom vision includes"):
        return (
            "Published work covers mushroom detection and image-based "
            "measurement. Chen and colleagues studied Agaricus detection [4], "
            "while Lu and Liaw examined measurement of common mushroom caps "
            "using image methods [7]. These tasks use different targets and "
            "evaluation procedures; neither result can be transferred directly "
            "to the project's contamination labels."
        )
    if value.startswith("Visible contamination screening is particularly"):
        return (
            "Contamination screening depends on a clear definition of the "
            "target. A box may mark a visible region, a colony, or a whole "
            "substrate bag, and those labels do not mean the same thing. "
            "Disease classification and contamination-box detection are also "
            "different tasks. The project therefore treats its one-class "
            "contamination labels as unverified until they receive a semantic "
            "review."
        )
    if value.startswith("The literature on oyster-mushroom time-lapse"):
        return (
            "Time-lapse growth tracking and geometric measurement require "
            "sequences, stable capture, and a reliable identity for each "
            "cultivation unit. The current project does not contain an "
            "independently validated bag-level temporal dataset. Growth "
            "tracking is therefore future work, not a completed result."
        )
    if value.startswith("Bibliographic details below follow"):
        return (
            "The references below are limited to sources with traceable "
            "publication details or official technical documentation. "
            "Project-specific implementation statements are supported by the "
            "software and evaluation records described in this dissertation."
        )
    if value.startswith("The following Review 2 screenshots"):
        return (
            "The following interface screenshots document the application's "
            "visible workflows. They illustrate interface states; they are "
            "not controlled usability results, model-accuracy evidence, "
            "sensor-calibration evidence, or proof of continuous external "
            "service availability."
        )
    if value.startswith("The first objective—the"):
        value = value.replace("and Review 2 UI evidence", "and interface screenshots")
    if value.startswith("The main scientific limitation"):
        value = value.replace(
            "Finally, literature metadata supplied by Review 2 is incomplete for several entries and requires verification before final submission.",
            "The bibliography is limited to sources with traceable publication details.",
        )
    value = value.replace("Review 2", "")
    if value.startswith("FastAPI exposes dashboard HTML routes"):
        value = value.replace("FastAPI exposes", "FastAPI [8] exposes", 1)
    if value.startswith("Cloud storage and dashboards can make remote images"):
        value = value.replace("Supabase is configured", "Supabase [10] is configured", 1)
    if value.startswith("The dashboard source defines upload-byte"):
        value = value.replace("YOLO", "YOLO [9]", 1)
    value = value.replace("and  screenshots", "and interface screenshots")
    value = value.replace("the  screenshots", "the interface screenshots")
    value = value.replace("  ", " ")
    return value.strip()


i = 0
while i < len(lines):
    line = lines[i]
    match = re.match(r"\s*Add-Heading\s+'((?:[^']|'')*)'\s+(\d+)", line)
    if match:
        events.append(("heading", clean_value(match.group(1).replace("''", "'")), int(match.group(2))))
    elif re.match(r"\s*Add-Text\s+'", line):
        values = strings(line)
        if values:
            events.append(("text", clean_value(values[0])))
    elif re.match(r"\s*Add-Figure\s+", line):
        values = strings(line)
        if len(values) >= 2:
            events.append(("figure", values[-2], clean_value(values[-1])))
    elif re.match(r"\s*Add-TableCaption\s+'", line):
        values = strings(line)
        if values:
            events.append(("tablecaption", clean_value(values[0])))
    elif re.match(r"\s*Add-Table\s+@\(", line):
        headers = strings(line)
        rows = []
        i += 1
        while i < len(lines) and lines[i].strip() != ")":
            if lines[i].lstrip().startswith("@("):
                rows.append([clean_value(value) for value in strings(lines[i])])
            i += 1
        if headers:
            events.append(("table", [clean_value(value) for value in headers], rows))
    elif re.match(r"\s*Add-PageBreak\b", line):
        events.append(("pagebreak",))
    elif re.match(r"\s*Add-SectionBreak\b", line):
        events.append(("sectionbreak",))
    elif re.match(r"\s*Add-Field\s+'", line):
        values = strings(line)
        if values:
            events.append(("field", values[0]))
    i += 1

doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Inches(8.27), Inches(11.69)
section.top_margin, section.bottom_margin = Inches(1.5), Inches(1)
section.left_margin = section.right_margin = Inches(1)
section.header_distance = section.footer_distance = Inches(0.5)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(8)
normal.paragraph_format.first_line_indent = Inches(0.33)
for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 12)):
    style = doc.styles[name]
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor(24, 58, 93)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    style.paragraph_format.keep_with_next = True
    style.paragraph_format.space_before = Pt(12)
    style.paragraph_format.space_after = Pt(6)
doc.styles["Heading 1"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.styles["Heading 1"].paragraph_format.first_line_indent = 0
doc.styles["Caption"].font.name = "Times New Roman"
doc.styles["Caption"].font.size = Pt(10)
doc.styles["Caption"].font.italic = True


def add_field(paragraph, instruction):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    code = OxmlElement("w:instrText")
    code.set(qn("xml:space"), "preserve")
    code.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    display = OxmlElement("w:t")
    display.text = "Update fields in Word to refresh this index."
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend((begin, code, separate, display, end))


def add_sequence(paragraph, label, number):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    code = OxmlElement("w:instrText")
    code.set(qn("xml:space"), "preserve")
    code.text = f" SEQ {label} \\* ARABIC "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    display = OxmlElement("w:t")
    display.text = str(number)
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend((begin, code, separate, display, end))


def set_page_numbering(section, number_format=None, start=None):
    page_numbers = section._sectPr.find(qn("w:pgNumType"))
    if page_numbers is None:
        page_numbers = OxmlElement("w:pgNumType")
        section._sectPr.append(page_numbers)
    if number_format:
        page_numbers.set(qn("w:fmt"), number_format)
    if start is not None:
        page_numbers.set(qn("w:start"), str(start))


def add_page_number(section):
    section.footer.is_linked_to_previous = False
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.paragraph_format.first_line_indent = 0
    add_field(footer, "PAGE")


def add_table(headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    header_props = table.rows[0]._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    header_props.append(repeat)
    for cell, value in zip(table.rows[0].cells, headers):
        cell.text = value
        shading = OxmlElement("w:shd")
        shading.set(qn("w:fill"), "603A18")
        cell._tc.get_or_add_tcPr().append(shading)
        for paragraph in cell.paragraphs:
            paragraph.paragraph_format.space_after = Pt(2)
            for run in paragraph.runs:
                run.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
                run.font.name = "Times New Roman"
                run.font.size = Pt(9)
    for row in rows:
        cells = table.add_row().cells
        for col, cell in enumerate(cells):
            cell.text = row[col] if col < len(row) else ""
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(2)
                paragraph.paragraph_format.line_spacing = 1
                for run in paragraph.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(9)
    doc.add_paragraph()


# Re-create title pages from verified academic details.
cover = [
    ("VELLORE INSTITUTE OF TECHNOLOGY", 12, True),
    ("SCHOOL OF COMPUTER SCIENCE ENGINEERING AND INFORMATION SYSTEMS", 11, True),
    ("DEPARTMENT OF COMPUTER APPLICATIONS", 11, True),
    ("PAAML698 — DISSERTATION-I", 12, True),
    ("GROVAN VISION AI: SMART MUSHROOM ANALYTICS", 24, True),
    ("A dissertation submitted in partial fulfilment of the requirements for the degree of", 12, False),
    ("MASTER OF SCIENCE IN ARTIFICIAL INTELLIGENCE AND MACHINE LEARNING", 14, True),
    ("Submitted by", 12, False),
    ("GUNACHANDAR DEENADAYALAN", 14, True),
    ("Registration Number: 25MAG0028", 12, False),
    ("Under the supervision of", 12, False),
    ("Dr. Gitanjali J, Professor Grade 1", 12, True),
    ("Department of Computer Applications, SCORE", 12, False),
    ("Vellore Institute of Technology, Vellore", 12, False),
    (SUBMISSION_DATE.upper(), 12, True),
]
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.first_line_indent = 0
logo = report_dir / "grovan_figures" / "vit_logo.jpg"
if logo.exists():
    p.add_run().add_picture(str(logo), width=Inches(1.1))
for index, (value, size, bold) in enumerate(cover):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = 0
    p.paragraph_format.space_after = Pt(7)
    run = p.add_run(value)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    if index == 4:
        run.font.color.rgb = RGBColor(24, 58, 93)
doc.add_page_break()

front = doc.add_section(WD_SECTION.NEW_PAGE)
front.page_width, front.page_height = Inches(8.27), Inches(11.69)
front.top_margin, front.bottom_margin = Inches(1.5), Inches(1)
front.left_margin = front.right_margin = Inches(1)
front.header.is_linked_to_previous = False
front.footer.is_linked_to_previous = False
set_page_numbering(front, "lowerRoman", 2)
logo = report_dir / "grovan_figures" / "vit_logo.jpg"
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.first_line_indent = 0
if logo.exists():
    p.add_run().add_picture(str(logo), width=Inches(0.9))
for value, size, bold in cover:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = 0
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(value)
    run.font.name = "Times New Roman"
    run.font.size = Pt(min(size, 18))
    run.bold = bold
doc.add_page_break()

headings = [(event[1], event[2]) for event in events if event[0] == "heading"]
figures = [event[2] for event in events if event[0] == "figure"]
table_captions = [event[1] for event in events if event[0] == "tablecaption"]
figure_number = 0
table_number = 0
main_section = None
references = [
    "[1] Hendinata, L. K., and Fikri, A. I. R. (2023). Development of IoT-Based Temperature and Relative Humidity Monitoring System for Mushroom Cultivation House. Jurnal Ecotipe, 10(1), 95–102. https://doi.org/10.33019/jurnalecotipe.v10i1.3919.",
    "[2] Sandikyawan, R. R., and Arifin, S. (2024). Monitoring System Indoor Mushroom Cultivation via Telegram Bot. Journal of Informatics Development, 2(2), 45–56. https://doi.org/10.30741/jid.v2i2.1348.",
    "[3] Wibowo, B. C., Rozaq, I. A., and Pratama, T. (2023). Implementation of Monitoring and Control Temperature and Humidity Based on IoT in the Oyster Mushroom Cultivation Room. PROtek: Jurnal Ilmiah Teknik Elektro, 10(2), 85–92. https://doi.org/10.33387/protk.v10i2.4863.",
    "[4] Chen, C., Wang, F., Cai, Y., Yi, S., and Zhang, B. (2023). An Improved YOLOv5s-Based Agaricus bisporus Detection Algorithm. Agronomy, 13(7), 1871. https://doi.org/10.3390/agronomy13071871.",
    "[5] Redmon, J., Divvala, S., Girshick, R., and Farhadi, A. (2016). You Only Look Once: Unified, Real-Time Object Detection. Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition, 779–788. https://doi.org/10.1109/CVPR.2016.91.",
    "[6] Lin, T.-Y., Maire, M., Belongie, S., Hays, J., Perona, P., Ramanan, D., Dollár, P., and Zitnick, C. L. (2014). Microsoft COCO: Common Objects in Context. European Conference on Computer Vision, 740–755. https://doi.org/10.1007/978-3-319-10602-1_48.",
    "[7] Lu, C.-P., and Liaw, J.-J. (2020). A Novel Image Measurement Algorithm for Common Mushroom Caps Based on Convolutional Neural Network. Computers and Electronics in Agriculture, 171, 105336. https://doi.org/10.1016/j.compag.2020.105336.",
    "[8] FastAPI. FastAPI documentation. https://fastapi.tiangolo.com/ (accessed 13 October 2026).",
    "[9] Ultralytics. Ultralytics YOLO documentation. https://docs.ultralytics.com/ (accessed 13 October 2026).",
    "[10] Supabase. Storage documentation. https://supabase.com/docs/guides/storage (accessed 13 October 2026).",
]

for event in events:
    kind = event[0]
    if kind == "heading":
        doc.add_heading(event[1], level=max(1, min(event[2], 3)))
        if event[1] == "REFERENCES":
            for reference in references:
                paragraph = doc.add_paragraph(reference)
                paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                paragraph.paragraph_format.left_indent = Inches(0.25)
                paragraph.paragraph_format.first_line_indent = Inches(-0.25)
    elif kind == "text":
        doc.add_paragraph(event[1])
    elif kind == "pagebreak":
        doc.add_page_break()
    elif kind == "sectionbreak":
        main_section = doc.add_section(WD_SECTION.NEW_PAGE)
        main_section.page_width, main_section.page_height = Inches(8.27), Inches(11.69)
        main_section.top_margin, main_section.bottom_margin = Inches(1.5), Inches(1)
        main_section.left_margin = main_section.right_margin = Inches(1)
        main_section.header.is_linked_to_previous = False
        main_section.footer.is_linked_to_previous = False
        set_page_numbering(main_section, "decimal", 1)
        header = main_section.header.paragraphs[0]
        header.alignment = WD_ALIGN_PARAGRAPH.CENTER
        header.paragraph_format.first_line_indent = 0
        header_run = header.add_run("GROVAN VISION AI: SMART MUSHROOM ANALYTICS  |  25MAG0028")
        header_run.font.name = "Times New Roman"
        header_run.font.size = Pt(9)
        add_page_number(main_section)
    elif kind == "field":
        instruction = event[1]
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = 0
        add_field(p, instruction)
    elif kind == "tablecaption":
        table_number += 1
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = 0
        p.style = "Caption"
        p.add_run("Table ")
        add_sequence(p, "Table", table_number)
        p.add_run(f" — {event[1]}").italic = True
    elif kind == "table":
        add_table(event[1], event[2])
    elif kind == "figure":
        figure_number += 1
        name, caption = event[1], event[2]
        path = report_dir / "diagrams" / name
        if not path.exists():
            path = report_dir / "grovan_figures" / name
        if not path.exists():
            raise FileNotFoundError(path)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = 0
        p.add_run().add_picture(str(path), width=Inches(5.8 if name.startswith("ui_") else 6.1))
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = 0
        p.style = "Caption"
        p.add_run("Figure ")
        add_sequence(p, "Figure", figure_number)
        p.add_run(f" — {caption}")

if main_section is None:
    raise RuntimeError("The dissertation source did not contain its main-section break.")

doc.core_properties.title = "Grovan Vision AI: Smart Mushroom Analytics"
doc.core_properties.subject = "MSc AI & ML Dissertation-I"
doc.core_properties.author = "Gunachandar Deenadayalan"
doc.core_properties.keywords = "mushroom detection, contamination screening, YOLO, annotation review, farm monitoring"
settings = doc.settings._element
update_fields = OxmlElement("w:updateFields")
update_fields.set(qn("w:val"), "true")
settings.append(update_fields)
output = report_dir / OUTPUT_NAME
doc.save(output)
print(
    f"Created {output}; {len(events)} content events, "
    f"{len(headings)} headings, {sum(e[0] == 'table' for e in events)} tables, "
    f"{len(figures)} figures, {sum(e[0] == 'text' for e in events)} paragraphs."
)
