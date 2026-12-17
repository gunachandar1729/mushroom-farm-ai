from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(r"D:\mushroom-farm-ai")
REPORT_DIR = ROOT / "docs" / "report"
SOURCE = REPORT_DIR / "Grovan_Vision_AI_Final_Dissertation_Report.docx"
OUTPUT = REPORT_DIR / "Grovan_Vision_AI_Final_Dissertation.docx"
FORMATTING_SPEC = REPORT_DIR / "Grovan_Vision_AI_Formatting_Spec.txt"


def set_paragraph_text(paragraph, text: str) -> None:
    paragraph.clear()
    paragraph.add_run(text)


def set_page_border(section) -> None:
    sect_pr = section._sectPr
    borders = sect_pr.find(qn("w:pgBorders"))
    if borders is None:
        borders = OxmlElement("w:pgBorders")
        sect_pr.append(borders)
    borders.set(qn("w:display"), "allPages")
    borders.set(qn("w:offsetFrom"), "page")
    for edge in ("top", "left", "bottom", "right"):
        border = borders.find(qn(f"w:{edge}"))
        if border is None:
            border = OxmlElement(f"w:{edge}")
            borders.append(border)
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "8")
        border.set(qn("w:space"), "18")
        border.set(qn("w:color"), "000000")


def format_styles(doc) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.first_line_indent = Inches(0.3)
    normal.paragraph_format.widow_control = True

    styles = [
        ("Heading 1", 14, "365F91", 24, 0),
        ("Heading 2", 13, "4F81BD", 10, 0),
        ("Heading 3", 12, "4F81BD", 10, 0),
    ]
    for name, size, color, before, after in styles:
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.widow_control = True
    doc.styles["Heading 1"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.styles["Heading 1"].paragraph_format.first_line_indent = 0
    doc.styles["Heading 1"].paragraph_format.page_break_before = False
    for name in ("Heading 2", "Heading 3"):
        doc.styles[name].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        doc.styles[name].paragraph_format.first_line_indent = 0

    caption = doc.styles["Caption"]
    caption.font.name = "Times New Roman"
    caption.font.size = Pt(9)
    caption.font.bold = True
    caption.font.color.rgb = RGBColor(79, 129, 189)
    caption._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.first_line_indent = 0
    caption.paragraph_format.space_before = Pt(0)
    caption.paragraph_format.space_after = Pt(0)
    caption.paragraph_format.keep_with_next = True

    index_style = doc.styles["table of figures"]
    index_style.font.name = "Times New Roman"
    index_style.font.size = Pt(10)
    index_style.paragraph_format.space_before = Pt(0)
    index_style.paragraph_format.space_after = Pt(0)
    index_style.paragraph_format.line_spacing = 1

def format_tables(doc) -> None:
    for table in doc.tables:
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True
        for row_index, row in enumerate(table.rows):
            row_properties = row._tr.get_or_add_trPr()
            if row_properties.find(qn("w:cantSplit")) is None:
                row_properties.append(OxmlElement("w:cantSplit"))
            if row_index == 0:
                if row_properties.find(qn("w:tblHeader")) is None:
                    header = OxmlElement("w:tblHeader")
                    header.set(qn("w:val"), "true")
                    row_properties.append(header)
            for cell in row.cells:
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                if row_index == 0:
                    shading = cell._tc.get_or_add_tcPr().find(qn("w:shd"))
                    if shading is None:
                        shading = OxmlElement("w:shd")
                        cell._tc.get_or_add_tcPr().append(shading)
                    shading.set(qn("w:fill"), "EDEDED")
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.first_line_indent = 0
                    paragraph.paragraph_format.space_before = Pt(0)
                    paragraph.paragraph_format.space_after = Pt(2)
                    paragraph.paragraph_format.line_spacing = 1
                    paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    for run in paragraph.runs:
                        run.font.name = "Times New Roman"
                        run.font.size = Pt(9)
                        run.font.color.rgb = RGBColor(0, 0, 0)
                        if row_index == 0:
                            run.bold = True


def update_section_layout(doc) -> None:
    for section in doc.sections:
        section.page_width = Inches(8.5)
        section.page_height = Inches(11)
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1.5)
        section.right_margin = Inches(1)
        section.header_distance = Inches(0.5)
        section.footer_distance = Inches(0.5)
        set_page_border(section)


