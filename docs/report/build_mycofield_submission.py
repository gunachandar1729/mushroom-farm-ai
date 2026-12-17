"""Build the new MycoField dissertation without using earlier report drafts."""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = Path(__file__).resolve().parent
OUTPUT_DOCX = REPORT_DIR / "MycoField_Final_Dissertation.docx"
OUTPUT_PDF = REPORT_DIR / "MycoField_Final_Dissertation.pdf"
SESSION_FILES = Path.home() / ".copilot" / "session-state" / "8732f7eb-abb2-457e-b74d-d42e5acea949" / "files"
SOURCE_IMAGES = SESSION_FILES / "review2_images"
GENERATED_ASSETS = SESSION_FILES / "mycofield_submission_assets"

sys.path.insert(0, str(REPORT_DIR))
from mycofield_final_content_2026 import (  # noqa: E402
    ABBREVIATIONS,
    APPENDICES,
    CHAPTERS,
    EXTRA_TABLES,
    FIGURES,
    REFERENCES,
    TABLES,
)

PAGE_WIDTH = 8.5
PAGE_HEIGHT = 11.0
LEFT_MARGIN = 1.5
RIGHT_MARGIN = 1.0
TOP_MARGIN = 1.0
BOTTOM_MARGIN = 1.0
CONTENT_WIDTH = PAGE_WIDTH - LEFT_MARGIN - RIGHT_MARGIN
BLUE = "365F91"
LIGHT_BLUE = "DCE6F1"
MID_BLUE = "4F81BD"
INK = "222222"
MUTED = "606B75"
TABLES_ALL = {**TABLES, **EXTRA_TABLES}

FIGURE_NUMBERS: dict[str, str] = {}
TABLE_NUMBERS: dict[str, str] = {}
BOOKMARK_IDS = 10


def set_run_font(run: Any, name: str = "Times New Roman", size: float = 12, bold: bool | None = None, color: str | None = None) -> None:
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def set_cell_shading(cell: Any, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = tc_pr.find(qn("w:shd"))
    if shading is None:
        shading = OxmlElement("w:shd")
        tc_pr.append(shading)
    shading.set(qn("w:fill"), fill)


def set_cell_margins(cell: Any, top: int = 70, start: int = 75, bottom: int = 70, end: int = 75) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for edge, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_repeat_table_header(row: Any) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    tr_pr.append(repeat)


def set_row_no_split(row: Any) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def set_cell_border(cell: Any, **kwargs: Any) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        if edge not in kwargs:
            continue
        tag = "w:" + edge
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        for key in ["val", "sz", "space", "color"]:
            if key in kwargs[edge]:
                element.set(qn("w:" + key), str(kwargs[edge][key]))


def add_field(paragraph: Any, instruction: str) -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(separate)
    run._r.append(placeholder)
    run._r.append(end)


def add_page_number(paragraph: Any) -> None:
    add_field(paragraph, "PAGE")


def add_bookmark(paragraph: Any, name: str) -> None:
    global BOOKMARK_IDS
    bookmark_id = str(BOOKMARK_IDS)
    BOOKMARK_IDS += 1
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), bookmark_id)
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), bookmark_id)
    paragraph._p.insert(0, start)
    paragraph._p.append(end)


def add_page_border(section: Any) -> None:
    sect_pr = section._sectPr
    borders = sect_pr.find(qn("w:pgBorders"))
    if borders is None:
        borders = OxmlElement("w:pgBorders")
        sect_pr.append(borders)
    borders.set(qn("w:offsetFrom"), "page")
    borders.set(qn("w:display"), "allPages")
    for edge in ("top", "left", "bottom", "right"):
        node = OxmlElement(f"w:{edge}")
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), "6")
        node.set(qn("w:space"), "22")
        node.set(qn("w:color"), BLUE)
        borders.append(node)


def set_page_numbering(section: Any, fmt: str, start: int) -> None:
    sect_pr = section._sectPr
    node = sect_pr.find(qn("w:pgNumType"))
    if node is None:
        node = OxmlElement("w:pgNumType")
        sect_pr.append(node)
    node.set(qn("w:fmt"), fmt)
    node.set(qn("w:start"), str(start))


def apply_section_geometry(section: Any) -> None:
    section.page_width = Inches(PAGE_WIDTH)
    section.page_height = Inches(PAGE_HEIGHT)
    section.left_margin = Inches(LEFT_MARGIN)
    section.right_margin = Inches(RIGHT_MARGIN)
    section.top_margin = Inches(TOP_MARGIN)
    section.bottom_margin = Inches(BOTTOM_MARGIN)
    section.header_distance = Inches(0.5)
    section.footer_distance = Inches(0.5)
    add_page_border(section)


