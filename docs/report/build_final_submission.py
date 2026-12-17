from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(r"D:\mushroom-farm-ai")
REPORT_DIR = ROOT / "docs" / "report"
FIGURES = REPORT_DIR / "grovan_figures"
DIAGRAMS = REPORT_DIR / "diagrams"
OUTPUT = REPORT_DIR / "Grovan_Vision_AI_Final_Submission.docx"
SUBMISSION_DATE = "13 October 2026"

FIGURE_CAPTIONS = [
    "System architecture for image analysis and farm monitoring",
    "Image analysis and dataset preparation workflow",
    "Main users and application activities",
    "Local dataset and annotation records",
    "Farm monitoring dashboard",
    "Camera observation and environmental readings",
    "Image-based contamination screening",
    "Dataset library",
    "Manual annotation and review",
    "Annotation workspace",
    "Observation history",
]
TABLE_CAPTIONS = [
    "Project objectives",
    "Main system requirements",
    "System components",
    "Image review decisions",
    "Data used in the project",
    "Training settings",
    "Mushroom detector results",
    "Contamination detector results",
    "Software test summary",
    "Main project limitations",
    "Application routes",
]

CHAPTER_HEADINGS = [
    ("CHAPTER 1: INTRODUCTION", 1),
    ("CHAPTER 2: LITERATURE REVIEW", 3),
    ("CHAPTER 3: REQUIREMENTS AND OBJECTIVES", 4),
    ("CHAPTER 4: SYSTEM DESIGN", 6),
    ("CHAPTER 5: METHOD AND DATA", 10),
    ("CHAPTER 6: IMPLEMENTATION", 12),
    ("CHAPTER 7: TESTING AND RESULTS", 17),
    ("CHAPTER 8: CONCLUSION AND FUTURE WORK", 19),
    ("CHAPTER 9: REFERENCES", 20),
    ("APPENDIX A: DATA AND MODEL SUMMARY", 21),
    ("APPENDIX B: USER WORKFLOW", 22),
    ("APPENDIX C: TEST CHECKLIST", 23),
]
FIGURE_PAGES = [6, 7, 8, 9, 13, 13, 14, 15, 15, 16, 16]
TABLE_PAGES = [1, 4, 5, 10, 11, 11, 17, 17, 18, 18, 22]


def set_page_numbering(section, number_format=None, start=None):
    properties = section._sectPr
    page_numbers = properties.find(qn("w:pgNumType"))
    if page_numbers is None:
        page_numbers = OxmlElement("w:pgNumType")
        properties.append(page_numbers)
    if number_format:
        page_numbers.set(qn("w:fmt"), number_format)
    if start is not None:
        page_numbers.set(qn("w:start"), str(start))


def add_field(paragraph, instruction):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    code = OxmlElement("w:instrText")
    code.set(qn("xml:space"), "preserve")
    code.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    value = OxmlElement("w:t")
    value.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend((begin, code, separate, value, end))


def format_page_number(section, fmt=None, start=None):
    section.footer.is_linked_to_previous = False
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.paragraph_format.first_line_indent = 0
    add_field(footer, "PAGE")
    set_page_numbering(section, fmt, start)


def set_cell_fill(cell, fill):
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shading)


def keep_table_header(row):
    row_properties = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    row_properties.append(repeat)


def add_table(doc, headers, rows, caption):
    if caption:
        add_caption(doc, caption)
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    keep_table_header(table.rows[0])
    for cell, text in zip(table.rows[0].cells, headers):
        cell.text = text
        set_cell_fill(cell, "60451F")
        for paragraph in cell.paragraphs:
            paragraph.paragraph_format.space_after = Pt(2)
            paragraph.paragraph_format.line_spacing = 1
            for run in paragraph.runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(9)
                run.font.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
    for row_values in rows:
        cells = table.add_row().cells
        for index, cell in enumerate(cells):
            cell.text = str(row_values[index]) if index < len(row_values) else ""
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(2)
                paragraph.paragraph_format.line_spacing = 1
                for run in paragraph.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(9)
    doc.add_paragraph()
    return table


def add_caption(doc, text):
    paragraph = doc.add_paragraph()
    paragraph.style = "Caption"
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = 0
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run(text)
    return paragraph


def add_figure(doc, filename, caption, width=6.1):
    path = DIAGRAMS / filename
    if not path.exists():
        path = FIGURES / filename
    if not path.exists():
        raise FileNotFoundError(f"Required report image is missing: {path}")
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = 0
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run().add_picture(str(path), width=Inches(width))
    add_caption(doc, caption)


def add_body(doc, text):
    paragraph = doc.add_paragraph(text)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return paragraph


def add_heading(doc, text, level=1):
    return doc.add_heading(text, level=level)


def add_toc_line(doc, title, page=None, indent=0):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = 0
    paragraph.paragraph_format.left_indent = Inches(indent)
    paragraph.paragraph_format.space_after = Pt(4)
    paragraph.paragraph_format.tab_stops.add_tab_stop(
        Inches(6.0), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
    )
    paragraph.add_run(title)
    paragraph.add_run("\t" + (str(page) if page is not None else ""))
    return paragraph


def add_list_items(doc, items):
    for item in items:
        paragraph = doc.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.left_indent = Inches(0.35)
        paragraph.paragraph_format.first_line_indent = Inches(-0.2)
        paragraph.add_run(item)