def set_preliminary_pagination(doc) -> None:
    if len(doc.sections) < 3:
        raise RuntimeError("Expected separate cover, preliminary, and main sections.")

    section = doc.sections[1]
    section.footer.is_linked_to_previous = False
    section.different_first_page_header_footer = True
    section.first_page_footer.is_linked_to_previous = False
    section.first_page_footer.paragraphs[0].clear()
    page_numbering = section._sectPr.find(qn("w:pgNumType"))
    if page_numbering is None:
        page_numbering = OxmlElement("w:pgNumType")
        section._sectPr.append(page_numbering)
    page_numbering.set(qn("w:fmt"), "lowerRoman")
    page_numbering.set(qn("w:start"), "2")

    footer_paragraph = section.footer.paragraphs[0]
    footer_paragraph.clear()
    footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_paragraph.paragraph_format.first_line_indent = 0
    footer_paragraph.paragraph_format.space_before = Pt(0)
    footer_paragraph.paragraph_format.space_after = Pt(0)
    for field_type, value in (
        ("begin", None),
        ("instruction", " PAGE "),
        ("separate", None),
        ("text", "iii"),
        ("end", None),
    ):
        run = OxmlElement("w:r")
        if field_type in {"begin", "separate", "end"}:
            field_char = OxmlElement("w:fldChar")
            field_char.set(qn("w:fldCharType"), field_type)
            run.append(field_char)
        elif field_type == "instruction":
            instruction = OxmlElement("w:instrText")
            instruction.set(qn("xml:space"), "preserve")
            instruction.text = value
            run.append(instruction)
        else:
            text = OxmlElement("w:t")
            text.text = value
            run.append(text)
        footer_paragraph._p.append(run)


def transform_headings(doc) -> None:
    implementation_subsections = {
        "6.1": "5.11.1",
        "6.2": "5.11.2",
        "6.3": "5.11.3",
        "6.4": "5.11.4",
        "6.5": "5.11.5",
    }
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue

        if text.startswith("CHAPTER 6"):
            set_paragraph_text(paragraph, "5.11 IMPLEMENTATION AND INTEGRATION")
            paragraph.style = doc.styles["Heading 2"]
            continue
        if text.startswith("CHAPTER 7"):
            set_paragraph_text(paragraph, "CHAPTER 6\nSCHEDULE, TASKS AND MILESTONES")
            paragraph.style = doc.styles["Heading 1"]
            continue
        if text.startswith("CHAPTER 8"):
            set_paragraph_text(paragraph, "CHAPTER 7\nEXPERIMENTAL RESULTS AND DISCUSSION")
            paragraph.style = doc.styles["Heading 1"]
            continue
        if text.startswith("CHAPTER 9"):
            set_paragraph_text(paragraph, "CHAPTER 8\nSUMMARY AND FUTURE ENHANCEMENTS")
            paragraph.style = doc.styles["Heading 1"]
            continue
        if text == "REFERENCES":
            set_paragraph_text(paragraph, "CHAPTER 9\nREFERENCES")
            paragraph.style = doc.styles["Heading 1"]
            continue

        match = re.match(r"^([6])\.(\d+)\s+(.*)$", text)
        if match:
            old_number = f"{match.group(1)}.{match.group(2)}"
            if old_number in implementation_subsections:
                set_paragraph_text(
                    paragraph,
                    f"{implementation_subsections[old_number]} {match.group(3)}",
                )
                paragraph.style = doc.styles["Heading 3"]
                continue

        match = re.match(r"^([7-9])\.(\d+)\s+(.*)$", text)
        if match:
            chapter = int(match.group(1)) - 1
            set_paragraph_text(
                paragraph,
                f"{chapter}.{match.group(2)} {match.group(3)}",
            )
            paragraph.style = doc.styles["Heading 2"]


def update_text_and_front_matter(doc) -> None:
    for paragraph in doc.paragraphs:
        text = paragraph.text
        updated = text.replace("13 October 2026", "14 October 2026")
        updated = updated.replace("13 OCTOBER 2026", "14 OCTOBER 2026")
        updated = updated.replace("13 October, 2026", "14 October, 2026")
        updated = updated.replace("DHT20", "DHT22")
        if "\ufffd" in updated:
            updated = updated.replace("\ufffd", "—")
        if updated != text:
            set_paragraph_text(paragraph, updated)

        for run in paragraph.runs:
            if "Screenshots supplied from" in run.text:
                run.text = run.text.replace(
                    "Screenshots supplied from",
                    "Screenshot assets supplied with the project",
                )

        if text.startswith("This is to certify") or text.startswith(
            "This certificate is to certify"
        ):
            set_paragraph_text(
                paragraph,
                "This page is reserved for certification by the authorised guide "
                "and University officials. It does not constitute approval or "
                "certification unless and until the appropriate officials have "
                "reviewed and signed it.",
            )

    if not any("103 passed" in p.text for p in doc.paragraphs):
        verification_heading = next(
            (
                p
                for p in doc.paragraphs
                if "Verification strategy" in p.text
                or "Software verification" in p.text
            ),
            None,
        )
        if verification_heading is None:
            raise RuntimeError("Could not find the software verification section.")
        new_p = OxmlElement("w:p")
        verification_heading._p.addnext(new_p)
        from docx.text.paragraph import Paragraph

        paragraph = Paragraph(new_p, verification_heading._parent)
        paragraph.style = doc.styles["Normal"]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        paragraph.add_run(
            "The maintained backend test suite was run from the project root "
            "during this report preparation: 103 tests passed with one "
            "non-failing Pydantic v2 configuration deprecation warning "
            "(166.29 seconds). This is automated backend test evidence; it is "
            "not evidence that live Supabase connectivity, device firmware, "
            "sensor calibration, or farm-wide model accuracy was tested."
        )

    for table in doc.tables:
        if (
            table.rows
            and [cell.text.strip() for cell in table.rows[0].cells]
            == ["Figure", "File", "Interface evidence"]
        ):
            for figure_number, row in enumerate(table.rows[1:], start=5):
                row.cells[0].text = str(figure_number)