def configure_styles(document: Document) -> None:
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.first_line_indent = Inches(0.35)

    body = document.styles["Body Text"]
    body.font.name = "Times New Roman"
    body._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    body.font.size = Pt(12)
    body.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    body.paragraph_format.line_spacing = 1.5
    body.paragraph_format.space_after = Pt(6)
    body.paragraph_format.first_line_indent = Inches(0.35)

    for name, size, color, before, after in (
        ("Heading 1", 14, BLUE, 24, 10),
        ("Heading 2", 13, MID_BLUE, 14, 5),
        ("Heading 3", 12, MID_BLUE, 10, 4),
    ):
        style = document.styles[name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.line_spacing = 1.0
        style.paragraph_format.first_line_indent = Inches(0)

    caption = document.styles["Caption"]
    caption.font.name = "Times New Roman"
    caption._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    caption.font.size = Pt(9)
    caption.font.bold = True
    caption.font.color.rgb = RGBColor.from_string(MID_BLUE)
    caption.paragraph_format.space_before = Pt(4)
    caption.paragraph_format.space_after = Pt(6)
    caption.paragraph_format.line_spacing = 1.0
    caption.paragraph_format.keep_with_next = True


def configure_footer(section: Any, visible: bool) -> None:
    section.footer.is_linked_to_previous = False
    footer = section.footer
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    if not visible:
        paragraph.text = ""
        return
    run = paragraph.add_run("25MAG0028  |  GUNACHANDAR D  |  MYCOFIELD     ")
    set_run_font(run, size=8, color=MUTED)
    add_page_number(paragraph)
    for run in paragraph.runs:
        set_run_font(run, size=8, color=MUTED)


def add_toc_field(document: Document) -> None:
    p = document.add_paragraph()
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.line_spacing = 1.0
    add_field(p, 'TOC \\o "1-2" \\h \\z \\u')


def add_page_reference_entry(document: Document, title: str, bookmark: str) -> None:
    p = document.add_paragraph()
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.left_indent = Inches(0.12)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.tab_stops.add_tab_stop(Inches(CONTENT_WIDTH - 0.15), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    run = p.add_run(title)
    set_run_font(run, size=10.5)
    p.add_run("\t")
    add_field(p, f"PAGEREF {bookmark} \\h")


def add_list_pages(document: Document, heading: str, items: list[tuple[str, str]]) -> None:
    p = document.add_paragraph(heading, style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for title, bookmark in items:
        add_page_reference_entry(document, title, bookmark)


def add_body_paragraph(document: Document, text: str) -> None:
    p = document.add_paragraph(text, style="Body Text")
    p.paragraph_format.widow_control = True


def add_bullet(document: Document, text: str) -> None:
    p = document.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Inches(0.45)
    p.paragraph_format.first_line_indent = Inches(-0.2)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(text)
    set_run_font(run, size=11.5)


def add_code_block(document: Document, text: str) -> None:
    p = document.add_paragraph()
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.left_indent = Inches(0.15)
    p.paragraph_format.right_indent = Inches(0.15)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    pPr = p._p.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), "F2F4F6")
    pPr.append(shading)
    run = p.add_run(text)
    set_run_font(run, name="Consolas", size=8.5, color="1F2933")


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        Path("C:/Windows/Fonts/arialbd.ttf") if bold else Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/calibrib.ttf") if bold else Path("C:/Windows/Fonts/calibri.ttf"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: Any, max_width: int) -> list[str]:
    output: list[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        current = ""
        for word in words:
            trial = word if not current else f"{current} {word}"
            if draw.textbbox((0, 0), trial, font=font)[2] <= max_width or not current:
                current = trial
            else:
                output.append(current)
                current = word
        if current:
            output.append(current)
    return output


def draw_dashed_line(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], fill: str, width: int = 4) -> None:
    x1, y1 = start
    x2, y2 = end
    distance = math.hypot(x2 - x1, y2 - y1)
    if distance == 0:
        return
    dx = (x2 - x1) / distance
    dy = (y2 - y1) / distance
    cursor = 0.0
    while cursor < distance:
        stop = min(distance, cursor + 16)
        draw.line(
            (x1 + dx * cursor, y1 + dy * cursor, x1 + dx * stop, y1 + dy * stop),
            fill=fill,
            width=width,
        )
        cursor += 28


def edge_points(first: tuple[int, int, int, int], second: tuple[int, int, int, int]) -> tuple[tuple[int, int], tuple[int, int]]:
    ax, ay, aw, ah = first
    bx, by, bw, bh = second
    x1, y1 = ax + aw // 2, ay + ah // 2
    x2, y2 = bx + bw // 2, by + bh // 2
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return (x1, y1), (x2, y2)
    scale_a = min((aw / 2) / abs(dx) if dx else math.inf, (ah / 2) / abs(dy) if dy else math.inf)
    scale_b = min((bw / 2) / abs(dx) if dx else math.inf, (bh / 2) / abs(dy) if dy else math.inf)
    start = (round(x1 + dx * scale_a), round(y1 + dy * scale_a))
    end = (round(x2 - dx * scale_b), round(y2 - dy * scale_b))
    return start, end


DIAGRAMS: dict[str, dict[str, Any]] = {
    "architecture": {
        "title": "MycoField System Architecture",
        "subtitle": "Solid lines: repository/configured application paths | Dashed boundary: team-reported external writer",
        "nodes": [
            {"box": (70, 250, 330, 130), "text": "ESP32-CAM + DHT22\nreported farm setup", "fill": "EEF3F8", "dashed": True},
            {"box": (505, 250, 340, 130), "text": "Supabase\nfarm images and records", "fill": "EAF4F4"},
            {"box": (955, 250, 360, 130), "text": "FastAPI backend\ndashboard + API routes", "fill": "DCE6F1"},
            {"box": (1370, 250, 300, 130), "text": "Browser dashboard\noperator review", "fill": "EAF4F4"},
            {"box": (955, 495, 360, 130), "text": "Task-specific inference\nmushroom | contamination", "fill": "FCEDE6"},
            {"box": (505, 690, 340, 130), "text": "SQLite + SQLAlchemy\nlocal metadata", "fill": "EEF3F8"},
            {"box": (70, 690, 330, 130), "text": "Local dataset workspace\narchives, images, exports", "fill": "EEF3F8"},
            {"box": (1370, 690, 300, 130), "text": "Candidate training + evaluation\nseparate from production", "fill": "F5F1E8"},
        ],
        "edges": [(0, 1, "reported write", True), (1, 2, "configured reads", False), (2, 3, "HTTP", False), (2, 4, "inference", False), (4, 3, "results", False), (2, 5, "dataset API", False), (5, 6, "local files", False), (6, 7, "explicit export", False), (7, 4, "candidate review", True)],
    },
    "mushroom_pipeline": {
        "title": "Mushroom Detection Pipeline",
        "subtitle": "Application post-processing; confidence scores are not calibrated probabilities",
        "nodes": [
            {"box": (70, 340, 260, 150), "text": "Validated RGB image", "fill": "EEF3F8"},
            {"box": (390, 180, 300, 150), "text": "Search views\n256 px / 512 px tiles\n25% overlap", "fill": "EAF4F4"},
            {"box": (390, 510, 300, 150), "text": "Original image\nif within tile bounds", "fill": "EAF4F4"},
            {"box": (750, 180, 330, 150), "text": "Primary detector\nconfidence input 0.20", "fill": "DCE6F1"},
            {"box": (750, 510, 330, 150), "text": "Support detector\nconfidence input 0.20", "fill": "DCE6F1"},
            {"box": (1150, 340, 300, 150), "text": "Agreement gate\nconfidence >= 0.20\nIoU >= 0.20", "fill": "FCEDE6"},
            {"box": (1490, 340, 260, 150), "text": "Average matched boxes\nthen suppress duplicates\nIoU 0.35", "fill": "F5F1E8"},
            {"box": (1150, 700, 300, 120), "text": "Scene-object filters\nand diagnostics", "fill": "F5F1E8"},
        ],
        "edges": [(0, 1, "large image", False), (0, 2, "small image", False), (1, 3, "", False), (1, 4, "", False), (2, 3, "", False), (2, 4, "", False), (3, 5, "boxes", False), (4, 5, "boxes", False), (5, 6, "accepted", False), (6, 7, "final filtering", False)],
    },
    "contamination_pipeline": {
        "title": "Separate Contamination Screening Pipeline",
        "subtitle": "A screening status is not a biological diagnosis",
        "nodes": [
            {"box": (80, 370, 280, 150), "text": "Validated RGB image", "fill": "EEF3F8"},
            {"box": (420, 370, 330, 150), "text": "One-class contamination detector\nimgsz 640", "fill": "DCE6F1"},
            {"box": (810, 370, 300, 150), "text": "Overlap post-processing\nscene objects + mushrooms", "fill": "F5F1E8"},
            {"box": (1170, 155, 300, 160), "text": "Confidence >= 0.50\nScreening detected", "fill": "FCEDE6"},
            {"box": (1170, 390, 300, 160), "text": "0.10 <= confidence < 0.50\nReview candidate", "fill": "FFF5DB"},
            {"box": (1170, 625, 300, 160), "text": "No retained candidate\nNot detected at threshold", "fill": "EAF4F4"},
            {"box": (1510, 370, 210, 160), "text": "Human review\ncontextual decision", "fill": "EAF4F4"},
        ],
        "edges": [(0, 1, "image", False), (1, 2, "boxes", False), (2, 3, "threshold", False), (2, 4, "threshold", False), (2, 5, "no boxes", False), (4, 6, "manual review", False), (3, 6, "operator review", True)],
    },
    "annotation_workflow": {
        "title": "Annotation Studio Human Review Workflow",
        "subtitle": "Empty labels remain unknown until a person explicitly confirms a negative",
        "nodes": [
            {"box": (80, 350, 280, 150), "text": "Select ZIP archive\nor upload images", "fill": "EEF3F8"},
            {"box": (420, 350, 280, 150), "text": "Inspect archive\nstructure + labels", "fill": "EAF4F4"},
            {"box": (760, 350, 280, 150), "text": "Confirm import\ncreate working copy", "fill": "DCE6F1"},
            {"box": (1100, 350, 280, 150), "text": "Review image\nedit normalized boxes", "fill": "FCEDE6"},
            {"box": (1440, 140, 280, 145), "text": "Confirm annotations\none or more valid boxes", "fill": "EAF4F4"},
            {"box": (1440, 355, 280, 145), "text": "Confirm no contamination\nzero boxes, explicit action", "fill": "EAF4F4"},
            {"box": (1440, 570, 280, 145), "text": "Uncertain / reject / skip\nretain outside export", "fill": "FFF5DB"},
            {"box": (1100, 710, 280, 130), "text": "Preview, validate,\nexplicitly export YOLO", "fill": "F5F1E8"},
        ],
        "edges": [(0, 1, "", False), (1, 2, "user confirms", False), (2, 3, "", False), (3, 4, "positive", False), (3, 5, "negative", False), (3, 6, "defer", False), (4, 7, "eligible", False), (5, 7, "eligible", False)],
    },
    "dataset_lifecycle": {
        "title": "Dataset Lifecycle and Model-Promotion Boundary",
        "subtitle": "Export, training, evaluation, and promotion are separate deliberate stages",
        "nodes": [
            {"box": (55, 380, 260, 150), "text": "Source ZIP\npreserved", "fill": "EEF3F8"},
            {"box": (365, 380, 270, 150), "text": "Inspect + import\nworking copy", "fill": "EAF4F4"},
            {"box": (685, 380, 270, 150), "text": "Manual annotate\nreview states", "fill": "FCEDE6"},
            {"box": (1005, 380, 270, 150), "text": "Structural validation\npreview eligible set", "fill": "DCE6F1"},
            {"box": (1325, 380, 280, 150), "text": "Confirmed YOLO export\nmanifest + split", "fill": "EAF4F4"},
            {"box": (1325, 690, 280, 130), "text": "Separate candidate\ntraining run", "fill": "F5F1E8"},
            {"box": (1005, 690, 270, 130), "text": "Evaluation + review\nfrozen test set", "fill": "FFF5DB"},
            {"box": (685, 690, 270, 130), "text": "Promotion decision\nexplicit / not automatic", "fill": "FCEDE6"},
        ],
        "edges": [(0, 1, "copy", False), (1, 2, "", False), (2, 3, "", False), (3, 4, "confirm export", False), (4, 5, "deliberate train", False), (5, 6, "candidate artifact", False), (6, 7, "criteria met?", False)],
    },
    "local_cloud_flow": {
        "title": "Local and Cloud Persistence Boundaries",
        "subtitle": "Configured farm reads and local annotation records are separate data paths",
        "nodes": [
            {"box": (80, 220, 360, 160), "text": "Reported device setup\nESP32-CAM + DHT22", "fill": "EEF3F8", "dashed": True},
            {"box": (650, 220, 360, 160), "text": "Supabase farm records\nconfigured read paths", "fill": "EAF4F4"},
            {"box": (1220, 220, 360, 160), "text": "Browser dashboard\nobservations + readings", "fill": "DCE6F1"},
            {"box": (250, 650, 400, 160), "text": "Local dataset workspace\narchives + annotation files", "fill": "EEF3F8"},
            {"box": (900, 650, 400, 160), "text": "SQLite + SQLAlchemy\nlocal metadata + review history", "fill": "DCE6F1"},
        ],
        "edges": [(0, 1, "reported write", True), (1, 2, "configured reads", False), (3, 4, "local persistence", False)],
    },
    "data_flow": {
        "title": "MycoField Data-Flow Boundaries",
        "subtitle": "Farm observations and local training data remain distinct paths",
        "nodes": [
            {"box": (80, 120, 330, 150), "text": "Reported device setup\nESP32-CAM + DHT22", "fill": "EEF3F8", "dashed": True},
            {"box": (500, 120, 330, 150), "text": "Supabase farm records\nconfigured read paths", "fill": "EAF4F4"},
            {"box": (920, 120, 330, 150), "text": "Dashboard display\nobservations + readings", "fill": "DCE6F1"},
            {"box": (80, 440, 330, 150), "text": "Uploaded still image\nuser-selected", "fill": "EEF3F8"},
            {"box": (500, 440, 330, 150), "text": "Task-specific inference\nboxes + status", "fill": "FCEDE6"},
            {"box": (920, 440, 330, 150), "text": "Browser review\nannotated preview", "fill": "EAF4F4"},
            {"box": (80, 740, 330, 150), "text": "Source ZIP + local images\nannotation workspace", "fill": "EEF3F8"},
            {"box": (500, 740, 330, 150), "text": "SQLite metadata\nlabels + history", "fill": "DCE6F1"},
            {"box": (920, 740, 330, 150), "text": "Reviewed export\ncandidate training", "fill": "F5F1E8"},
        ],
        "edges": [(0, 1, "external write", True), (1, 2, "read", False), (3, 4, "upload", False), (4, 5, "result", False), (6, 7, "local review", False), (7, 8, "explicit export", False)],
    },
    "component": {
        "title": "Component View of the Verified Application",
        "subtitle": "The external farm writer is outside the checked-in repository",
        "nodes": [
            {"box": (80, 140, 330, 145), "text": "Browser UI\nDashboard + Annotation Studio", "fill": "EAF4F4"},
            {"box": (500, 140, 330, 145), "text": "FastAPI routers\nDashboard + Dataset APIs", "fill": "DCE6F1"},
            {"box": (920, 140, 330, 145), "text": "Image validation\nMIME / bytes / pixels / decode", "fill": "EEF3F8"},
            {"box": (1340, 140, 330, 145), "text": "Inference helpers\nmushroom + contamination", "fill": "FCEDE6"},
            {"box": (500, 470, 330, 145), "text": "SQLAlchemy models\nDataset + annotation records", "fill": "DCE6F1"},
            {"box": (920, 470, 330, 145), "text": "SQLite + local files\narchives / images / exports", "fill": "EEF3F8"},
            {"box": (1340, 470, 330, 145), "text": "Checkpoint paths\nproduction and candidates", "fill": "F5F1E8"},
            {"box": (80, 780, 330, 120), "text": "Supabase REST reads\nconfigured farm records", "fill": "EAF4F4"},
            {"box": (500, 780, 330, 120), "text": "Reported device writer\nnot in repository", "fill": "FFF5DB", "dashed": True},
        ],
        "edges": [(0, 1, "HTTP", False), (1, 2, "upload", False), (2, 3, "validated image", False), (1, 4, "dataset routes", False), (4, 5, "ORM/files", False), (3, 6, "loads", False), (0, 7, "dashboard request", False), (8, 7, "reported writes", True)],
    },
    "inference_flow": {
        "title": "Still-Image Analysis Activity",
        "subtitle": "Invalid input and unavailable model paths return explicit errors",
        "nodes": [
            {"box": (80, 360, 280, 160), "text": "User selects image", "fill": "EEF3F8"},
            {"box": (410, 360, 300, 160), "text": "Validate MIME,\ncontent, size, pixels", "fill": "EAF4F4"},
            {"box": (760, 360, 300, 160), "text": "Decode RGB\nselect task path", "fill": "DCE6F1"},
            {"box": (1110, 130, 300, 160), "text": "Mushroom path\nprimary + support", "fill": "FCEDE6"},
            {"box": (1110, 580, 300, 160), "text": "Contamination path\nseparate checkpoint", "fill": "FFF5DB"},
            {"box": (1460, 360, 250, 160), "text": "Filter + format\nstructured response", "fill": "EAF4F4"},
        ],
        "edges": [(0, 1, "", False), (1, 2, "valid", False), (2, 3, "mushroom", False), (2, 4, "contamination", False), (3, 5, "result", False), (4, 5, "result", False)],
    },
    "annotation_flow": {
        "title": "Annotation, Review, and Export Activity",
        "subtitle": "Only explicit confirmed states are eligible for the reviewed export",
        "nodes": [
            {"box": (70, 360, 250, 155), "text": "Inspect ZIP", "fill": "EEF3F8"},
            {"box": (370, 360, 250, 155), "text": "Confirm import", "fill": "EAF4F4"},
            {"box": (670, 360, 250, 155), "text": "Draw/edit boxes\nselect class", "fill": "DCE6F1"},
            {"box": (970, 130, 300, 155), "text": "Confirm positive\nvalid box required", "fill": "EAF4F4"},
            {"box": (970, 355, 300, 155), "text": "Confirm negative\nzero boxes required", "fill": "EAF4F4"},
            {"box": (970, 580, 300, 155), "text": "Uncertain / skipped\nexcluded", "fill": "FFF5DB"},
            {"box": (1320, 360, 330, 155), "text": "Validate + preview\nclass / bounds / split", "fill": "F5F1E8"},
            {"box": (1320, 690, 330, 130), "text": "Explicit YOLO export\ntraining remains separate", "fill": "FCEDE6"},
        ],
        "edges": [(0, 1, "inspect first", False), (1, 2, "", False), (2, 3, "positive", False), (2, 4, "negative", False), (2, 5, "defer", False), (3, 6, "", False), (4, 6, "", False), (6, 7, "confirm", False)],
    },
    "use_case": {
        "title": "UML Use-Case View",
        "subtitle": "Functional actors only; no role-based access-control claim",
        "nodes": [
            {"box": (80, 180, 260, 140), "text": "Farm operator", "fill": "EEF3F8"},
            {"box": (80, 400, 260, 140), "text": "Annotator", "fill": "EEF3F8"},
            {"box": (80, 650, 260, 140), "text": "Dataset maintainer", "fill": "EEF3F8"},
            {"box": (500, 110, 330, 120), "text": "View dashboard records", "fill": "EAF4F4", "shape": "ellipse"},
            {"box": (500, 270, 330, 120), "text": "Submit image + review screening", "fill": "EAF4F4", "shape": "ellipse"},
            {"box": (500, 440, 330, 120), "text": "Draw/edit box + assign class", "fill": "FCEDE6", "shape": "ellipse"},
            {"box": (500, 600, 330, 120), "text": "Record review state + history", "fill": "FCEDE6", "shape": "ellipse"},
            {"box": (500, 760, 330, 120), "text": "Validate + export reviewed data", "fill": "F5F1E8", "shape": "ellipse"},
            {"box": (1040, 340, 430, 230), "text": "MycoField application boundary\nDashboard + FastAPI + Dataset Manager", "fill": "DCE6F1"},
        ],
        "edges": [(0, 3, "", False), (0, 4, "", False), (1, 5, "", False), (1, 6, "", False), (2, 7, "", False)],
    },
    "inference_sequence": {
        "title": "Sequence: Still-Image Inference",
        "subtitle": "Representative backend sequence; cloud/device paths are not included",
        "actors": ["Browser", "FastAPI route", "Image reader", "Detector helper", "Post-process"],
        "messages": [
            (0, 1, "POST image"),
            (1, 2, "validate + decode"),
            (2, 1, "RGB image"),
            (1, 3, "invoke task model"),
            (3, 4, "candidate boxes"),
            (4, 1, "filtered result"),
            (1, 0, "JSON + preview"),
        ],
    },
    "annotation_sequence": {
        "title": "Sequence: Annotation Save and Export",
        "subtitle": "Local dataset manager; export is separate from training",
        "actors": ["Browser", "Dataset API", "SQLite", "Local files"],
        "messages": [
            (0, 1, "request image + labels"),
            (1, 2, "load dataset records"),
            (1, 3, "read image"),
            (3, 0, "image bytes"),
            (0, 1, "save boxes + status"),
            (1, 1, "validate coordinates/classes"),
            (1, 2, "store revision + review event"),
            (0, 1, "preview / confirm export"),
            (1, 2, "read eligible records"),
            (1, 3, "write YOLO archive"),
        ],
    },
    "data_model": {
        "title": "Local Dataset-Manager Data Model",
        "subtitle": "Simplified from checked-in SQLAlchemy entities; Supabase is not represented",
        "nodes": [
            {"box": (80, 150, 360, 200), "text": "Dataset\nid, name, version\nsource archive, type\nstatus, metadata", "fill": "DCE6F1"},
            {"box": (560, 150, 360, 200), "text": "DatasetImage\nid, dataset_id\npath, dimensions\nsplit, review status", "fill": "EAF4F4"},
            {"box": (1050, 150, 360, 200), "text": "DatasetClass\ndataset_id, class_id\nname, display name\nclass metadata", "fill": "F5F1E8"},
            {"box": (80, 520, 360, 200), "text": "AnnotationProvenance\nannotation_id\nsource, confidence\nverified", "fill": "FFF5DB"},
            {"box": (560, 520, 360, 200), "text": "ImageAnnotation\nimage_id, class_id\nnormalized x/y/w/h\ncoordinate scale", "fill": "FCEDE6"},
            {"box": (1050, 520, 360, 200), "text": "AnnotationRevision\nimage_id, revision number\nprior annotation snapshot\ntimestamp", "fill": "EAF4F4"},
            {"box": (1430, 520, 330, 200), "text": "AnnotationReviewEvent\nimage_id, prior/current state\nreviewer, notes\ntimestamp", "fill": "EAF4F4"},
            {"box": (560, 820, 360, 130), "text": "DatasetInspection\nsource archive + report\noptional imported dataset", "fill": "EEF3F8"},
        ],
        "edges": [(0, 1, "1 : many", False), (0, 2, "1 : many", False), (1, 4, "1 : many", False), (4, 3, "1 : 1 provenance", False), (1, 5, "1 : many", False), (1, 6, "1 : many", False), (0, 7, "import link", True)],
    },
}


def draw_arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], label: str = "", dashed: bool = False) -> None:
    color = "#526678"
    if dashed:
        draw_dashed_line(draw, start, end, color, 4)
    else:
        draw.line((start[0], start[1], end[0], end[1]), fill=color, width=4)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    length = 17
    left = (end[0] - length * math.cos(angle - math.pi / 6), end[1] - length * math.sin(angle - math.pi / 6))
    right = (end[0] - length * math.cos(angle + math.pi / 6), end[1] - length * math.sin(angle + math.pi / 6))
    draw.polygon((end, left, right), fill=color)
    if label:
        font = load_font(22)
        midpoint = ((start[0] + end[0]) // 2, (start[1] + end[1]) // 2 - 24)
        draw.text(midpoint, label, font=font, fill="#34495E", anchor="mm")


def render_regular_diagram(key: str, spec: dict[str, Any], destination: Path) -> None:
    width, height = 1800, 1000
    image = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(image)
    title_font = load_font(38, True)
    subtitle_font = load_font(22)
    draw.text((width // 2, 50), spec["title"], font=title_font, fill=f"#{BLUE}", anchor="mm")
    draw.text((width // 2, 100), spec["subtitle"], font=subtitle_font, fill=f"#{MUTED}", anchor="mm")
    positions: list[tuple[int, int, int, int]] = []
    for node in spec["nodes"]:
        x, y, w, h = node["box"]
        positions.append((x, y, w, h))
    for first, second, label, dashed in spec["edges"]:
        start, end = edge_points(positions[first], positions[second])
        draw_arrow(draw, start, end, label, dashed)
    body_font = load_font(25)
    for node, (x, y, w, h) in zip(spec["nodes"], positions):
        outline = f"#{BLUE}"
        box = (x, y, x + w, y + h)
        if node.get("dashed"):
            draw_dashed_line(draw, (x, y), (x + w, y), outline, 3)
            draw_dashed_line(draw, (x, y + h), (x + w, y + h), outline, 3)
            draw_dashed_line(draw, (x, y), (x, y + h), outline, 3)
            draw_dashed_line(draw, (x + w, y), (x + w, y + h), outline, 3)
        elif node.get("shape") == "ellipse":
            draw.ellipse(box, fill=f"#{node['fill']}", outline=outline, width=4)
        else:
            draw.rounded_rectangle(box, radius=18, fill=f"#{node['fill']}", outline=outline, width=4)
        lines = wrap_text(draw, node["text"], body_font, w - 32)
        line_h = 34
        start_y = y + (h - line_h * len(lines)) // 2
        for line_index, line in enumerate(lines):
            draw.text((x + w // 2, start_y + line_index * line_h), line, font=body_font, fill=f"#{INK}", anchor="mm")
    image.save(destination, format="PNG", optimize=True)


def render_sequence_diagram(spec: dict[str, Any], destination: Path) -> None:
    width, height = 1800, 1000
    image = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(image)
    draw.text((width // 2, 50), spec["title"], font=load_font(38, True), fill=f"#{BLUE}", anchor="mm")
    draw.text((width // 2, 100), spec["subtitle"], font=load_font(22), fill=f"#{MUTED}", anchor="mm")
    actors = spec["actors"]
    left, span = 150, 1500
    step = span // len(actors)
    actor_positions = []
    for i, name in enumerate(actors):
        x = left + i * step
        actor_positions.append(x)
        draw.rounded_rectangle((x - 115, 155, x + 115, 245), radius=14, fill="#DCE6F1", outline=f"#{BLUE}", width=4)
        draw.text((x, 200), name, font=load_font(22, True), fill=f"#{INK}", anchor="mm")
        draw_dashed_line(draw, (x, 245), (x, 900), "#9AA8B5", 2)
    messages = spec["messages"]
    available_height = 570
    row_step = available_height // max(len(messages), 1)
    for row, (source, target, label) in enumerate(messages):
        y = 305 + row * row_step
        x1 = actor_positions[source]
        x2 = actor_positions[target]
        direction = 1 if x2 >= x1 else -1
        draw_arrow(draw, (x1 + direction * 12, y), (x2 - direction * 12, y), label)
    image.save(destination, format="PNG", optimize=True)


def create_diagram_assets() -> dict[str, Path]:
    GENERATED_ASSETS.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for key, spec in DIAGRAMS.items():
        path = GENERATED_ASSETS / f"{key}.png"
        if "messages" in spec:
            render_sequence_diagram(spec, path)
        else:
            render_regular_diagram(key, spec, path)
        paths[key] = path
    screenshot_map = {
        "screenshot_import": "p21_01_Image82.jpg",
        "screenshot_annotation": "p21_02_Image83.jpg",
        "screenshot_library": "p22_02_Image87.jpg",
        "screenshot_screening": "p24_01_Image94.jpg",
    }
    for key, filename in screenshot_map.items():
        source = SOURCE_IMAGES / filename
        if not source.is_file():
            raise FileNotFoundError(f"Required Review 2 screenshot is missing: {source}")
        paths[key] = source
    return paths


FIGURE_ITEMS: list[tuple[str, str]] = []
TABLE_ITEMS: list[tuple[str, str]] = []
FIGURE_COUNTS: dict[int, int] = {}
TABLE_COUNTS: dict[int, int] = {}
FIGURE_PATHS: dict[str, Path] = {}
FIGURE_PLANS: dict[tuple[int, str], tuple[str, str]] = {}
TABLE_PLANS: dict[tuple[int | str, str], tuple[str, str]] = {}


def add_caption(document: Document, kind: str, number: str, title: str, bookmark: str) -> None:
    p = document.add_paragraph(style="Caption")
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.keep_with_next = kind == "Table"
    text = f"{kind} {number}. {title}"
    run = p.add_run(text)
    set_run_font(run, size=9, bold=True, color=MID_BLUE)
    add_bookmark(p, bookmark)
    entry = f"{kind} {number}. {title}"
    if kind == "Figure":
        FIGURE_ITEMS.append((entry, bookmark))
    else:
        TABLE_ITEMS.append((entry, bookmark))


def next_number(kind: str, chapter_number: int) -> tuple[str, int]:
    counter = FIGURE_COUNTS if kind == "Figure" else TABLE_COUNTS
    count = counter.get(chapter_number, 0) + 1
    counter[chapter_number] = count
    return f"{chapter_number}.{count}", count


def add_figure(document: Document, key: str, chapter_number: int) -> None:
    path = FIGURE_PATHS[key]
    if path.suffix.lower() in {".jpg", ".jpeg", ".png"}:
        image = Image.open(path)
        ratio = image.height / image.width
        width = CONTENT_WIDTH - 0.15
        if ratio > 1.15:
            width = min(width, 5.5)
    else:
        width = CONTENT_WIDTH - 0.12
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_together = True
    p.add_run().add_picture(str(path), width=Inches(width))
    number, bookmark = FIGURE_PLANS[(chapter_number, key)]
    title = FIGURES[key]
    add_caption(document, "Figure", number, title, bookmark)
    if key.startswith("screenshot_"):
        note = document.add_paragraph("Source: supplied Review 2 report; reproduced without recreating application content.")
        note.paragraph_format.first_line_indent = Inches(0)
        note.paragraph_format.space_after = Pt(7)
        for run in note.runs:
            set_run_font(run, size=8, color=MUTED)


def add_table(document: Document, key: str, chapter_number: int | str) -> None:
    spec = TABLES_ALL[key]
    number, bookmark = TABLE_PLANS[(chapter_number, key)]
    add_caption(document, "Table", number, spec["title"], bookmark)
    headers = spec["headers"]
    rows = spec["rows"]
    table = document.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.style = "Table Grid"
    header_row = table.rows[0]
    set_repeat_table_header(header_row)
    for cell, value in zip(header_row.cells, headers):
        cell.text = ""
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(cell, BLUE)
        set_cell_margins(cell)
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Inches(0)
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(str(value))
        set_run_font(run, size=8.5, bold=True, color="FFFFFF")
        set_cell_border(
            cell,
            top={"val": "single", "sz": "4", "color": "FFFFFF"},
            bottom={"val": "single", "sz": "4", "color": "FFFFFF"},
            left={"val": "single", "sz": "4", "color": "FFFFFF"},
            right={"val": "single", "sz": "4", "color": "FFFFFF"},
        )
    weight_values = []
    for column, header in enumerate(headers):
        maximum = len(str(header))
        for row in rows:
            if column < len(row):
                maximum = max(maximum, len(str(row[column])))
        weight_values.append(min(36, max(8, maximum)))
    total_weight = sum(weight_values)
    widths = [CONTENT_WIDTH * weight / total_weight for weight in weight_values]
    for row_index, row_data in enumerate(rows):
        cells = table.add_row().cells
        set_row_no_split(table.rows[-1])
        for column, (cell, value) in enumerate(zip(cells, row_data)):
            cell.text = ""
            cell.width = Inches(widths[column])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)
            if row_index % 2 == 1:
                set_cell_shading(cell, "F3F6F9")
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            paragraph.paragraph_format.first_line_indent = Inches(0)
            paragraph.paragraph_format.line_spacing = 1.0
            paragraph.paragraph_format.space_after = Pt(0)
            run = paragraph.add_run(str(value))
            set_run_font(run, size=8.2, color=INK)
            set_cell_border(
                cell,
                top={"val": "single", "sz": "4", "color": "B7C4D0"},
                bottom={"val": "single", "sz": "4", "color": "B7C4D0"},
                left={"val": "single", "sz": "4", "color": "B7C4D0"},
                right={"val": "single", "sz": "4", "color": "B7C4D0"},
            )
        for cell, width in zip(cells, widths):
            cell.width = Inches(width)
    for cell, width in zip(header_row.cells, widths):
        cell.width = Inches(width)
    if "note" in spec:
        note = document.add_paragraph()
        note.paragraph_format.first_line_indent = Inches(0)
        note.paragraph_format.space_before = Pt(3)
        note.paragraph_format.space_after = Pt(8)
        note.paragraph_format.line_spacing = 1.0
        run = note.add_run("Note. " + spec["note"])
        set_run_font(run, size=8, color=MUTED)


def add_chapter_heading(document: Document, number: int, title: str) -> None:
    p = document.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(20)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(f"CHAPTER {number}\n{title}")
    set_run_font(run, size=14, bold=True, color=BLUE)


def plan_captions() -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    figure_items: list[tuple[str, str]] = []
    table_items: list[tuple[str, str]] = []
    figure_counts: dict[int, int] = {}
    table_counts: dict[int, int] = {}
    for chapter in CHAPTERS:
        chapter_number = chapter["number"]
        for section in chapter["sections"]:
            for block_type, value in section["blocks"]:
                if block_type == "figure":
                    figure_counts[chapter_number] = figure_counts.get(chapter_number, 0) + 1
                    sequence = figure_counts[chapter_number]
                    number = f"{chapter_number}.{sequence}"
                    bookmark = f"MycoFigure_{chapter_number}_{sequence}"
                    plan_key = (chapter_number, value)
                    if plan_key in FIGURE_PLANS:
                        raise ValueError(f"Figure key {value!r} appears more than once in chapter {chapter_number}.")
                    FIGURE_PLANS[plan_key] = (number, bookmark)
                    figure_items.append((f"Figure {number}. {FIGURES[value]}", bookmark))
                elif block_type == "table":
                    table_counts[chapter_number] = table_counts.get(chapter_number, 0) + 1
                    sequence = table_counts[chapter_number]
                    number = f"{chapter_number}.{sequence}"
                    bookmark = f"MycoTable_{chapter_number}_{sequence}"
                    TABLE_PLANS[(chapter_number, value)] = (number, bookmark)
                    table_items.append((f"Table {number}. {TABLES_ALL[value]['title']}", bookmark))
    appendix_counts: dict[str, int] = {}
    for appendix_index, appendix in enumerate(APPENDICES):
        key = appendix.get("table")
        if not key:
            continue
        letter = chr(ord("A") + appendix_index)
        appendix_counts[letter] = appendix_counts.get(letter, 0) + 1
        number = f"{letter}.{appendix_counts[letter]}"
        bookmark = f"MycoTable_{letter}_{appendix_counts[letter]}"
        TABLE_PLANS[(letter, key)] = (number, bookmark)
        table_items.append((f"Table {number}. {TABLES_ALL[key]['title']}", bookmark))
    return figure_items, table_items


def add_preliminary_heading(document: Document, title: str) -> None:
    p = document.add_paragraph(title.upper(), style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(18)


def add_centered(document: Document, text: str, size: float = 12, bold: bool = False, color: str = "000000", before: float = 0, after: float = 8) -> None:
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.05
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color)


def add_title_page(document: Document, logo_path: Path, duplicate: bool = False) -> None:
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(7)
    p.paragraph_format.space_after = Pt(18)
    p.paragraph_format.first_line_indent = Inches(0)
    p.add_run().add_picture(str(logo_path), width=Inches(2.45))
    add_centered(document, "MycoField: An AI-Based Mushroom Monitoring and\nContamination Screening System with Annotation Studio", size=17, bold=True, color=BLUE, after=13)
    add_centered(document, "PAAML698 - Dissertation-I", size=14, bold=True, after=18)
    add_centered(document, "Submitted in partial fulfillment of the requirements for the degree of", size=11.5, after=6)
    add_centered(document, "Master of Science in Artificial Intelligence and Machine Learning", size=13, bold=True, after=6)
    add_centered(document, "in", size=11, after=5)
    add_centered(document, "Department of Computer Applications", size=12, bold=True, after=14)
    add_centered(document, "by", size=11, after=5)
    add_centered(document, "GUNACHANDAR D - 25MAG0028", size=13, bold=True, after=17)
    add_centered(document, "Under the guidance of", size=11.5, after=5)
    add_centered(document, "Dr. Gitanjali J\nProfessor Grade 1", size=12.5, bold=True, after=12)
    add_centered(document, "School of Computer Science Engineering and Information Systems\nVellore Institute of Technology, Vellore", size=11.5, bold=True, after=18)
    add_centered(document, "Submission date: ____________________", size=10.5, after=0)


def add_declaration(document: Document) -> None:
    add_preliminary_heading(document, "Declaration")
    add_body_paragraph(
        document,
        "I hereby declare that the dissertation entitled “MycoField: An AI-Based Mushroom Monitoring and Contamination Screening System with Annotation Studio,” submitted by me, Gunachandar D (Registration No. 25MAG0028), for the award of the degree of Master of Science in Artificial Intelligence and Machine Learning in the Department of Computer Applications, School of Computer Science Engineering and Information Systems, Vellore Institute of Technology, Vellore, is a record of work carried out by me under the guidance of Dr. Gitanjali J, Professor Grade 1."
    )
    add_body_paragraph(
        document,
        "I further declare that the work reported in this dissertation has not been submitted, either in part or in full, for the award of any other degree or diploma at this or any other institution. All reported implementation details and experimental results are presented with their supporting evidence and stated limitations."
    )
    document.add_paragraph("\n\n")
    add_body_paragraph(document, "Place: Vellore")
    add_body_paragraph(document, "Date: ____________________")
    add_centered(document, "Signature of the Candidate", size=10.5, before=30, after=0)


def add_certificate(document: Document) -> None:
    add_preliminary_heading(document, "Certificate")
    add_body_paragraph(
        document,
        "This is to certify that the dissertation entitled “MycoField: An AI-Based Mushroom Monitoring and Contamination Screening System with Annotation Studio,” submitted by Gunachandar D (Registration No. 25MAG0028), School of Computer Science Engineering and Information Systems, Vellore Institute of Technology, Vellore, in partial fulfillment of the requirements for the degree of Master of Science in Artificial Intelligence and Machine Learning in the Department of Computer Applications, is submitted for review and certification by the undersigned guide."
    )
    add_body_paragraph(
        document,
        "The contents, project evidence, and final submission details are to be verified by the guide before this certificate is signed. This page is intentionally left unsigned and undated pending institutional authorization."
    )
    document.add_paragraph("\n\n")
    add_body_paragraph(document, "Place: Vellore")
    add_body_paragraph(document, "Date: ____________________")
    add_centered(document, "Signature of the VIT-SCORE Guide", size=10.5, before=35, after=0)
    add_centered(document, "Dr. Gitanjali J  |  Professor Grade 1", size=10, before=7, after=24)
    p = document.add_paragraph()
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.space_before = Pt(20)
    p.paragraph_format.space_after = Pt(40)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Internal Examiner 1                         Internal Examiner 2")
    set_run_font(run, size=10)
    add_centered(document, "Head of the Department\nDepartment of Computer Applications", size=10.5, before=10, after=0)


def add_acknowledgement(document: Document) -> None:
    add_preliminary_heading(document, "Acknowledgement")
    add_body_paragraph(
        document,
        "I express my sincere gratitude to my dissertation guide, Dr. Gitanjali J, Professor Grade 1, for her guidance and academic support during this work. Her direction helped me examine the project not only as a software implementation but also as an evidence-based research exercise in which limitations and unresolved questions must be stated clearly."
    )
    add_body_paragraph(
        document,
        "I thank the Department of Computer Applications and the School of Computer Science Engineering and Information Systems at Vellore Institute of Technology for providing the academic environment in which this dissertation was developed. I am also grateful to the project collaborators who contributed to the MycoField proof of concept and to those who supported the reported farm setup."
    )
    add_body_paragraph(
        document,
        "Finally, I thank my family and friends for their encouragement throughout my studies. Any remaining errors or omissions in this dissertation are my responsibility."
    )
    document.add_paragraph("\n")
    add_body_paragraph(document, "Place: Vellore")
    add_body_paragraph(document, "Date: ____________________")
    add_centered(document, "GUNACHANDAR D", size=11, bold=True, before=14, after=0)


def add_executive_summary(document: Document) -> None:
    add_preliminary_heading(document, "Executive Summary")
    summary = [
        "MycoField is a computer-vision proof of concept for mushroom-farm image monitoring, separate contamination-region screening, and manual preparation of object-detection data. The browser dashboard communicates with FastAPI services that validate and analyze uploaded images. Mushroom localization and contamination screening use distinct model paths and produce task-specific detections and thresholded statuses. The project team reports an ESP32-CAM and DHT22 farm setup with records stored in Supabase; device firmware and the device-side cloud writer are not included in the repository reviewed for this dissertation.",
        "A major contribution is Annotation Studio, a local human-in-the-loop dataset workspace. It supports ZIP inspection before import, image browsing, manual box creation and correction, class assignment, explicit review states, annotation revisions, review history, structural validation, dataset preview, and reviewed YOLO export. An empty label is not treated as a confirmed negative. Export and candidate training are separate actions, and neither automatically changes a production checkpoint.",
        "The recorded mushroom comparison evaluated a 555-image candidate dataset with 8,243 boxes and an 84-image test split. The candidate achieved test precision 0.8023, recall 0.6441, mAP@50 0.7496, and mAP@50-95 0.4147; the read-only production baseline recorded 0.7966, 0.7404, 0.8104, and 0.4776 respectively. Because candidate recall and mAP declined, it was not selected. The production checkpoint's historical training overlap is not measured.",
        "The clean contamination candidate contains 742 labeled images and 786 boxes, split 520/111/111. Its test metrics were precision 0.8867, recall 0.8270, F1 0.8558, mAP@50 0.8771, and mAP@50-95 0.6590. These values are source-annotation-relative: 107 of 111 test images overlap the older production checkpoint's training split, there are no confirmed negatives, semantic annotation quality is not established, and independent farm accuracy is not measured. The candidate was not promoted.",
        "The backend test suite completed with 103 passing tests and one non-failing Pydantic deprecation warning. These tests do not certify the external hardware/cloud writer, sensor calibration, live-camera availability, or farm generalization. Fixed CCTV capture, Day 1-Day 14 bag tracking, growth trajectories, maturity estimation, and harvest readiness remain future work. The dissertation concludes that the software proof of concept and manual annotation workflow are implemented, while independent field validation and semantic label review remain necessary."
    ]
    for paragraph in summary:
        add_body_paragraph(document, paragraph)
    p = document.add_paragraph()
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.space_before = Pt(6)
    run = p.add_run("Keywords: ")
    set_run_font(run, size=10, bold=True)
    run = p.add_run("Mushroom detection; contamination screening; YOLO; Annotation Studio; dataset validation; FastAPI; human review.")
    set_run_font(run, size=10)


def add_unlabelled_table(document: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = document.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.style = "Table Grid"
    widths = [CONTENT_WIDTH / len(headers)] * len(headers)
    for cell, value, width in zip(table.rows[0].cells, headers, widths):
        cell.text = ""
        cell.width = Inches(width)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(cell, BLUE)
        set_cell_margins(cell)
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Inches(0)
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(value)
        set_run_font(run, size=9, bold=True, color="FFFFFF")
    set_repeat_table_header(table.rows[0])
    for row_index, row in enumerate(rows):
        cells = table.add_row().cells
        set_row_no_split(table.rows[-1])
        for cell, value, width in zip(cells, row, widths):
            cell.text = ""
            cell.width = Inches(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)
            if row_index % 2:
                set_cell_shading(cell, "F3F6F9")
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.first_line_indent = Inches(0)
            paragraph.paragraph_format.line_spacing = 1.0
            paragraph.paragraph_format.space_after = Pt(0)
            run = paragraph.add_run(value)
            set_run_font(run, size=9.5)


def render_blocks(document: Document, blocks: list[tuple[str, Any]], chapter_number: int) -> None:
    for block_type, value in blocks:
        if block_type == "p":
            add_body_paragraph(document, value)
        elif block_type == "list":
            for item in value:
                add_bullet(document, item)
        elif block_type == "table":
            add_table(document, value, chapter_number)
        elif block_type == "figure":
            add_figure(document, value, chapter_number)
        elif block_type == "code":
            add_code_block(document, value)
        else:
            raise ValueError(f"Unsupported dissertation content block: {block_type}")


def add_references_chapter(document: Document) -> None:
    document.add_page_break()
    add_chapter_heading(document, 9, "REFERENCES")
    add_body_paragraph(
        document,
        "The bibliography uses a consistent numbered style. Journal and conference metadata were checked against publisher-indexed DOI records, Crossref/OpenAlex metadata, or the arXiv record. Framework documentation is identified as technical documentation rather than scholarly research."
    )
    for reference in REFERENCES:
        p = document.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(8)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(reference)
        set_run_font(run, size=10.5)


def add_appendices(document: Document) -> None:
    document.add_page_break()
    p = document.add_paragraph("APPENDICES", style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(18)
    add_bookmark(p, "APPENDICES_START")
    for appendix_index, appendix in enumerate(APPENDICES):
        p = document.add_paragraph(appendix["title"], style="Heading 2")
        p.paragraph_format.first_line_indent = Inches(0)
        for paragraph in appendix["paragraphs"]:
            add_body_paragraph(document, paragraph)
        key = appendix.get("table")
        if key:
            letter = chr(ord("A") + appendix_index)
            add_table(document, key, letter)
        if appendix_index < len(APPENDICES) - 1:
            document.add_page_break()


def build_document() -> Path:
    global FIGURE_PATHS
    FIGURE_ITEMS.clear()
    TABLE_ITEMS.clear()
    FIGURE_COUNTS.clear()
    TABLE_COUNTS.clear()
    FIGURE_PLANS.clear()
    TABLE_PLANS.clear()
    figure_items, table_items = plan_captions()
    FIGURE_PATHS = create_diagram_assets()

    logo_path = SOURCE_IMAGES / "p01_01_Image16.jpg"
    if not logo_path.is_file():
        raise FileNotFoundError(f"The supplied Review 2 logo image is missing: {logo_path}")
    document = Document()
    configure_styles(document)
    document.core_properties.title = "MycoField: An AI-Based Mushroom Monitoring and Contamination Screening System with Annotation Studio"
    document.core_properties.subject = "MSc Artificial Intelligence and Machine Learning dissertation"
    document.core_properties.author = "Gunachandar D"
    document.core_properties.keywords = "MycoField, mushroom detection, contamination screening, Annotation Studio"
    document.core_properties.comments = "New dissertation drafted from Review 2 evidence and verified repository sources."

    cover_section = document.sections[0]
    apply_section_geometry(cover_section)
    configure_footer(cover_section, visible=False)
    add_title_page(document, logo_path)

    title_section = document.add_section(WD_SECTION.NEW_PAGE)
    apply_section_geometry(title_section)
    set_page_numbering(title_section, "lowerRoman", 2)
    configure_footer(title_section, visible=True)
    add_title_page(document, logo_path, duplicate=True)

    preliminary_section = document.add_section(WD_SECTION.NEW_PAGE)
    apply_section_geometry(preliminary_section)
    set_page_numbering(preliminary_section, "lowerRoman", 3)
    configure_footer(preliminary_section, visible=True)

    add_declaration(document)
    document.add_page_break()
    add_certificate(document)
    document.add_page_break()
    add_acknowledgement(document)
    document.add_page_break()
    add_executive_summary(document)
    document.add_page_break()

    add_preliminary_heading(document, "Table of Contents")
    add_toc_field(document)
    document.add_page_break()
    add_list_pages(document, "List of Figures", figure_items)
    document.add_page_break()
    add_list_pages(document, "List of Tables", table_items)
    document.add_page_break()
    add_preliminary_heading(document, "List of Abbreviations and Symbols")
    add_unlabelled_table(document, ["Abbreviation", "Meaning"], [[a, b] for a, b in ABBREVIATIONS])

    main_section = document.add_section(WD_SECTION.NEW_PAGE)
    apply_section_geometry(main_section)
    set_page_numbering(main_section, "decimal", 1)
    configure_footer(main_section, visible=True)

    first_chapter = True
    for chapter_index, chapter in enumerate(CHAPTERS):
        if chapter_index:
            document.add_page_break()
        add_chapter_heading(document, chapter["number"], chapter["title"])
        if first_chapter:
            add_bookmark(document.paragraphs[-1], "MAIN_CONTENT_START")
            first_chapter = False
        for section in chapter["sections"]:
            p = document.add_paragraph(section["title"], style="Heading 2")
            p.paragraph_format.keep_with_next = True
            render_blocks(document, section["blocks"], chapter["number"])

    add_references_chapter(document)
    add_appendices(document)

    settings = document.settings._element
    update_fields = settings.find(qn("w:updateFields"))
    if update_fields is None:
        update_fields = OxmlElement("w:updateFields")
        settings.append(update_fields)
    update_fields.set(qn("w:val"), "true")

    document.save(OUTPUT_DOCX)
    return OUTPUT_DOCX


def update_fields_and_export() -> None:
    import win32com.client

    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    document = None
    try:
        document = word.Documents.Open(str(OUTPUT_DOCX.resolve()), ReadOnly=False, AddToRecentFiles=False)
        document.Repaginate()
        document.Fields.Update()
        for table_of_contents in document.TablesOfContents:
            table_of_contents.Update()
        document.Fields.Update()
        document.Repaginate()
        document.Save()
        document.ExportAsFixedFormat(str(OUTPUT_PDF.resolve()), 17)
    finally:
        if document is not None:
            document.Close(SaveChanges=True)
        word.Quit()


def audit_pdf() -> dict[str, Any]:
    import pymupdf

    pdf = pymupdf.open(OUTPUT_PDF)
    page_texts = [page.get_text("text") for page in pdf]
    total_pages = len(page_texts)
    chapter_start = next(
        (index for index, text in enumerate(page_texts) if "Mushroom production is a managed biological process" in text),
        None,
    )
    appendix_start = next(
        (
            index
            for index, text in enumerate(page_texts)
            if chapter_start is not None
            and index >= chapter_start
            and re.search(r"(?m)^APPENDICES\s*$", text)
        ),
        None,
    )
    if chapter_start is None or appendix_start is None:
        raise RuntimeError("Could not locate the main-content or appendix boundary in the exported PDF.")
    main_pages = appendix_start - chapter_start
    normalized_pdf_text = re.sub(r"\s+", " ", " ".join(page_texts))
    missing_headings = [
        chapter["title"]
        for chapter in CHAPTERS
        if chapter["title"] not in normalized_pdf_text
    ]
    field_errors = [
        index + 1
        for index, text in enumerate(page_texts)
        if any(error in text for error in ("Error! Bookmark not defined.", "Error! Reference source not found."))
    ]
    short_pages = [index + 1 for index, text in enumerate(page_texts) if len(text.strip()) < 20]
    result = {
        "total_pages": total_pages,
        "main_dissertation_pages_including_preliminaries_and_references": appendix_start,
        "preliminary_pages_before_chapter_1": chapter_start,
        "main_pages_from_chapter_1_through_references": main_pages,
        "chapter_1_pdf_page": chapter_start + 1,
        "appendix_start_pdf_page": appendix_start + 1,
        "missing_chapter_headings": missing_headings,
        "field_errors_pdf_pages": field_errors,
        "very_short_pages": short_pages,
        "file_size_docx": OUTPUT_DOCX.stat().st_size,
        "file_size_pdf": OUTPUT_PDF.stat().st_size,
    }
    pdf.close()
    return result


def main() -> None:
    build_document()
    update_fields_and_export()
    audit = audit_pdf()
    print("MycoField dissertation build and export complete.")
    for key, value in audit.items():
        print(f"{key}: {value}")
    if audit["missing_chapter_headings"]:
        raise RuntimeError(f"Missing chapter headings: {audit['missing_chapter_headings']}")
    if audit["field_errors_pdf_pages"]:
        raise RuntimeError(f"Broken Word references on PDF pages: {audit['field_errors_pdf_pages']}")
    if audit["main_pages_from_chapter_1_through_references"] <= 75:
        raise RuntimeError("Main dissertation content is 75 pages or fewer; substantive content must be added before delivery.")


if __name__ == "__main__":
    main()