doc = Document()
cover_section = doc.sections[0]
cover_section.page_width = Inches(8.27)
cover_section.page_height = Inches(11.69)
cover_section.top_margin = Inches(1.5)
cover_section.bottom_margin = Inches(1)
cover_section.left_margin = Inches(1)
cover_section.right_margin = Inches(1)
cover_section.header_distance = Inches(0.5)
cover_section.footer_distance = Inches(0.5)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(8)
normal.paragraph_format.first_line_indent = Inches(0.3)
for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 12)):
    style = doc.styles[name]
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor(0, 0, 0)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    style.paragraph_format.keep_with_next = True
    style.paragraph_format.space_before = Pt(12)
    style.paragraph_format.space_after = Pt(6)
doc.styles["Heading 1"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.styles["Heading 1"].paragraph_format.first_line_indent = 0
doc.styles["Caption"].font.name = "Times New Roman"
doc.styles["Caption"].font.size = Pt(10)
doc.styles["Caption"].font.italic = True
doc.styles["Caption"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")

# Cover page. The submission date is taken from the current session date.
logo = FIGURES / "vit_logo.jpg"
paragraph = doc.add_paragraph()
paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
paragraph.paragraph_format.first_line_indent = 0
if logo.exists():
    paragraph.add_run().add_picture(str(logo), width=Inches(1.15))
cover_lines = [
    ("VELLORE INSTITUTE OF TECHNOLOGY", 14, True),
    ("SCHOOL OF COMPUTER SCIENCE ENGINEERING AND INFORMATION SYSTEMS", 11, True),
    ("DEPARTMENT OF COMPUTER APPLICATIONS", 12, True),
    ("PAAML698 - DISSERTATION-I", 12, True),
    ("GROVAN VISION AI: SMART MUSHROOM ANALYTICS", 20, True),
    ("A dissertation submitted in partial fulfilment of the requirements for the degree of", 12, False),
    ("MASTER OF SCIENCE IN ARTIFICIAL INTELLIGENCE AND MACHINE LEARNING", 13, True),
    ("in", 12, False),
    ("Department of Computer Applications", 12, False),
    ("by", 12, False),
    ("GUNACHANDAR DEENADAYALAN", 14, True),
    ("(Registration No. 25MAG0028)", 12, False),
    ("Under the guidance of", 12, False),
    ("DR. GITANJALI J", 13, True),
    ("Professor Grade 1", 12, False),
    ("School of Computer Science Engineering and Information Systems", 11, False),
    ("VIT, Vellore", 12, False),
    ("13 OCTOBER 2026", 12, True),
]
for title, size, bold in cover_lines:
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = 0
    paragraph.paragraph_format.space_after = Pt(8)
    run = paragraph.add_run(title)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
doc.add_page_break()

# Front matter uses lower-case Roman page numbers, as in the supplied example.
front = doc.add_section(WD_SECTION.NEW_PAGE)
front.page_width = Inches(8.27)
front.page_height = Inches(11.69)
front.top_margin = Inches(1.5)
front.bottom_margin = Inches(1)
front.left_margin = Inches(1)
front.right_margin = Inches(1)
front.header.is_linked_to_previous = False
front.footer.is_linked_to_previous = False
format_page_number(front, "lowerRoman", 2)

paragraph = doc.add_paragraph()
paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
paragraph.paragraph_format.first_line_indent = 0
paragraph.add_run().add_picture(str(logo), width=Inches(0.85))
for title, size, bold in cover_lines:
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = 0
    paragraph.paragraph_format.space_after = Pt(5)
    run = paragraph.add_run(title)
    run.font.name = "Times New Roman"
    run.font.size = Pt(min(size, 18))
    run.bold = bold

doc.add_page_break()
add_heading(doc, "DECLARATION")
add_body(
    doc,
    "I declare that this dissertation, entitled “Grovan Vision AI: Smart Mushroom "
    "Analytics”, describes the project work carried out by me under the guidance of "
    "Dr. Gitanjali J, Professor Grade 1, Department of Computer Applications, "
    "Vellore Institute of Technology, Vellore. The report is based on the project "
    "software, recorded experiments, and the sources listed in the references. "
    "Ideas and findings from other work are identified through citations.",
)
add_body(
    doc,
    "I further declare that this work has not been submitted, in whole or in part, "
    "for another degree or diploma. I understand that this declaration must be "
    "confirmed and signed by me before submission.",
)
add_body(doc, "Place: Vellore")
add_body(doc, f"Date: {SUBMISSION_DATE}")
add_body(doc, "Signature of the candidate: ______________________________")
add_body(doc, "Gunachandar Deenadayalan (25MAG0028)")

doc.add_page_break()
add_heading(doc, "CERTIFICATE")
add_body(
    doc,
    "This page is provided for the authorised guide and University officials to "
    "certify the dissertation entitled “Grovan Vision AI: Smart Mushroom "
    "Analytics”, submitted by Gunachandar Deenadayalan (25MAG0028) for the degree "
    "of Master of Science in Artificial Intelligence and Machine Learning. "
    "Certification is effective only after review and signature by the authorised "
    "officials.",
)
add_body(doc, "Place: Vellore")
add_body(doc, "Date: ______________________________")
add_body(doc, "Project Guide: Dr. Gitanjali J, Professor Grade 1")
add_body(doc, "Guide signature: ______________________________")
add_body(doc, "Internal Examiner: ______________________________")
add_body(doc, "External Examiner: ______________________________")
add_body(doc, "Head of the Department: ______________________________")

doc.add_page_break()
add_heading(doc, "ACKNOWLEDGEMENT")
add_body(
    doc,
    "I am grateful to my guide, Dr. Gitanjali J, Professor Grade 1, for her "
    "guidance and feedback during this project. I also thank the Department of "
    "Computer Applications and the faculty of the School of Computer Science "
    "Engineering and Information Systems, VIT, for their academic support. "
    "I appreciate the help and encouragement of my family and everyone who "
    "supported the project.",
)
add_body(doc, "Gunachandar Deenadayalan")
add_body(doc, "25MAG0028")

doc.add_page_break()
add_heading(doc, "ABSTRACT")
add_body(
    doc,
    "Grovan Vision AI is a web-based project for viewing mushroom-farm images, "
    "screening images with computer vision, and preparing reviewed data for model "
    "development. The application brings together a FastAPI service, a browser "
    "dashboard, separate mushroom and contamination detection paths, and a local "
    "tool for preparing image annotations. The project team reports an ESP32-CAM "
    "and DHT22 setup and the use of Supabase for farm records and images. The "
    "repository contains cloud read paths, but not the device firmware or the "
    "device-side upload program.",
)
add_body(
    doc,
    "A key part of the work is a manual annotation workflow. A reviewer can draw "
    "or edit boxes, record whether an image is positive, negative, uncertain, "
    "rejected, skipped, or still unknown, and preview a new YOLO-format dataset. "
    "Only explicitly confirmed positive and negative images are eligible for "
    "the reviewed export. Creating that export does not start training or change "
    "the production model.",
)
add_body(
    doc,
    "The mushroom candidate set contains 555 images and 8,243 in-bounds boxes. "
    "Its 10-epoch candidate was not selected because recall and mean average "
    "precision were lower than the recorded baseline on the same test images. "
    "The contamination candidate was trained for 10 epochs and achieved test "
    "precision 0.8867, recall 0.8270, F1 0.8558, mAP@0.50 0.8771, and "
    "mAP@0.50:0.95 0.6590 against supplied labels. These are dataset results, "
    "not proof of farm accuracy: 107 of 111 test images overlap the older "
    "checkpoint's training split, and the set has no confirmed clean negatives. "
    "The candidate was not promoted.",
)
add_body(
    doc,
    "The project demonstrates a working software and data-preparation process. "
    "Independent farm accuracy, sensor calibration, and performance on verified "
    "clean images remain to be measured.",
)
paragraph = doc.add_paragraph()
paragraph.paragraph_format.first_line_indent = 0
paragraph.add_run("Keywords: ").bold = True
paragraph.add_run(
    "mushroom detection, contamination screening, image annotation, YOLO, "
    "farm monitoring, machine learning"
)

doc.add_page_break()
add_heading(doc, "TABLE OF CONTENTS")
for title, page in CHAPTER_HEADINGS:
    add_toc_line(doc, title, page=page, indent=0.2 if title.startswith("APPENDIX") else 0)

doc.add_page_break()
add_heading(doc, "LIST OF FIGURES")
for number, caption in enumerate(FIGURE_CAPTIONS, 1):
    add_toc_line(doc, f"Figure {number}: {caption}", FIGURE_PAGES[number - 1])

doc.add_page_break()
add_heading(doc, "LIST OF TABLES")
for number, caption in enumerate(TABLE_CAPTIONS, 1):
    add_toc_line(doc, f"Table {number}: {caption}", TABLE_PAGES[number - 1])

doc.add_page_break()
add_heading(doc, "ABBREVIATIONS")
add_table(
    doc,
    ["Term", "Meaning"],
    [
        ["AI", "Artificial intelligence"],
        ["API", "Application programming interface"],
        ["F1", "A combined measure of precision and recall"],
        ["IoT", "Internet of Things"],
        ["mAP", "Mean average precision, a summary of detection quality"],
        ["SQLite", "A small database stored in a local file"],
        ["Supabase", "A hosted service used here for farm records and images"],
        ["YOLO", "A family of image object-detection models"],
    ],
    None,
)

# Main chapters use Arabic numbering, restarted at page 1.
main = doc.add_section(WD_SECTION.NEW_PAGE)
main.page_width = Inches(8.27)
main.page_height = Inches(11.69)
main.top_margin = Inches(1.5)
main.bottom_margin = Inches(1)
main.left_margin = Inches(1)
main.right_margin = Inches(1)
main.header.is_linked_to_previous = False
main.footer.is_linked_to_previous = False
main.header.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
main.header.paragraphs[0].paragraph_format.first_line_indent = 0
header_run = main.header.paragraphs[0].add_run(
    "GROVAN VISION AI: SMART MUSHROOM ANALYTICS  |  25MAG0028"
)
header_run.font.name = "Times New Roman"
header_run.font.size = Pt(9)
format_page_number(main, "decimal", 1)

# Chapter 1
add_heading(doc, "CHAPTER 1: INTRODUCTION")
add_heading(doc, "1.1 Background", 2)
add_body(
    doc,
    "Mushroom farming depends on regular checks of growing conditions and the "
    "appearance of the crop. Images can help a grower inspect shelves and spot "
    "areas that may need attention. Looking through many images takes time, and "
    "the appearance of mushrooms and substrate changes with lighting, camera "
    "position, and growth stage.",
)
add_body(
    doc,
    "Computer vision can mark objects or regions in an image. These marks are "
    "useful as a starting point for inspection, but a model does not confirm a "
    "biological condition on its own. Its output depends on the examples it saw "
    "and the quality of their labels.",
)
add_heading(doc, "1.2 Problem", 2)
add_body(
    doc,
    "The project addresses three related needs: viewing farm images in one "
    "interface, screening images for mushrooms or possible contamination, and "
    "preparing reliable labels for later training. These tasks need clear "
    "boundaries. A missing label must not be treated as a confirmed clean image, "
    "and a good score on a small image collection must not be presented as "
    "proof of farm performance.",
)
add_heading(doc, "1.3 Aim and objectives", 2)
add_body(
    doc,
    "The aim is to build a web-based mushroom image and data-review workflow "
    "that supports farm monitoring and careful model development.",
)
add_table(
    doc,
    ["No.", "Objective", "Project result"],
    [
        ["1", "Provide a browser dashboard and API for image review.", "Implemented in the project software."],
        ["2", "Keep mushroom and contamination image screening separate.", "Separate detection paths and candidate results."],
        ["3", "Allow people to prepare and review image boxes.", "Manual annotation, review history, and export workflow."],
        ["4", "Show configured farm images and readings.", "Dashboard and cloud-reading paths are available when configured."],
        ["5", "Report model results with their limits.", "Candidate metrics and limits are included in this report."],
    ],
    "Table 1: Project objectives",
)
add_heading(doc, "1.4 Scope", 2)
add_body(
    doc,
    "The project includes a web dashboard, image upload and screening, selected "
    "camera and farm-history views, a local image and annotation workspace, "
    "dataset checking, and YOLO-format export. It also includes development "
    "experiments for mushroom and contamination detection.",
)
add_body(
    doc,
    "The project does not establish continuous object tracking, mushroom size "
    "or growth measurement, harvest prediction, confirmed disease diagnosis, "
    "or automatic treatment advice. The current model results do not measure "
    "independent farm accuracy.",
)

# Chapter 2
doc.add_page_break()
add_heading(doc, "CHAPTER 2: LITERATURE REVIEW")
add_heading(doc, "2.1 Image detection", 2)
add_body(
    doc,
    "An object detector finds objects in an image and marks each one with a "
    "box and a class. YOLO is a widely used family of detectors that produces "
    "these results in one model pass [1]. The COCO evaluation work is one common "
    "reference for reporting detection results at different overlap levels [2]. "
    "These methods provide a starting point, but the usefulness of a result "
    "still depends on clear labels and test images that match the intended use.",
)
add_heading(doc, "2.2 Mushroom images and farm monitoring", 2)
add_body(
    doc,
    "Mushroom detection studies show that object-detection methods can be "
    "adapted to images taken in growing rooms. Chen and colleagues studied "
    "Agaricus bisporus detection using an improved YOLOv5s model [3]. Such work "
    "supports using detection as an inspection aid. It does not mean that a "
    "model trained on one mushroom type, camera, or growing room will work "
    "equally well in another setting.",
)
add_body(
    doc,
    "Farm-monitoring studies also use network-connected sensors to report "
    "temperature and humidity [4, 5]. These readings provide useful context, "
    "but a display of a reading does not show that a sensor was calibrated or "
    "that a vision result is correct. The sensor data and image prediction "
    "should therefore be treated as separate kinds of evidence.",
)
add_heading(doc, "2.3 Data quality and the project approach", 2)
add_body(
    doc,
    "For object detection, images need boxes that match the chosen target. An "
    "image with no label may be an unreviewed image rather than a true negative. "
    "Likewise, putting copies or near-copies of one image in both training and "
    "test groups can make results look stronger than they are. The project "
    "addresses these risks with explicit review states, duplicate-aware "
    "splitting, and a separate validation step before export.",
)
add_body(
    doc,
    "The main lesson from the literature is practical: choose one clear task, "
    "use labels that describe that task, and test on data that represent the "
    "intended environment. This report follows that approach and keeps the "
    "mushroom and contamination results separate.",
)

# Chapter 3
doc.add_page_break()
add_heading(doc, "CHAPTER 3: REQUIREMENTS AND OBJECTIVES")
add_heading(doc, "3.1 Users", 2)
add_body(
    doc,
    "The main users are a farm operator who checks images and readings, a "
    "reviewer who corrects image boxes, and a developer who prepares and "
    "evaluates a model candidate. A guide or examiner can use the report and "
    "recorded evidence to understand what the software does and what remains "
    "untested.",
)
add_heading(doc, "3.2 Main requirements", 2)
add_table(
    doc,
    ["Area", "Requirement"],
    [
        ["Image screening", "Accept an image and return the selected detector's results."],
        ["Farm view", "Show configured camera, image-history, and environment information."],
        ["Annotation", "Let a reviewer add, edit, or remove boxes and select a review decision."],
        ["Data export", "Show export counts and warnings before making a new dataset version."],
        ["Model safety", "Keep experimental models separate from the production configuration."],
        ["Usability", "Provide a browser interface with layout rules for smaller screens."],
    ],
    "Table 2: Main system requirements",
)
add_heading(doc, "3.3 Hardware and software", 2)
add_body(
    doc,
    "The project team reports an ESP32-CAM camera and a DHT22 temperature and "
    "humidity sensor. The backend has Supabase read paths for farm records and "
    "image information. The device firmware and program that writes device "
    "records are not included in this repository. One planning note refers to "
    "a DHT20 sensor, so the physical sensor model should be checked against the "
    "installed device before a live demonstration.",
)
add_body(
    doc,
    "The application uses a Python FastAPI backend, a browser dashboard, "
    "SQLAlchemy data models, and SQLite by default for local dataset and "
    "annotation information. Supabase farm data and the local SQLite dataset "
    "store have different roles; this report does not claim that they "
    "automatically synchronize.",
)
add_table(
    doc,
    ["Component", "Role", "Evidence boundary"],
    [
        ["Browser dashboard", "Displays farm and image-screening pages.", "A live service depends on local configuration."],
        ["FastAPI backend", "Serves application routes and model operations.", "Deployment host and configuration can vary."],
        ["Local SQLite", "Stores dataset and annotation records.", "Separate from cloud farm records."],
        ["Supabase", "Provides configured farm-history and image reads.", "Device-side writes are outside this repository."],
        ["ESP32-CAM and DHT22", "Team-reported camera and sensor setup.", "Firmware, wiring, and calibration are not verified here."],
    ],
    "Table 3: System components",
)

# Chapter 4
doc.add_page_break()
add_heading(doc, "CHAPTER 4: SYSTEM DESIGN")
add_heading(doc, "4.1 Overall design", 2)
add_body(
    doc,
    "The system has two main parts. The first is the application used to view "
    "images, request screening, and inspect configured farm records. The second "
    "is the local data-preparation workflow used to add and review boxes and "
    "prepare a dataset. Training and model promotion are separate steps, so "
    "creating annotations does not change the running model.",
)
add_figure(
    doc,
    "grovan_system_architecture.png",
    "Figure 1: System architecture for image analysis and farm monitoring",
)
add_heading(doc, "4.2 Image and data flow", 2)
add_body(
    doc,
    "For image screening, a user selects or uploads an image. The backend "
    "checks and decodes it, sends it to the selected detection path, and "
    "returns the boxes and related image output. Farm-history pages use the "
    "configured cloud read path. A farm record is not automatically used as "
    "a training label.",
)
add_figure(
    doc,
    "grovan_data_flow.png",
    "Figure 2: Image analysis and dataset preparation workflow",
)
add_heading(doc, "4.3 Main users and records", 2)
add_body(
    doc,
    "Farm operators inspect observations. Reviewers work with boxes and image "
    "status. Developers check exports and candidate results. The local data "
    "model keeps datasets, images, classes, annotations, revisions, and review "
    "events linked. This makes it possible to trace a label back to its image "
    "and later changes.",
)
add_figure(
    doc,
    "grovan_use_case.png",
    "Figure 3: Main users and application activities",
)
add_figure(
    doc,
    "grovan_data_model.png",
    "Figure 4: Local dataset and annotation records",
)

# Chapter 5
doc.add_page_break()
add_heading(doc, "CHAPTER 5: METHOD AND DATA")
add_heading(doc, "5.1 Image review", 2)
add_body(
    doc,
    "The annotation workspace allows a reviewer to load project images, draw "
    "boxes, select a class, and correct or remove boxes. Review decisions are "
    "stored separately from box changes. A reviewer can confirm a positive "
    "image, confirm that an image has no target, mark it uncertain, reject it, "
    "skip it, or leave it unknown.",
)
add_table(
    doc,
    ["Review decision", "Meaning", "Included in reviewed export"],
    [
        ["Confirmed", "A reviewer accepts one or more valid boxes.", "Yes"],
        ["Confirmed negative", "A reviewer explicitly confirms there are no target boxes.", "Yes, with an empty label file"],
        ["Draft", "Work is incomplete.", "No"],
        ["Uncertain", "The target needs further review.", "No"],
        ["Rejected or skipped", "The image is not accepted for this version.", "No"],
        ["Unknown", "The image has not been judged.", "No"],
    ],
    "Table 4: Image review decisions",
)
add_body(
    doc,
    "This distinction matters because an empty file alone does not prove that "
    "an image is clean. The export preview reports which images will be used, "
    "which will be excluded, the split counts, class mapping, and validation "
    "warnings. A new version is written only after the user confirms creation. "
    "Creating a dataset does not start model training.",
)
add_heading(doc, "5.2 Dataset preparation", 2)
add_body(
    doc,
    "The mushroom and contamination tasks use separate datasets and separate "
    "labels. The prepared mushroom detection set contains 555 images and 8,243 "
    "in-bounds boxes, with 388 images for training, 83 for validation, and 84 "
    "for testing. It has no background images, and most original Pascal VOC "
    "objects were marked difficult. These limits mean that its scores should "
    "be read as results on that dataset, not as general farm performance.",
)
add_body(
    doc,
    "The contamination candidate set contains 742 labelled images and 786 "
    "boxes. It uses 520 images for training, 111 for validation, and 111 for "
    "testing. Another 665 images with empty labels remain unknown, and none "
    "were confirmed as clean negatives. Those images were not used to claim "
    "that the model correctly rejects clean farm images.",
)
add_table(
    doc,
    ["Task", "Images and boxes", "Split", "Important limit"],
    [
        ["Mushroom detection", "555 images; 8,243 boxes", "388 / 83 / 84", "No background images; original labels need review."],
        ["Contamination detection", "742 labelled images; 786 boxes", "520 / 111 / 111", "665 empty labels are unknown; no confirmed negatives."],
    ],
    "Table 5: Data used in the project",
)
add_heading(doc, "5.3 Model training and evaluation", 2)
add_body(
    doc,
    "The contamination candidate was initialized from YOLO11n weights and "
    "trained for 10 epochs with 512-pixel input, a batch size of 1, and seed "
    "42. The mushroom candidate was also trained for 10 epochs. Candidate "
    "training was kept separate from the production model. Validation results "
    "are used to assess a candidate; test results are reported as a final "
    "dataset check and do not establish performance on a different farm.",
)
add_body(
    doc,
    "Precision describes how many model boxes match the supplied labels. "
    "Recall describes how many supplied boxes the model finds. F1 combines "
    "precision and recall. Mean average precision (mAP) summarizes detection "
    "performance across box-overlap thresholds. These measures depend on the "
    "quality and meaning of the supplied labels.",
)
add_table(
    doc,
    ["Setting", "Value"],
    [
        ["Starting weights", "YOLO11n"],
        ["Training length", "10 epochs"],
        ["Input image size", "512 pixels"],
        ["Batch size", "1"],
        ["Random seed", "42"],
        ["Model decision", "Candidate not promoted"],
    ],
    "Table 6: Training settings",
)

# Chapter 6
doc.add_page_break()
add_heading(doc, "CHAPTER 6: IMPLEMENTATION")
add_heading(doc, "6.1 Browser dashboard and image screening", 2)
add_body(
    doc,
    "The browser dashboard provides views for farm monitoring, camera "
    "observations, image screening, and image-backed history. The backend "
    "includes separate image-analysis paths for mushroom detection and "
    "contamination screening. Camera and cloud features depend on their "
    "configuration and the availability of the external device and service.",
)
add_body(
    doc,
    "The dashboard includes a mobile viewport setting and narrower-screen "
    "layout rules. The software has not been assessed in a formal mobile "
    "usability study, so this report does not claim measured performance on "
    "every phone or browser.",
)
add_figure(doc, "ui_04_grovan_camera_dashboard.png", "Figure 5: Farm monitoring dashboard", 5.8)
add_figure(doc, "ui_05_camera_environment_observation.png", "Figure 6: Camera observation and environmental readings", 5.8)
add_figure(doc, "ui_06_contamination_screen_upload.png", "Figure 7: Image-based contamination screening", 5.8)
add_heading(doc, "6.2 Dataset and annotation workspace", 2)
add_body(
    doc,
    "The local workspace supports image and archive import, dataset browsing, "
    "manual box editing, review-state changes, and annotation history. The "
    "user can preview a reviewed export before creating a separate version. "
    "The process is intentionally manual: it does not create boxes "
    "automatically or begin training when a dataset is made.",
)
add_figure(doc, "ui_02_dataset_library.png", "Figure 8: Dataset library", 5.8)
add_figure(doc, "ui_03_manual_annotation_review.png", "Figure 9: Manual annotation and review", 5.8)
add_figure(doc, "ui_01_annotation_studio.png", "Figure 10: Annotation workspace", 5.8)
add_heading(doc, "6.3 Farm history", 2)
add_body(
    doc,
    "When configured, the history view presents farm records with their "
    "available images. The view helps users inspect previous observations. "
    "The report does not claim that all local annotation records are copied "
    "to the cloud or that every remote record is always available.",
)
add_figure(doc, "ui_07_observation_history.png", "Figure 11: Image-backed observation history", 5.8)

# Chapter 7
doc.add_page_break()
add_heading(doc, "CHAPTER 7: TESTING AND RESULTS")
add_heading(doc, "7.1 Mushroom detection", 2)
add_body(
    doc,
    "The recorded baseline and the 10-epoch mushroom candidate were evaluated "
    "on the same candidate test images. The baseline has higher recall and "
    "higher mAP values. The candidate has a slightly higher precision, but "
    "that does not offset its lower recall and overall detection scores. "
    "The candidate was not selected, and production settings were left "
    "unchanged.",
)
add_table(
    doc,
    ["Model", "Precision", "Recall", "mAP@0.50", "mAP@0.50:0.95", "Decision"],
    [
        ["Recorded baseline", "0.7966", "0.7404", "0.8104", "0.4776", "Kept as the configured baseline"],
        ["10-epoch candidate", "0.8023", "0.6441", "0.7496", "0.4147", "Not selected"],
    ],
    "Table 7: Mushroom detector results",
)
add_body(
    doc,
    "The old training data for the baseline are not available, so the "
    "possibility of overlap with the test images cannot be ruled out. The "
    "mushroom image set also has no background images. The comparison is "
    "therefore a dataset development result, not an independent farm trial.",
)
add_heading(doc, "7.2 Contamination detection", 2)
add_body(
    doc,
    "The contamination candidate produced the following test scores against "
    "the supplied labels. A major limit is that 107 of the 111 test images "
    "were included in the older production checkpoint's training split. "
    "There are also no confirmed clean negatives. The scores cannot be used "
    "as proof that the candidate will identify contamination reliably on a "
    "new farm.",
)
add_table(
    doc,
    ["Measure", "Test result"],
    [
        ["Precision", "0.8867"],
        ["Recall", "0.8270"],
        ["F1", "0.8558"],
        ["mAP@0.50", "0.8771"],
        ["mAP@0.50:0.95", "0.6590"],
    ],
    "Table 8: Contamination detector results",
)
add_body(
    doc,
    "The candidate was not promoted. Verified clean-image false-positive "
    "performance, the biological correctness of the boxes, and independent "
    "farm performance have not been measured.",
)
add_heading(doc, "7.3 Software checks", 2)
add_body(
    doc,
    "The latest recorded backend test run completed with 103 tests passed and "
    "one Pydantic deprecation warning. The warning did not fail the tests. "
    "These software tests check application behaviour; they do not replace "
    "a field trial or prove that the model is biologically accurate.",
)
add_table(
    doc,
    ["Check", "Recorded result"],
    [
        ["Backend automated tests", "103 passed; one deprecation warning"],
        ["Reviewed export behaviour", "Only confirmed positive and confirmed negative images are eligible."],
        ["Model candidate promotion", "Candidate remains separate and was not promoted."],
        ["Independent farm accuracy", "Not measured."],
        ["Sensor calibration", "Not measured."],
    ],
    "Table 9: Software test summary",
)
add_heading(doc, "7.4 Main limitations", 2)
add_table(
    doc,
    ["Area", "Current limitation"],
    [
        ["Farm evaluation", "No independently reviewed farm test result is available."],
        ["Clean negatives", "The contamination dataset has no confirmed negative images."],
        ["Label meaning", "Contamination boxes have not had a documented biological review."],
        ["Test overlap", "107 of 111 contamination test images overlap the older checkpoint training split."],
        ["Hardware", "Device firmware, writing program, and sensor calibration are not in the repository."],
        ["Mobile testing", "Responsive layout exists, but formal device usability testing is not measured."],
    ],
    "Table 10: Main project limitations",
)

# Chapter 8
doc.add_page_break()
add_heading(doc, "CHAPTER 8: CONCLUSION AND FUTURE WORK")
add_heading(doc, "8.1 Conclusion", 2)
add_body(
    doc,
    "This project brings image screening, farm observation views, and manual "
    "dataset preparation into one web-based workflow. It provides distinct "
    "paths for mushroom and contamination detection and a local annotation "
    "workspace where image boxes and review decisions can be recorded. "
    "Reviewed dataset export is separated from model training, and candidate "
    "models do not silently replace the production configuration.",
)
add_body(
    doc,
    "The recorded results show why careful testing matters. The mushroom "
    "candidate was not better than the recorded baseline on recall and mAP. "
    "The contamination candidate has promising dataset scores, but the "
    "test-set overlap and lack of confirmed negatives prevent a claim of "
    "reliable farm performance. The next stage should improve the data and "
    "testing process before changing the production model.",
)
add_heading(doc, "8.2 Future work", 2)
add_list_items(
    doc,
    [
        "Collect farm images with clear dates, growing-room details, and image ownership.",
        "Have a knowledgeable reviewer confirm contamination labels and add verified clean images.",
        "Create a separate farm test set that was not used to train earlier models.",
        "Record the exact model file, class list, image size, and threshold used in a demonstration.",
        "Confirm the physical sensor model and document the camera and sensor data path.",
        "Test the dashboard on target mobile phones and browsers with touch input.",
        "Compare a new candidate with the existing baseline on the same untouched data.",
        "Keep any future production change separate and require an explicit review decision.",
    ],
)
add_heading(doc, "8.3 Final statement", 2)
add_body(
    doc,
    "Grovan Vision AI is a working software prototype and dataset-review "
    "workflow. It is not yet a validated autonomous farm decision system. "
    "Its contribution is the combination of image tools with an explicit, "
    "human-led process for reviewing and preparing data.",
)

# References, chapter 9, using complete records and stable identifiers.
doc.add_page_break()
add_heading(doc, "CHAPTER 9: REFERENCES")
references = [
    "[1] Redmon, J., Divvala, S., Girshick, R., and Farhadi, A. (2016). "
    "You Only Look Once: Unified, Real-Time Object Detection. Proceedings of "
    "the IEEE Conference on Computer Vision and Pattern Recognition, 779–788. "
    "https://doi.org/10.1109/CVPR.2016.91",
    "[2] Lin, T.-Y., Maire, M., Belongie, S., Hays, J., Perona, P., Ramanan, D., "
    "Dollár, P., and Zitnick, C. L. (2014). Microsoft COCO: Common Objects in "
    "Context. European Conference on Computer Vision, 740–755. "
    "https://doi.org/10.1007/978-3-319-10602-1_48",
    "[3] Chen, C., Wang, F., Cai, Y., Yi, S., and Zhang, B. (2023). An Improved "
    "YOLOv5s-Based Agaricus bisporus Detection Algorithm. Agronomy, 13(7), 1871. "
    "https://doi.org/10.3390/agronomy13071871",
    "[4] Hendinata, L. K., and Fikri, A. I. R. (2023). Development of IoT-Based "
    "Temperature and Relative Humidity Monitoring System for Mushroom Cultivation "
    "House. Jurnal Ecotipe, 10(1), 95–102. "
    "https://doi.org/10.33019/jurnalecotipe.v10i1.3919",
    "[5] Sandikyawan, R. R., and Arifin, S. (2024). Monitoring System Indoor "
    "Mushroom Cultivation via Telegram Bot. Journal of Informatics Development, "
    "2(2), 45–56. https://doi.org/10.30741/jid.v2i2.1348",
    "[6] Ultralytics. YOLO documentation. https://docs.ultralytics.com/ "
    "(accessed 13 October 2026).",
    "[7] FastAPI. FastAPI documentation. https://fastapi.tiangolo.com/ "
    "(accessed 13 October 2026).",
    "[8] SQLite. SQLite documentation. https://www.sqlite.org/docs.html "
    "(accessed 13 October 2026).",
]
for reference in references:
    paragraph = add_body(doc, reference)
    paragraph.paragraph_format.left_indent = Inches(0.25)
    paragraph.paragraph_format.first_line_indent = Inches(-0.25)

# Appendices
doc.add_page_break()
add_heading(doc, "APPENDIX A: DATA AND MODEL SUMMARY")
add_body(
    doc,
    "The following summary keeps the two detection tasks separate and records "
    "the limits that affect interpretation.",
)
add_table(
    doc,
    ["Item", "Mushroom task", "Contamination task"],
    [
        ["Candidate images", "555", "742 labelled"],
        ["Boxes", "8,243 in-bounds boxes", "786 boxes"],
        ["Training / validation / test", "388 / 83 / 84", "520 / 111 / 111"],
        ["Candidate outcome", "Not selected", "Not promoted"],
        ["Important limit", "No background images; source labels need review.", "No confirmed negatives; test overlaps older training data."],
    ],
    None,
)
add_body(
    doc,
    "The 665 contamination images with empty labels remain unknown. They are "
    "not evidence that the model has been tested on clean images.",
)

doc.add_page_break()
add_heading(doc, "APPENDIX B: USER WORKFLOW")
add_list_items(
    doc,
    [
        "Open the dashboard or the dataset workspace.",
        "Select or import the image collection to review.",
        "Open one image and add, edit, or remove boxes as needed.",
        "Choose the correct review decision; do not treat an empty label as negative without review.",
        "Check the export preview, class names, warnings, and split counts.",
        "Create a new reviewed dataset version only after checking the preview.",
        "Validate the dataset before starting a separate candidate-training run.",
        "Review candidate results before considering any model change.",
    ],
)
add_heading(doc, "Main application routes", 2)
add_table(
    doc,
    ["Route", "Purpose"],
    [
        ["/", "Open the farm dashboard."],
        ["/annotator", "Open the image annotation workspace."],
        ["/api/v1/datasets", "Use the dataset-management API."],
        ["/api/v1/datasets/{id}/annotation-stats", "View annotation counts and checks."],
        ["/api/v1/datasets/{id}/reviewed-dataset-preview", "Preview eligible images before export."],
        ["/api/v1/datasets/{id}/create-reviewed-dataset", "Create a version after explicit confirmation."],
    ],
    "Table 11: Application routes",
)
add_body(
    doc,
    "Routes are shown as a guide to the software workflow. Their availability "
    "depends on starting the application with the required local settings.",
)

doc.add_page_break()
add_heading(doc, "APPENDIX C: TEST CHECKLIST")
add_list_items(
    doc,
    [
        "Start the backend and check that configuration and database setup complete.",
        "Open the dashboard and annotation workspace in the intended browser.",
        "Run one known image through the intended detector and record the model file and settings.",
        "Review a positive example and an explicitly confirmed negative example.",
        "Preview a reviewed export and check that unknown images are excluded.",
        "Verify that creating a candidate dataset does not overwrite the source or production model.",
        "Check the cloud history using redacted credentials and confirm image links behave as expected.",
        "Test navigation and image layout on the mobile devices intended for the demonstration.",
    ],
)
add_body(
    doc,
    "This checklist supports a repeatable demonstration. Results should be "
    "recorded from the actual machine and deployment used for submission.",
)

doc.core_properties.title = "Grovan Vision AI: Smart Mushroom Analytics"
doc.core_properties.subject = "PAAML698 - Dissertation-I"
doc.core_properties.author = "Gunachandar Deenadayalan"
doc.core_properties.keywords = (
    "mushroom detection, contamination screening, annotation, farm monitoring"
)

settings = doc.settings._element
update_fields = OxmlElement("w:updateFields")
update_fields.set(qn("w:val"), "true")
settings.append(update_fields)

doc.save(OUTPUT)
print(f"Created {OUTPUT}")
print(f"Figures: {len(FIGURE_CAPTIONS)}; tables: {len(TABLE_CAPTIONS)}")