def set_field_update(doc) -> None:
    settings = doc.settings._element
    update_fields = settings.find(qn("w:updateFields"))
    if update_fields is None:
        update_fields = OxmlElement("w:updateFields")
        settings.append(update_fields)
    update_fields.set(qn("w:val"), "true")


def add_table(doc, headers: list[str], rows: list[list[str]], caption: str) -> None:
    caption_paragraph = doc.add_paragraph()
    caption_paragraph.style = doc.styles["Caption"]
    caption_paragraph.paragraph_format.keep_with_next = True
    caption_match = re.fullmatch(r"Table (\d+) — (.+)", caption)
    if caption_match:
        caption_paragraph.add_run("Table ")
        for field_type, value in (
            ("begin", None),
            ("instruction", " SEQ Table \\* ARABIC "),
            ("separate", None),
            ("text", caption_match.group(1)),
            ("end", None),
        ):
            run = OxmlElement("w:r")
            if field_type in {"begin", "separate", "end"}:
                field_char = OxmlElement("w:fldChar")
                field_char.set(qn("w:fldCharType"), field_type)
                run.append(field_char)
            elif field_type == "instruction":
                instruction = OxmlElement("w:instrText")
                instruction.set(qn("xml:space"), "preserve")
                instruction.text = value
                run.append(instruction)
            else:
                text = OxmlElement("w:t")
                text.text = value
                run.append(text)
            caption_paragraph._p.append(run)
        caption_paragraph.add_run(f" — {caption_match.group(2)}")
    else:
        caption_paragraph.add_run(caption)

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for cell, heading in zip(table.rows[0].cells, headers):
        cell.text = heading
    for row_values in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row_values):
            cells[index].text = value
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for row_index, row in enumerate(table.rows):
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.first_line_indent = 0
                paragraph.paragraph_format.space_after = Pt(2)
                paragraph.paragraph_format.line_spacing = 1
                for run in paragraph.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(8.5)
                    if row_index == 0:
                        run.bold = True
    for cell in table.rows[0].cells:
        shading = OxmlElement("w:shd")
        shading.set(qn("w:fill"), "EDEDED")
        cell._tc.get_or_add_tcPr().append(shading)
    doc.add_paragraph()


def add_appendices(doc) -> None:
    table_number = 1 + max(
        (
            int(match.group(1))
            for paragraph in doc.paragraphs
            if (match := re.search(r"\bTable\s+(\d+)\b", paragraph.text))
        ),
        default=0,
    )

    def start_appendix(title: str) -> None:
        heading = doc.add_heading(title, level=1)
        heading.paragraph_format.keep_with_next = True
        heading.paragraph_format.page_break_before = True

    def paragraph(text: str) -> None:
        doc.add_paragraph(text, style="Normal")

    def table(headers: list[str], rows: list[list[str]], caption: str) -> None:
        nonlocal table_number
        add_table(doc, headers, rows, f"Table {table_number} — {caption}")
        table_number += 1

    start_appendix("APPENDIX J\nREQUIREMENT-TO-IMPLEMENTATION TRACEABILITY")
    paragraph(
        "This appendix links representative requirements to evidence in the "
        "checked-in application and identifies whether that evidence is source "
        "code, automated tests, team-reported deployment information, or an "
        "unmeasured operational property. A source route or configuration value "
        "is not by itself proof of a successful live deployment."
    )
    table(
        ["ID", "Requirement", "Implementation evidence", "Verification boundary"],
        [
            ["FR-01", "Serve the farm dashboard in a browser.", "FastAPI dashboard route returns the dashboard template at /.", "Automated backend suite passed; live browser behaviour depends on runtime configuration."],
            ["FR-02", "Provide an annotation workspace.", "The /annotator route serves the dataset-management interface.", "Route and dataset APIs are covered by automated tests; formal usability testing is not measured."],
            ["FR-03", "Accept images for mushroom analysis.", "The /api/v1/predict upload workflow validates and processes still images.", "Automated upload-analysis tests passed; independent farm performance is not measured."],
            ["FR-04", "Screen images for visible contamination.", "A separate contamination route and model path are configured.", "The candidate model is not promoted; do not treat candidate scores as production performance."],
            ["FR-05", "Read image-linked farm history.", "Dashboard history reads configured Supabase REST records.", "Live Supabase availability and credentials are environment-dependent; not verified by the unit-test run."],
            ["FR-06", "Keep local annotations and source archives traceable.", "Dataset, image, class, annotation revision, and review-event records are persisted locally.", "Dataset API tests passed; original archives are retained separately from working files."],
            ["FR-07", "Require human review for object labels.", "Review states include confirmed, confirmed-negative, uncertain, rejected, skipped, and unknown.", "Tests cover state transitions; empty labels alone remain unknown."],
            ["FR-08", "Export only explicitly reviewed items.", "Reviewed-dataset preview and creation routes gate eligibility on review state.", "Automated dataset workflow tests passed; the export does not start training."],
            ["FR-09", "Avoid exact-duplicate split leakage.", "Candidate preparation groups exact duplicates and reports split diagnostics.", "The contamination candidate validation reports zero exact, detected near-duplicate, and source-group leakage."],
            ["FR-10", "Preserve production weights during experiments.", "Candidate outputs are written under separate candidate directories.", "Saved metadata confirms production checkpoint files were not modified."],
            ["NFR-01", "Reject malformed or oversized image requests.", "Upload limits and image decoding checks are implemented in the inference routes.", "Automated invalid-input and upload-limit tests passed."],
            ["NFR-02", "Provide secure secret handling.", "Credentials are loaded from environment configuration rather than report artifacts.", "No secret values are included; a full deployment security assessment is outside this dissertation."],
            ["NFR-03", "Support small-screen dashboard use.", "Responsive layout rules exist in the browser application.", "Formal usability and cross-device acceptance results are not measured."],
            ["NFR-04", "Provide calibrated sensor data.", "Team reports a DHT22 farm setup; sensor calibration artefacts are not present.", "Calibration accuracy and data continuity are not measured."],
        ],
        "Requirements and evidence traceability",
    )
    paragraph(
        "The traceability matrix distinguishes implementation evidence from "
        "acceptance evidence. The automated test result demonstrates that the "
        "repository's tested code paths ran successfully under the test "
        "environment; it does not establish external-service uptime, sensor "
        "calibration, commercial readiness, or model generalization."
    )

    start_appendix("APPENDIX K\nAPPLICATION API CATALOG")
    paragraph(
        "The API patterns below are derived from the FastAPI routers in "
        "backend/app/api. The dashboard inference endpoints are distinct from "
        "the local dataset-management APIs. The base prefix is configurable "
        "for some routers; route availability does not imply external "
        "credentials or devices are available."
    )
    table(
        ["Method", "Route pattern", "Purpose and notes"],
        [
            ["GET", "/", "Serve the browser dashboard."],
            ["GET", "/annotator", "Serve the Annotation Studio interface."],
            ["GET", "/api/v1/dashboard/history", "Return image-backed observations and associated dashboard history."],
            ["GET", "/api/v1/dashboard/live", "Return current configured dashboard readings; depends on data configuration."],
            ["GET", "/api/v1/dashboard/camera-config", "Return camera configuration for the browser."],
            ["GET", "/api/v1/dashboard/camera-stream", "Proxy configured camera stream data; connectivity is deployment-dependent."],
            ["POST", "/api/v1/predict", "Analyze an uploaded still image with the configured mushroom detector."],
            ["POST", "/api/v1/predict-contamination", "Analyze an uploaded image using the separate contamination screening path."],
            ["POST", "/api/v1/predict-url", "Fetch and analyze a remote image URL after input validation."],
            ["POST", "/api/v1/predict-contamination-url", "Fetch a remote image and use the contamination detection path."],
            ["POST", "/api/v1/predict-stream-frame", "Capture a JPEG frame from a configured HTTP(S) stream for inference."],
            ["GET", "/api/v1/dashboard/annotated-observations/{filename}", "Serve a locally saved annotated observation image."],
            ["POST", "/api/v1/datasets/inspect", "Inspect an archive before explicit import."],
            ["POST", "/api/v1/datasets/{inspection_id}/import", "Import a previously inspected archive into the local dataset manager."],
            ["GET", "/api/v1/datasets/{dataset_id}/images", "List dataset images with optional category/review filters."],
            ["PUT", "/api/v1/datasets/images/{image_id}/annotations", "Save manual box annotations and review state."],
            ["POST", "/api/v1/datasets/images/{image_id}/review", "Change review status and append review history."],
            ["GET", "/api/v1/datasets/images/{image_id}/annotation-history", "Read prior annotation revisions."],
            ["GET", "/api/v1/datasets/{dataset_id}/reviewed-dataset-preview", "Preview confirmed positive/negative export eligibility and warnings."],
            ["POST", "/api/v1/datasets/{dataset_id}/create-reviewed-dataset", "Create a persistent version only after explicit confirmation."],
            ["GET", "/api/v1/datasets/{dataset_id}/validate", "Return structural checks for a local dataset."],
            ["GET", "/api/v1/health", "Return the health route; the effective prefix follows application configuration."],
        ],
        "Representative API route inventory",
    )
    paragraph(
        "The dashboard also contains legacy growth-analysis and frame-processing "
        "routes. These routes are retained code, not evidence that growth "
        "measurement is a validated current project deliverable. Notification "
        "registration endpoints similarly do not prove that push delivery is "
        "configured or active."
    )

    start_appendix("APPENDIX L\nAUTOMATED TEST INVENTORY AND INTERPRETATION")
    paragraph(
        "The complete backend test command was executed from the repository "
        "root on 14 October 2026. It completed with 103 passed tests and one "
        "non-failing Pydantic v2 deprecation warning in backend/app/core/config.py. "
        "The table describes the checked-in test modules and broad coverage "
        "areas; it does not claim a separately measured pass count for each "
        "module."
    )
    table(
        ["Test module", "Coverage area", "Interpretation"],
        [
            ["test_health.py", "Health endpoint response.", "Automated endpoint behaviour."],
            ["test_datasets_api.py", "Archive inspection/import, manual annotations, review states, history, validation, and export safety.", "Local API and workflow tests; not live cloud verification."],
            ["test_mycofield.py", "MycoField alert, device, notification preference, and agent APIs.", "API behaviour; push delivery remains disabled/unverified."],
            ["test_alerts_api.py", "Alert evaluation, persistence, and response behaviour.", "Local service/API behaviour."],
            ["test_upload_analysis.py", "Still-image upload validation and model-result handling.", "Automated inference-route tests, often using controlled inputs or mocks."],
            ["test_live_camera_detection.py", "Camera-frame capture and image inference path.", "Does not prove a physical camera is online."],
            ["test_training_workflow.py", "Candidate training input validation and workflow safeguards.", "Does not retrain or promote production models."],
            ["test_external_dataset_inventory.py", "Dataset inventory and validation tooling.", "Structural data checks, not semantic label certification."],
            ["test_maturity_dataset.py", "Legacy maturity dataset handling.", "Historical prototype coverage; not current growth-model evidence."],
            ["test_mushroom_detection_candidate.py", "Mushroom candidate evaluation workflow.", "Candidate comparison behaviour; farm metrics remain unavailable."],
            ["test_mushroom_detector_regression.py", "Regression checks for mushroom detector behaviour.", "Automated regression assertions do not replace independent field evaluation."],
            ["test_contamination_candidate.py", "Contamination candidate and evaluation safeguards.", "Candidate remains not promoted; no verified-negative farm evaluation."],
            ["test_detector_error_metrics.py", "Detection matching and error metric calculations.", "Annotation-relative error counts depend on label quality."],
        ],
        "Backend test modules and scope",
    )
    paragraph(
        "Test execution does not cover every requirement in the same way. "
        "Database operations in API tests may use temporary/local SQLite "
        "databases. Requests to Supabase, camera devices, and external model "
        "services are not equivalent to running the complete farm deployment. "
        "A separate end-to-end demonstration should record redacted service "
        "configuration, a real farm image, the returned inference output, and "
        "the selected checkpoint."
    )

    start_appendix("APPENDIX M\nMODEL AND DATA REPRODUCIBILITY RECORD")
    paragraph(
        "This appendix records reproducibility facts from saved candidate "
        "metadata and dataset reports. Dataset metrics are reproduced as "
        "reported by the local evaluation artefacts and remain relative to "
        "their supplied annotations."
    )
    table(
        ["Task", "Dataset facts", "Split (train/val/test)", "Training record"],
        [
            ["Mushroom detection", "555 images; 8,243 in-bounds boxes; one-class mushroom detection.", "388 / 83 / 84", "YOLO11n candidate, 10 epochs, 512 px, batch 1, seed 42; initialized from the recorded production checkpoint."],
            ["Contamination detection", "742 labelled images; 786 boxes; 665 empty-label images remain unknown; zero confirmed negatives.", "520 / 111 / 111", "YOLO11n candidate, 10 epochs, 512 px, batch 1, seed 42; initialized from yolo11n.pt."],
        ],
        "Candidate dataset and training records",
    )
    table(
        ["Model record", "Precision", "Recall", "mAP@0.50", "mAP@0.50:0.95", "Selection"],
        [
            ["Mushroom baseline, test", "0.7966", "0.7404", "0.8104", "0.4776", "Recorded baseline; retained."],
            ["Mushroom candidate, test", "0.8023", "0.6441", "0.7496", "0.4147", "Not selected; lower recall and mAP."],
            ["Contamination candidate, validation", "0.7817", "0.7221", "0.7099", "0.5959", "Validation result only."],
            ["Contamination candidate, test", "0.8867", "0.8270", "0.8771", "0.6590", "Not promoted; not farm accuracy."],
        ],
        "Model metrics by task and evaluation split",
    )
    paragraph(
        "For the mushroom detector, 84 test images contain 1,194 supplied "
        "annotations. At confidence 0.25 and matching IoU 0.50, the baseline "
        "diagnostic recorded 840 matched boxes, 183 unmatched predictions, and "
        "354 unmatched annotations; the candidate recorded 779 matches, 182 "
        "unmatched predictions, and 415 unmatched annotations. These are "
        "annotation-relative counts, not manually verified false detections "
        "or misses."
    )
    paragraph(
        "For contamination, the held-out test diagnostic recorded 96 matched "
        "boxes, 15 unmatched predictions, and 27 unmatched annotations across "
        "111 images at confidence 0.25 and match IoU 0.50. Of those 111 test "
        "images, 107 were in the older production checkpoint's training split. "
        "Production-baseline comparison on this clean test set, verified "
        "negative performance, semantic label correctness, and actual-farm "
        "generalization are all NOT MEASURED. The candidate was not promoted."
    )
    table(
        ["Parameter or safeguard", "Recorded value / treatment", "Limit"],
        [
            ["Model family", "Ultralytics YOLO11n for saved candidate runs.", "Exact production checkpoint must be verified on the demo system."],
            ["Image size", "512 px for the two cited 10-epoch candidate runs.", "Runtime inference settings may differ from training settings."],
            ["Training seed", "42; deterministic flag recorded for candidate run.", "A seed does not remove data or annotation bias."],
            ["Mushroom inference filters", "Application source defines support-model and scene-filter confidence constants.", "Constants describe code paths, not calibrated operating points."],
            ["Contamination production threshold", "Configured detector confidence threshold 0.50; review threshold 0.10.", "Not promoted candidate scores must not be described as production threshold validation."],
            ["Model promotion", "Candidate outputs remain separate; saved metadata says production checkpoint was not modified.", "Promotion requires independent, representative, reviewed farm evaluation."],
        ],
        "Reproducibility and deployment boundary",
    )
    paragraph(
        "Before a repeat experiment, preserve the exact dataset manifest, "
        "dataset hash, checkpoint hash, class map, Ultralytics version, full "
        "training arguments, random seed, and evaluation output. Compare "
        "baseline and candidate on the same untouched test set, then separately "
        "evaluate on independently collected, reviewed farm images with "
        "confirmed clean negatives."
    )

    start_appendix("APPENDIX N\nPROPOSED INDEPENDENT FARM-VALIDATION PROTOCOL")
    paragraph(
        "The repository does not contain a sufficiently independent, "
        "semantically verified farm evaluation set. The following is a "
        "prospective protocol for a future study, not a description of work "
        "already completed. It is designed to address the present evidence "
        "gaps: training/test overlap, absence of confirmed clean negatives, "
        "uncertain contamination semantics, and missing sensor/device "
        "calibration records."
    )
    paragraph(
        "The independent sampling unit should be the cultivation bag or "
        "cultivation location, not an individual augmented image. Where "
        "several images or time points are captured from the same bag, all "
        "related images should remain in a single partition. The held-out farm "
        "set should be collected after the candidate checkpoint and operating "
        "thresholds have been frozen. A manifest should record capture date, "
        "camera, room or site identifier, image source, bag/group identifier, "
        "lighting notes, and whether the item is a positive, confirmed "
        "negative, or unresolved sample."
    )
    table(
        ["Stage", "Required action", "Evidence to retain", "Completion boundary"],
        [
            ["1. Define intended use", "Agree what visible target the model is intended to localize and how the result will be used by a human.", "Signed target definition, class policy, and intended operating context.", "Do not call a visual box a biological diagnosis."],
            ["2. Freeze the candidate", "Record checkpoint hash, software version, input size, confidence threshold, and matching rule before accessing the held-out set.", "Immutable run manifest and configuration snapshot.", "No threshold tuning on the held-out set."],
            ["3. Collect independent data", "Sample across bags/locations and relevant operating conditions; include verified clean examples.", "Image manifest, grouping IDs, dates, camera/site context, and consent/ownership record.", "No duplicate or same-bag group overlap with training data."],
            ["4. Review ground truth", "Have qualified reviewers label positive regions and explicitly confirm negatives; adjudicate disagreements.", "Reviewer IDs, status history, notes, adjudication outcome, and empty-label rationale.", "Unknown or ambiguous examples remain excluded from negative denominators."],
            ["5. Partition at group level", "Separate training/validation/test by cultivation group and source, with the final test kept untouched.", "Split manifest and duplicate/near-duplicate report.", "No group leakage across partitions."],
            ["6. Evaluate once", "Report precision, recall, F1, mAP at stated IoU thresholds, and counts on each stratum.", "Per-image predictions, matched boxes, unmatched predictions/labels, and summary tables.", "State the exact evaluator and annotation caveats."],
            ["7. Review operational errors", "Inspect false alarms on verified clean images and missed positives with farm reviewers.", "Categorized error log by lighting, occlusion, growth stage, and appearance.", "Unmatched predictions are not called false positives until visually verified."],
            ["8. Decide promotion", "Compare with the existing production model on the same untouched independent set and review deployment risks.", "Signed decision record with evidence and rollback checkpoint.", "Promotion is separate from training and dataset export."],
        ],
        "Independent farm-validation stages",
    )
    paragraph(
        "The future study should report the number of independent cultivation "
        "groups as well as the number of images, because many correlated frames "
        "from a few bags do not provide the same evidence as observations from "
        "many independent bags. If the sample remains small, uncertainty should "
        "be shown with counts and confidence intervals rather than an "
        "unqualified accuracy claim. No numerical acceptance threshold is "
        "specified here; it should be agreed with project stakeholders before "
        "test evaluation and documented before candidate results are inspected."
    )

    start_appendix("APPENDIX O\nANNOTATION SEMANTICS AND QUALITY CONTROL")
    paragraph(
        "The object-detection target must be operationally defined before "
        "additional labels are created. The current reviewed contamination "
        "export is a one-class task named contamination, but the semantic "
        "correctness of every historical box has not been measured. A valid "
        "YOLO coordinate is not evidence that the pictured texture represents "
        "the intended biological condition."
    )
    table(
        ["Review state", "Required interpretation", "Dataset treatment"],
        [
            ["confirmed", "Reviewer accepts one or more valid boxes for the defined target.", "Eligible positive; requires a non-empty valid annotation."],
            ["confirmed_negative", "Reviewer has inspected the image and explicitly confirms that the target is absent.", "Eligible negative; represented by an empty label file."],
            ["draft", "Annotation work has begun but is not complete.", "Excluded."],
            ["uncertain", "Visual evidence or target definition is insufficient for a reliable decision.", "Excluded pending adjudication."],
            ["rejected", "Image or label is unsuitable for the reviewed dataset.", "Excluded, with reason retained where supplied."],
            ["skipped", "Reviewer deferred the image without making a label judgement.", "Excluded."],
            ["unknown", "No explicit review decision is available; an empty file alone is not a negative.", "Excluded."],
        ],
        "Review-state semantics and export eligibility",
    )
    paragraph(
        "A future annotation guide should define the smallest visible region to "
        "box, whether the box should include surrounding substrate, how to "
        "handle occluded or diffuse boundaries, and what visual evidence "
        "qualifies as the target. If the image only supports a symptom-like "
        "appearance but not a biological diagnosis, the class label should "
        "describe the visible appearance rather than assert a pathogen or "
        "cause. The current report therefore uses the qualified term "
        "contamination-labelled region and does not claim laboratory-confirmed "
        "disease identification."
    )
    paragraph(
        "Quality control should sample annotations from every reviewer, source "
        "archive, and image condition. A second reviewer can independently "
        "label a subset; disagreements should be adjudicated and recorded, not "
        "silently overwritten. Useful measurements include status agreement "
        "for positive/negative/unknown decisions and box overlap agreement "
        "using a declared IoU rule. The project has stored review and revision "
        "history to support this process, but inter-annotator agreement has "
        "not yet been calculated."
    )
    paragraph(
        "Classification directory names remain source metadata. For example, "
        "a folder label such as Healthy or Single_Infected does not establish "
        "where a detection box should be placed. The annotation interface "
        "preserves that source label while the reviewer separately assigns "
        "the detection class and review state. This separation prevents a "
        "classification label from being treated as object-level localization."
    )

    start_appendix("APPENDIX P\nPROPOSED OPERATIONAL ACCEPTANCE AND REPEATABILITY CHECKS")
    paragraph(
        "This appendix lists a repeatable operational verification sequence "
        "for a future demonstration or deployment review. It is deliberately "
        "labelled proposed because the backend unit-test run is not a "
        "substitute for physical-device, live-cloud, or farm-site verification. "
        "The sequence should be completed with the exact deployment "
        "configuration and with credentials redacted from all evidence."
    )
    table(
        ["Check", "Procedure", "Record", "Current status"],
        [
            ["Application startup", "Start Uvicorn with the intended environment and verify startup and health response.", "Application version, start time, health output, and configuration names (not secret values).", "Backend suite passed; live deployment acceptance is not recorded."],
            ["Dashboard and annotator", "Open / and /annotator in the target browser; inspect desktop and narrow-screen layout.", "Browser/version, viewport, screenshot, and navigation issues.", "UI screenshots exist; formal usability study is not measured."],
            ["Still-image inference", "Use one source image with a known checkpoint; preserve the input, result JSON, and annotated output.", "Checkpoint hash, task, image dimensions, confidence threshold, response time, and returned detections.", "Automated upload-analysis tests passed; a fresh end-to-end farm run is not in this report."],
            ["Invalid image handling", "Submit unsupported, corrupt, oversized, and excessive-pixel inputs.", "HTTP status, safe error response, log identifier, and confirmation no partial result was persisted.", "Automated invalid-input paths are covered; confirm target environment limits."],
            ["Cloud history", "Request a redacted live history sample from the configured Supabase project.", "Record count, page window, image-link availability, and retrieval timestamp.", "Not verified by the unit-test run."],
            ["Camera stream", "Capture a frame from the physical stream endpoint and run the selected detector.", "Stream endpoint type (redacted), frame capture success, timeout, and image result.", "Physical stream connectivity is not consistently verified."],
            ["Sensor reading", "Compare displayed temperature and humidity against a reference instrument.", "Sensor model, calibration record, reference reading, timestamp, and difference.", "Sensor calibration is not measured."],
            ["Annotation export", "Review one positive, one confirmed negative, and one unknown image; preview and inspect the exported labels.", "Review history, class map, split manifest, empty-label semantics, and validator output.", "Local workflow is implemented; a particular live acceptance run is not recorded here."],
            ["Candidate rollback", "Confirm candidate training writes only to a unique candidate directory and production path remains unchanged.", "Before/after checkpoint hashes, output directory, and explicit promotion decision.", "Saved candidate metadata reports production weights unchanged."],
            ["Network failure", "Disconnect or deny access to an external service and confirm the UI/API presents a non-success error state.", "Status code, user-facing message, log, and recovery behaviour.", "Service-specific live failure testing is not claimed."],
        ],
        "Proposed operational acceptance checklist",
    )
    paragraph(
        "An operational run should be considered reproducible only when the "
        "inputs, model, image dimensions, thresholds, software environment, "
        "and output records can be traced. The report's existing test result "
        "covers automated backend tests; the remaining status values above "
        "separate existing implementation evidence from future live checks "
        "rather than presenting the proposed checklist as completed work."
    )


def write_formatting_spec() -> None:
    FORMATTING_SPEC.write_text(
        "\n".join(
            [
                "Grovan Vision AI dissertation formatting specification",
                "Reference: supplied sriram_final_docx.docx (format and structure only).",
                "Measured reference layout: 8.5 x 11 in (US Letter); three Word sections; "
                "top/bottom margins 1.0 in; left 1.5 in; right 1.0 in; header/footer "
                "distance 0.5 in; single black page border.",
                "Typography: Times New Roman body 12 pt; justified body copy; 1.5 line "
                "spacing; first-line indent approximately 0.3 in. Heading 1: 14 pt bold, "
                "blue #365F91, centered, 24 pt before. Heading 2: 13 pt bold, blue "
                "#4F81BD, 10 pt before. Heading 3: 12 pt bold, blue #4F81BD.",
                "Captions: Times New Roman 9 pt bold, blue #4F81BD, centered.",
                "Tables: centered, grid borders, light-gray #EDEDED bold header row, "
                "Times New Roman 9 pt cell text, repeating header, rows kept together.",
                "Pagination: cover unnumbered; preliminary matter lower-case Roman; "
                "main chapters Arabic starting at 1. Page numbers use Word PAGE fields.",
                "Indexing: Word TOC and figure/table lists are fields and must be "
                "refreshed in Word after content or pagination changes.",
                "Visual distinction: the supplied VIT logo and screenshots are reused "
                "only where already present in project materials; no reference-project "
                "content or identity is reproduced.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError(f"Dissertation source is missing: {SOURCE}")
    doc = Document(SOURCE)
    update_section_layout(doc)
    set_preliminary_pagination(doc)
    format_styles(doc)
    transform_headings(doc)
    update_text_and_front_matter(doc)
    format_tables(doc)
    add_appendices(doc)
    set_field_update(doc)

    doc.core_properties.title = "Grovan Vision AI: Smart Mushroom Analytics"
    doc.core_properties.subject = "MSc Artificial Intelligence and Machine Learning dissertation"
    doc.core_properties.author = "Gunachandar Deenadayalan"
    doc.core_properties.keywords = (
        "mushroom detection, contamination screening, YOLO11, dataset review, farm monitoring"
    )
    doc.save(OUTPUT)
    write_formatting_spec()
    print(f"Created: {OUTPUT}")
    print(f"Formatting specification: {FORMATTING_SPEC}")


if __name__ == "__main__":
    main()
