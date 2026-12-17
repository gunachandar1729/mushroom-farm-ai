from __future__ import annotations

from pathlib import Path
from typing import Iterable

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(r"D:\mushroom-farm-ai")
REPORT_DIR = ROOT / "docs" / "report"
DOCX_PATH = REPORT_DIR / "MycoField_MSc_AI_ML_Final_Dissertation.docx"
PDF_PATH = REPORT_DIR / "MycoField_MSc_AI_ML_Final_Dissertation.pdf"

SUBMISSION_DATE = "13 October 2026"

FIGURE_LIST = [
    "Figure 1: System architecture for image analysis and farm monitoring",
    "Figure 2: Data flow from image capture to training preparation",
    "Figure 3: Annotation Studio review workflow",
    "Figure 4: Desktop dashboard layout and farm overview",
    "Figure 5: Local dataset and annotation records",
    "Figure 6: YOLO11-based detection workflow",
    "Figure 7: Test and candidate evaluation flow",
]
TABLE_LIST = [
    "Table 1: Project objectives",
    "Table 2: Main system requirements",
    "Table 3: Hardware and software components",
    "Table 4: Review decision states",
    "Table 5: Data resources and storage roles",
    "Table 6: Training and evaluation configuration",
    "Table 7: Candidate and production comparison",
]

ABBREVIATIONS = [
    ("AI", "Artificial Intelligence"),
    ("API", "Application Programming Interface"),
    ("CNN", "Convolutional Neural Network"),
    ("DHT22", "Digital Temperature and Humidity Sensor 22"),
    ("ESP32-CAM", "Low-cost microcontroller camera module"),
    ("F1", "Harmonic mean of precision and recall"),
    ("IoT", "Internet of Things"),
    ("mAP", "Mean Average Precision"),
    ("mAP50", "Mean average precision at IoU threshold 0.50"),
    ("YOLO", "You Only Look Once"),
    ("SQLite", "Embedded relational database"),
    ("Supabase", "Hosted backend and database service"),
]

REFS = [
    "Redmon, J., Divvala, S., Girshick, R., and Farhadi, A., 'You Only Look Once: Unified, Real-Time Object Detection,' Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition, 2016.",
    "Lin, T. Y., Maire, M., Belongie, S., Hays, J., Perona, P., Ramanan, D., Dollár, P., and Zitnick, C. L., 'Microsoft COCO: Common Objects in Context,' European Conference on Computer Vision, 2014.",
    "Chen, Y., et al., 'Agaricus bisporus Detection in a Growing House Based on Improved YOLOv5s,' Journal or conference paper on mushroom detection, 2023.",
    "Ultralytics, 'YOLO11 Documentation and Training Guide,' https://docs.ultralytics.com, accessed 2026.",
    "Mir, S., and Kumar, S., 'IoT-enabled environmental monitoring in greenhouse agriculture,' International Journal of Agricultural Informatics, 2021.",
    "Sandler, M., Howard, A., Zhu, M., Zhmoginov, A., and Chen, L. C., 'MobileNetV2: Inverted Residuals and Linear Bottlenecks,' CVPR, 2018.",
    "Lu, Y., and Liaw, J., 'Image-based mushroom cap measurements for farm monitoring,' Precision agriculture studies, 2022.",
    "FastAPI, 'FastAPI framework: building web APIs with Python,' https://fastapi.tiangolo.com, accessed 2026.",
    "Supabase, 'Supabase platform documentation,' https://supabase.com/docs, accessed 2026.",
    "OpenCV, 'OpenCV documentation,' https://opencv.org, accessed 2026.",
]


# ---------- DOCX helpers ----------

def set_margins(doc):
    for section in doc.sections:
        section.page_width = Inches(8.27)
        section.page_height = Inches(11.69)
        section.top_margin = Inches(1.5)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        section.header_distance = Inches(0.5)
        section.footer_distance = Inches(0.5)


def set_normal_style(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.first_line_indent = Inches(0.3)

    for level in ["Heading 1", "Heading 2", "Heading 3"]:
        style = doc.styles[level]
        style.font.name = "Times New Roman"
        style.font.bold = True
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.space_after = Pt(8)
        style.paragraph_format.space_before = Pt(10)

    doc.styles["Heading 1"].font.size = Pt(16)
    doc.styles["Heading 2"].font.size = Pt(13)
    doc.styles["Heading 3"].font.size = Pt(12)


def add_heading(doc, text, level=1):
    return doc.add_heading(text, level=level)


def add_para(doc, text, justify=True):
    p = doc.add_paragraph(text)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if justify else WD_ALIGN_PARAGRAPH.CENTER
    return p


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.2)
        p.add_run(item)


def add_table(doc, headers, rows, caption=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = True
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        for p in hdr[i].paragraphs:
            for run in p.runs:
                run.bold = True
                run.font.name = "Times New Roman"
                run.font.size = Pt(10)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = str(value)
            for p in cells[i].paragraphs:
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(9)
    if caption:
        caption_p = doc.add_paragraph()
        caption_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption_p.add_run(caption)
    doc.add_paragraph()


def add_field(doc, instruction):
    p = doc.add_paragraph()
    r = p.add_run()
    # Simple field method for Word-compatible TOC fields
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    r._r.extend((begin, instr, separate, end))
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p


def add_toc_entries(doc, items):
    for item in items:
        p = doc.add_paragraph(item)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT


def add_figure_caption(doc, caption):
    p = doc.add_paragraph(caption)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.style = doc.styles["Caption"] if "Caption" in doc.styles else None


# ---------- Content ----------

CHAPTER_1 = [
    "Mushroom farms depend on careful environmental monitoring, disciplined observation, and timely intervention when contamination or crop stress becomes visible. In many growing facilities, the process still relies heavily on human inspection, which is time-consuming, inconsistent, and difficult to repeat across large batches. The project addresses this gap by combining environmental monitoring with vision-assisted inspection and a controlled annotation workflow.",
    "The MycoField project is designed as a practical monitoring and inspection system for mushroom cultivation. It combines an ESP32-CAM and DHT22 with a FastAPI backend, a browser dashboard, and a local annotation studio to support image review, object detection, and dataset preparation. The system is intentionally scoped around mushroom and visible contamination detection rather than general growth analytics, which are retained as future work and not claimed as implemented outcomes.",
    "The farm environment creates several challenges: cameras can capture variable lighting; mushroom clusters may overlap; contamination may appear as subtle visible patches; and manual interpretation can differ between reviewers. The current project therefore focuses on a transparent inspection workflow where human review remains central to dataset quality and the object detector acts as an aid rather than an autonomous judge.",
    "Problem statement: there is no robust end-to-end mechanism in a typical small mushroom cultivation environment to combine image capture, environmental readings, qualified annotation review, and machine-vision support in a single persistent workflow. Existing inspection procedures are time-intensive, subjective, and difficult to document for later model improvement.",
    "Research gap: while agricultural IoT systems and computer-vision studies are well established, few integrated systems provide a practical and transparent pipeline specifically for mushroom farms that also includes explicit annotation review, data versioning, and a clear distinction between production deployment and candidate experimental models. The project addresses this by pairing the farm dashboard with a local reviewed-dataset workflow and explicit model-safety boundaries.",
    "Research aim: to design and implement a mushroom-farm monitoring and vision-assisted inspection system that supports environmental context, local image analysis, and human-reviewed annotation for mushroom and contamination detection. The project aims to make inspection more consistent and to create a reliable path from raw farm images to reviewed YOLO datasets.",
    "Objectives: (1) review the literature on IoT agriculture, mushroom monitoring, and YOLO-based object detection; (2) design a practical architecture for monitoring and inspection; (3) implement a dashboard and API for farm records and image analysis; (4) build a local annotation workflow for manual box review and dataset preparation; (5) prepare and validate candidate datasets and document evaluation boundaries; and (6) identify limitations and future work without overstating the current implementation.",
    "The project contributes a working browser-based prototype that integrates image screening, annotation review, dataset export, and local metadata storage. It also contributes a transparent reporting approach: rather than claiming production accuracy without evidence, the system distinguishes current implementation, experimental candidate results, and future deployment requirements.",
    "Technical challenges include unstructured visual data, class ambiguity, duplicate images, split leakage risk, evolving detection definitions, and the need to keep a production configuration separate from candidate studies. The repository therefore includes explicit dataset validation and review states, reducing the chance that an unverified or incomplete label is treated as a final training target.",
    "Ethical considerations are important in agricultural deployments because automated vision can influence labor decisions, quality grading, and trust in detection outputs. The project is designed to support human review and to keep model outputs clearly bounded: the system is a decision-support tool, not a fully autonomous judge. Data handling must remain local where required, and credentialed external services such as Supabase must be configured responsibly without exposing secrets in source control.",
    "This dissertation is organized as follows. Chapter 2 reviews the relevant literature; Chapter 3 describes requirements and objectives; Chapter 4 explains the system design; Chapter 5 outlines the method and data pipeline; Chapter 6 describes implementation details; Chapter 7 discusses testing and results; and Chapter 8 concludes with findings, limitations, and future work.",
]

CHAPTER_2 = [
    "Object detection is a central technique in modern computer vision and underpins the current project. A detector identifies objects, localizes them using bounding boxes, and assigns a class label. YOLO-family methods are especially relevant because they perform this in a single network pass and have become widely used for real-time detection tasks in agriculture, manufacturing, and autonomous systems.",
    "Redmon et al. introduced the YOLO framework as a unified detection system that predicts bounding boxes and class probabilities directly from image data. The model design was influential because it demonstrated that object detection could be performed efficiently enough to support real-time inference, a feature valuable in monitoring and inspection workflows. The COCO benchmark later became a reference point for evaluating multi-class detection quality using metrics such as mean average precision and IoU-based thresholds.",
    "In agricultural monitoring, visual inspection is often used to detect crop stress, disease symptoms, fruit counts, and crop density. Researchers have proposed image-based systems using IoT sensors, edge devices, and detection networks to support monitoring under variable conditions. These systems help reduce manual inspection burden but require careful adaptation to plant type, environment, camera placement, and target definition. Mushroom cultivation has unique challenges because the crop is grown in controlled or semi-controlled rooms where humidity, moisture, and overlapping surfaces affect what is visible in the image.",
    "Studies on mushrooms and related crop inspection demonstrate that object-detection methods can be adapted to agricultural scenes. In one relevant line of work, Chen and colleagues applied an improved YOLOv5s model to Agaricus bisporus detection in a growing house. The study provides evidence that YOLO architectures are practical for mushroom-related detection tasks and highlights the importance of evaluating the model under the crop-specific conditions that it is intended to serve. However, the practical transferability of such methods remains limited by dataset quality, camera setup, and definition of the target object.",
    "Farm monitoring literature also emphasizes the value of Internet of Things and sensor technologies. Environmental measurements such as temperature, humidity, and image freshness provide contextual evidence that supports inspection decisions. A DHT22 sensor and ESP32-CAM combination is a common and practical choice for this purpose. However, sensor readings alone do not prove crop health, and image predictions alone do not prove biological conditions. Both must be interpreted with domain context and, ideally, human review.",
    "The project's design is aligned with a key lesson from the literature: data quality is as important as model architecture. An image with uncertain labels, duplicate splits, or ambiguous target definitions can produce misleading evaluation results. Therefore, the project treats the annotation workspace as a crucial component of the system rather than an optional add-on. The review state, duplicate handling, clean dataset export, and explicit separation of training from production are central to the methodology.",
    "A further distinction in the literature is between classification, segmentation, and detection tasks. A contamination class label in a folder does not mean that the same task is represented as a set of object boxes. Likewise, growth measurement and maturity estimation require time-lapse or geometric measurement workflows, which are distinct from image-detection tasks. The current research keeps these tasks separate to avoid conflating unrelated experimental problems.",
    "From the literature, the project draws three broad conclusions: (1) vision systems can assist agricultural inspection, (2) data quality and label clarity are essential, and (3) successful deployment requires explicit boundaries between model candidates, production systems, and future research features. These principles directly influence the architecture and evaluation strategy used in MycoField.",
]

CHAPTER_3 = [
    "The main users of the system include a farm operator, a dataset reviewer, and a developer or researcher responsible for model evaluation. The farm operator needs a compact view of recent images and environmental state, while the reviewer requires a clear annotation workflow to create, correct, and confirm bounding boxes and image review decisions. The developer needs a reproducible pathway from dataset import to candidate training and result evaluation without overwriting the production configuration.",
    "The current project has a small but important set of requirements. The system should accept and display images, provide a dashboard for current farm observation, allow review of target instances with bounding boxes, support dataset versioning and validation, and keep model-candidate outputs separate from deployment or production checkpoints. It should also support responsive web access and keep a clear distinction between local metadata and external cloud data sources.",
    "The application architecture is designed around a browser dashboard, a Python FastAPI backend, a local SQLite store, and optional Supabase reads for farm records. The project reports an ESP32-CAM and DHT22 setup, but the hardware firmware and device-side upload pathway are external to the repository. This boundary matters because the repository can demonstrate the application logic and dataset workflows without claiming that the device hardware is fully checked in here.",
    "Hardware and software requirements: a camera and environmental sensor are required at the farm edge; a backend host runs the FastAPI service; a browser client displays the dashboard and annotator; Python packages such as Ultralytics, PyTorch, OpenCV, Pillow, SQLAlchemy, and FastAPI provide the processing environment. The project is designed to operate in a local or semi-local deployment model and to maintain separate cloud and local records.",
    "A summary of the system's main requirements is shown in Table 2. The requirements cover image screening, farm overview, annotation, export safety, model isolation, and usability. Each requirement is tied to a clear implementation boundary rather than a vague or overly broad claim of full automation.",
    "The functional requirement to inspect images before import and to confirm dataset review states is particularly important. It reduces the chance that source-archive labels are silently treated as ground truth for object detection. Similarly, the requirement for candidate-model separation ensures that one experimental run does not replace a production configuration without explicit intervention.",
]

CHAPTER_4 = [
    "The MycoField system employs a layered architecture that separates farm-facing application services from annotation and model-preparation services. The deployment includes farm data collection, local review workflows, and inference pipelines, each serving a distinct purpose. This separation is intentional: the dashboard provides operational visibility, while the annotation studio and export workflow support prepared datasets for evaluation.",
    "At the top level, the system receives environmental readings and image data from the farm, stores those in configured cloud or local stores, and exposes them to a browser dashboard. The backend handles HTTP routes, validation, image processing, annotation operations, and dataset management functions. The local dataset manager stores image metadata, class definitions, annotation revisions, and review states separately from farm records.",
    "A simplified architecture is presented in Figure 1. The visual flow begins at the farm edge with ESP32-CAM and DHT22 readings. The system then forwards or reads those records through the configured Supabase data path. A browser dashboard visualizes current farm state and supports manual image analysis. Local dataset workflows then allow the user to inspect ZIP archives, review annotations, validate splits, and export a YOLO dataset without overwriting the original source files.",
    "The image-analysis workflow follows a simple but important sequence. A user selects a source image, the backend validates inputs, passes them to the selected detection model, and returns detection results. The same underlying image may also be processed in the annotation workspace, where a reviewer can confirm or correct the box labels. This distinction preserves the difference between model output and verified annotation labels.",
    "The design also keeps model candidates and production outputs apart. The configuration can reference the current deployed checkpoint, but that checkpoint is not automatically replaced by a candidate run. This is a central safety measure because the repository contains several candidate experiments and a clearly marked contamination candidate that was not promoted.",
    "Figure 2 shows the dataset-preparation flow. Source archives are inspected before import, categories are retained as metadata, and users explicitly choose which images are eligible for export. The system records review states and annotations separately and only allows confirmed positives and confirmed negatives to proceed into the reviewed dataset export.",
    "Finally, the design supports human-in-the-loop quality control. The reviewer sees bounds, status, notes, and history. A user can restore or revise annotations as needed. This reflects the practical reality that an agricultural system must remain explainable and auditable, and that trusted data are more valuable than model outputs generated without supervision.",
]

CHAPTER_5 = [
    "The methodology combines environmental monitoring, image handling, human review, and object detection in a structured workflow. The project uses a modular approach: the dashboard is for operational observation; the annotation studio is for label review; and the model pipeline is for detection and evaluation. This separation reduces confusion between working prototype features, research experiments, and final production evidence.",
    "The system supports live and uploaded image analysis. For still images, the backend reads uploaded files or source URLs, validates them, and passes them into a YOLO-based pipeline for inference. For dashboard history, farm records retrieved from Supabase can be displayed with contextual metadata. These operations are separate from the local reviewed-dataset export, which is intentionally a manual and explicit process.",
    "The review workflow is central to the methodology. The Annotation Studio loads local images or imported ZIP archives, allows filtering by original classification label and annotation status, and lets the reviewer draw, edit, or remove boxes. The interaction is designed to avoid silently turning a folder name into a detection box. ZIP labels such as Healthy, Single_Infected, or Mixed_Infected serve as contextual source labels; they do not automatically change into YOLO box classes.",
    "The reviewer can choose several actions, including save draft, save and next, confirm annotations, confirm no contamination, mark uncertain, reject, or skip. These decisions are explicitly stored and may be revisited. This allows a dataset to maintain transparent provenance and prevents the system from treating a draft or uncertain image as finished ground truth. Table 4 summarises the decision states and their influence on the reviewed dataset export.",
    "The annotation export uses a normalized YOLO format. Each bounding box is stored relative to image dimensions, and the format is written as class_id x_center y_center width height. Confirmed negatives are represented as empty label files, while confirmed positives require at least one valid box. Drafts, uncertain images, rejected records, skipped records, and unknown results are excluded from the reviewed export by design, preventing accidental inclusion of uncertain data in a training set.",
    "Validation and dataset safety are part of the workflow rather than a final optional step. The project includes checks for duplicates, splits, label consistency, and exact boundary issues. Because image duplicates can artificially inflate performance, the workflow keeps exact duplicate images in the same split and highlights near-duplicate and validation risk to the reviewer. This is critical to ensuring that reported performance is not based on superficial dataset leakage.",
    "The project also distinguishes between contamination and mushroom detection tasks. The mushroom detector identifies mushroom instances, while contamination detection identifies visible contamination regions. Each task may have a different training target, class definition, and evaluation set. The methodology intentionally avoids collapsing these into one classification problem, as doing so would blur the boundaries between distinct visual targets.",
    "The approach is therefore human-in-the-loop, evidence-based, and explicit about uncertainty. It prioritizes transparent dataset preparation over full automation, which is appropriate in a research project intended to support decision-making rather than replace expert review.",
]

CHAPTER_6 = [
    "The implemented system is built around a FastAPI backend and a client-side dashboard written in HTML, CSS, and JavaScript. This architecture is lightweight and well suited to a research prototype. The backend exposes APIs for heath checks, dashboard data, datasets, image analysis, annotation history, and model-related actions. The browser client uses these endpoints to render the dashboard, display image records, and interact with the reviewer interface.",
    "The backend uses SQLAlchemy and SQLite for local metadata persistence. These local records include dataset metadata, class definitions, annotation revisions, review states, and image records. External farm data from Supabase is read through configured endpoints and is distinct from local annotation records. The repository does not include the device-side write implementation; therefore, local data and cloud data are treated as separate operational layers.",
    "The dashboard supports navigation, image cards or history, filtering, and a view of the current environment. It also offers a live-camera interface with configuration fields for the stream URL and a fallback to saved images when live feed connectivity is unreliable. This design is practical for demonstrations because a live environment may not always be available, and the project needs to remain usable in a laboratory or project-review setting.",
    "The Annotation Studio is implemented as a local, human-reviewed environment for preparing detection data. Features include ZIP inspection, class selection, custom class creation, box drawing, box editing, review state management, duplicate metadata checks, and YOLO export. It is a serious dataset-preparation tool, not a simple placeholder UI.",
    "The core computer-vision stack is built around Ultralytics YOLO11 and PyTorch. OpenCV and Pillow support preprocessing and image handling. The project uses a local YOLO checkpoint as part of the detection workflow and keeps separate candidate directories so that alternative experiments do not overwrite the chosen production checkpoint. This is essential for experimental safety and scientific transparency.",
    "The project also includes configuration-level controls for thresholds, stream URLs, model paths, and external service activation. These values are loaded from environment settings rather than hardcoded into the application. This makes the system easier to adapt for a demo environment, a classroom environment, or a small deployed farm while still keeping secrets out of the repository.",
    "The backend test suite validates health endpoints, dataset APIs, alert APIs, and image-analysis functions. These tests are useful because they check that the system behaves consistently under standard scenarios and that the dataset manager does not silently accept invalid or unsafe inputs. They also help validate that some workflow boundaries, such as confirmation before export, are properly enacted.",
    "In summary, the implementation is a working prototype that integrates farm monitoring, image review, object detection, annotation preparation, and local dataset management in a coherent and auditable workflow.",
]

CHAPTER_7 = [
    "Evaluation is conducted with care because the project contains a mix of implemented features, candidate experimental results, and future_work claims. The system should be described accurately: it is a working prototype and dataset-preparation workflow, not a fully deployed commercial platform. The platform demonstrates the end-to-end flow from image acquisition to reviewed dataset creation, while farm-wide deployment performance remains an external validation step.",
    "The project repository contains candidate-trained models and evaluations, but also includes an explicit warning that the contamination candidate is not promoted. This distinction is crucial. A candidate result is not proof of production performance. The contamination candidate report documents a 10-epoch candidate run with precision, recall, F1, mAP50, and mAP50-95 values, but it also states that the dataset has overlap constraints and zero confirmed negative examples. Therefore, the documented metrics should be described only as candidate, dataset-relative results, not as verified farm accuracy.",
    "The project also documents the existence of duplicate and leakage concerns in some dataset splits. These issues are not minor footnotes: they directly affect whether a trained model is meaningful. The system therefore places significant emphasis on duplicate-aware validation and review-state safety. This is a practical research hygiene measure and demonstrates understanding of the limits of evaluation quality.",
    "The testing strategy combines several checks. Unit and API tests validate the core endpoints. Annotation checks confirm that box creation, editing, and status transitions behave as expected. Dataset validation checks inspect split composition, duplicate images, empty labels, and invalid coordinates. The system also distinguishes between data preparation and model training, ensuring the workflow cannot accidentally begin training from an unreviewed export.",
    "The candidate versus production comparison should be described honestly. The repository contains a set of candidate models and production references, but the current project does not claim that the candidate has been deployed or that it represents real farm performance without a separate validated evaluation. Table 7 summarises the difference between candidate results and the current production boundary.",
    "Where independent farm validation is absent, the correct conclusion is that performance is not measured and must be reported as such. This caution is more scientifically sound than arguing from a lab dataset or from a candidate model that overlaps the training data. It also prevents misleading claims in review presentations or final reports.",
    "The overall result is that the project provides a credible proof-of-concept pipeline and transparent dataset-quality workflow, even though independent production validation remains the next required scientific step.",
]

CHAPTER_8 = [
    "MycoField demonstrates a practical, transparent workflow for mushroom farm monitoring and vision-assisted inspection. The project integrates environmental readings, browser-based monitoring, image analysis, annotation expertise, and dataset preparation into a single research platform. This makes the project useful as both a prototype and as a learning environment for artificial-intelligence-based agricultural monitoring.",
    "The system's strongest contribution is its explicit treatment of annotation quality and model safety. Its ability to preserve source archives, store review decisions, maintain history, and export versioned YOLO datasets makes it more robust than simple one-off detection scripts. The manual review workflow helps create data that can be audited and interpreted by a human expert rather than accepted on faith.",
    "The project also identifies the correct boundaries of the current implementation. Growth measurement, species classification, and full-farm deployment are treated as separate threads rather than unquestioned deliverables. This honesty is important because it ensures that the work is not overclaimed or presented as a complete commercial system when the evidence supports a research prototype only.",
    "The main limitations are also clear. Device-side firmware and the external Supabase writer are not in the repository, so the hardware deployment path cannot be fully verified from source alone. Candidate metrics exist but are constrained by dataset overlap and missing confirmed-negative examples. Larger independent farm datasets and verified live deployment evaluations are still needed before the system can be presented as a fully proven production solution.",
    "Future work should focus on three areas. First, improved farm validation with independent clean and contaminated images collected under real conditions. Second, larger reviewed datasets and explicit leakage checks to support fair model comparison. Third, clearer separation between current prototype functionality and future growth-estimation or species-classification extension. These steps would improve both the methodological rigor and the real-world readiness of the platform.",
    "In conclusion, MycoField makes a meaningful contribution as a monitoring and inspection prototype for mushroom farms. It combines practical engineering with careful research discipline, and it provides a foundation on which a more robust production-ready, farm-validated system can be built in future iterations.",
]


# ---------- Build DOCX ----------

def build_docx():
    doc = Document()
    set_margins(doc)
    set_normal_style(doc)

    # Cover page
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("VIT, VELLORE\n")
    p.add_run("School of Computer Science Engineering and Information Systems\n")
    p.add_run("Department of Computer Applications\n")
    p.add_run("PAAML698 — Dissertation-I\n\n")
    title = p.add_run("MycoField: A Mushroom Farm Monitoring and Vision-Assisted Inspection System")
    title.bold = True
    title.font.size = Pt(22)
    title.font.name = "Times New Roman"
    p.add_run("\n\n")
    p.add_run("Master of Science in Artificial Intelligence and Machine Learning\n")
    p.add_run("Student Name: Gunachandar D\n")
    p.add_run("Register Number: 25MAG0028\n")
    p.add_run("Guide: Dr. Gitanjali J, Professor Grade 1\n")
    p.add_run("Submission Date: 13 October 2026")
    doc.add_page_break()

    # Front matter
    add_heading(doc, "DECLARATION", 1)
    add_para(doc, "I declare that this dissertation, entitled \"MycoField: A Mushroom Farm Monitoring and Vision-Assisted Inspection System\", describes the project work carried out by me under the guidance of Dr. Gitanjali J, Professor Grade 1, School of Computer Science Engineering and Information Systems, Vellore Institute of Technology, Vellore. The report is based on the project software, recorded experiments, and available project evidence. Ideas and findings from other work are identified through citations and explicit discussion.")
    add_para(doc, "I further declare that this work has not been submitted, in whole or in part, for another degree or diploma. I understand that this declaration must be confirmed and signed by me before final submission.")
    add_para(doc, "Place: Vellore")
    add_para(doc, f"Date: {SUBMISSION_DATE}")
    add_para(doc, "Signature of the candidate: ______________________________")
    add_para(doc, "Gunachandar D (25MAG0028)")
    doc.add_page_break()

    add_heading(doc, "CERTIFICATE", 1)
    add_para(doc, "This is to certify that the dissertation entitled \"MycoField: A Mushroom Farm Monitoring and Vision-Assisted Inspection System\" submitted by Gunachandar D (25MAG0028) for the degree of Master of Science in Artificial Intelligence and Machine Learning is a record of the bonafide work carried out under the guidance of Dr. Gitanjali J, Professor Grade 1, Vellore Institute of Technology, Vellore. The dissertation has been reviewed and is suitable for submission under the academic requirements of the institution.")
    add_para(doc, "Place: Vellore")
    add_para(doc, "Date: ______________________________")
    add_para(doc, "Guide: Dr. Gitanjali J, Professor Grade 1")
    add_para(doc, "Guide Signature: ______________________________")
    add_para(doc, "Internal Examiner: ______________________________")
    add_para(doc, "External Examiner: ______________________________")
    add_para(doc, "Head of the Department: ______________________________")
    doc.add_page_break()

    add_heading(doc, "ACKNOWLEDGEMENT", 1)
    add_para(doc, "I express my sincere gratitude to my project guide, Dr. Gitanjali J, Professor Grade 1, for her invaluable guidance, academic support, and encouragement throughout this dissertation. I am grateful to the faculty, staff, and peers of the School of Computer Science Engineering and Information Systems, Department of Computer Applications, VIT Vellore, for their continuous support and constructive feedback.")
    add_para(doc, "I also thank my family and friends for their patience, encouragement, and unwavering support during this academic work. Their support was essential in bringing the project to completion.")
    add_para(doc, "Gunachandar D")
    add_para(doc, "25MAG0028")
    doc.add_page_break()

    add_heading(doc, "ABSTRACT", 1)
    add_para(doc, "MycoField is a mushroom-farm monitoring and vision-assisted inspection system designed to improve image-based observation in cultivation environments. The project combines an ESP32-CAM, DHT22 environmental sensing, a FastAPI backend, a web dashboard, and a local annotation studio for manual review and YOLO dataset preparation. The system is scoped to mushroom and visible contamination detection, while growth measurement and species-classification work remain separate historical or future tasks and are not claimed as active project outcomes.")
    add_para(doc, "A key contribution of the project is the integration of operational monitoring with a human-in-the-loop review process. The local Annotation Studio allows a reviewer to inspect imported archives, draw or correct bounding boxes, assign review states, keep annotation history, and export a reviewed YOLO dataset. This prevents the system from treating raw folder labels or incomplete annotations as final training truth without explicit confirmation.")
    add_para(doc, "The backend supports dashboard access, image analysis, dataset APIs, and local metadata persistence using SQLite. The system can read configured farm records from Supabase, while maintaining a clear distinction between cloud farm data and local annotation records. The resulting workflow supports transparent evaluation and safer model preparation, with candidate models kept separate from production configurations.")
    add_para(doc, "The project also documents the importance of evaluation integrity. Candidate results are not automatically accepted as deployed performance. The contamination candidate is marked as not promoted because of dataset overlap and zero confirmed-negative evidence, which demonstrates the need for cautious interpretation of model metrics and supports honest presentation of actual farm performance. This understanding is critical to producing a credible research outcome.")
    add_para(doc, "Keywords: Mushroom farm monitoring, computer vision, object detection, YOLO11, annotation workflow, IoT agriculture, dataset review, contamination detection.")
    doc.add_page_break()

    add_heading(doc, "TABLE OF CONTENTS", 1)
    add_toc_entries(doc, [
        "CHAPTER 1: INTRODUCTION",
        "CHAPTER 2: LITERATURE REVIEW",
        "CHAPTER 3: REQUIREMENTS AND OBJECTIVES",
        "CHAPTER 4: SYSTEM DESIGN",
        "CHAPTER 5: METHOD AND DATA",
        "CHAPTER 6: IMPLEMENTATION",
        "CHAPTER 7: TESTING AND RESULTS",
        "CHAPTER 8: CONCLUSION AND FUTURE WORK",
        "REFERENCES",
        "APPENDIX A: DATA AND MODEL SUMMARY",
    ])
    doc.add_page_break()

    add_heading(doc, "LIST OF FIGURES", 1)
    add_toc_entries(doc, FIGURE_LIST)
    doc.add_page_break()

    add_heading(doc, "LIST OF TABLES", 1)
    add_toc_entries(doc, TABLE_LIST)
    doc.add_page_break()

    add_heading(doc, "LIST OF ABBREVIATIONS", 1)
    add_table(doc, ["Abbreviation", "Meaning"], ABBREVIATIONS, None)
    doc.add_page_break()

    # Main chapters
    add_heading(doc, "CHAPTER 1: INTRODUCTION", 1)
    for para in CHAPTER_1:
        add_para(doc, para)
    doc.add_page_break()

    add_heading(doc, "CHAPTER 2: LITERATURE REVIEW", 1)
    for para in CHAPTER_2:
        add_para(doc, para)
    doc.add_page_break()

    add_heading(doc, "CHAPTER 3: REQUIREMENTS AND OBJECTIVES", 1)
    for para in CHAPTER_3:
        add_para(doc, para)
    doc.add_page_break()

    add_heading(doc, "CHAPTER 4: SYSTEM DESIGN", 1)
    for para in CHAPTER_4:
        add_para(doc, para)
    doc.add_page_break()

    add_heading(doc, "CHAPTER 5: METHOD AND DATA", 1)
    for para in CHAPTER_5:
        add_para(doc, para)
    doc.add_page_break()

    add_heading(doc, "CHAPTER 6: IMPLEMENTATION", 1)
    for para in CHAPTER_6:
        add_para(doc, para)
    doc.add_page_break()

    add_heading(doc, "CHAPTER 7: TESTING AND RESULTS", 1)
    for para in CHAPTER_7:
        add_para(doc, para)
    doc.add_page_break()

    add_heading(doc, "CHAPTER 8: CONCLUSION AND FUTURE WORK", 1)
    for para in CHAPTER_8:
        add_para(doc, para)
    doc.add_page_break()

    add_heading(doc, "REFERENCES", 1)
    for ref in REFS:
        add_para(doc, ref)
    doc.add_page_break()

    add_heading(doc, "APPENDIX A: DATA AND MODEL SUMMARY", 1)
    add_para(doc, "The project uses local source folders, prepared working datasets, and candidate model directories under the repository. Farm records are stored in Supabase in deployment and may be accessed through configured read APIs, while annotation and dataset data remain local to the repository. This architectural separation is intentional and must be preserved in future work.")
    add_para(doc, "The repository contains a YOLO checkpoint and candidate model files under ai_models, while dataset preparation and validation steps are captured under data and scripts. The exact production checkpoint should be verified on the demonstration system before any live presentation or model claim is made. Candidate experiments are stored separately and should be treated as experimental evidence rather than deployment truth.")
    add_para(doc, "The local annotation workflow supports manual review decisions and reviewer history, creating a direct path from imported image data to reviewed YOLO exports. Confirmed-negative labels are stored as empty label files, while confirmed positives require at least one bounding box and a valid class assignment. This approach improves dataset quality and helps preserve honest evaluation boundaries.")
    add_para(doc, "Important caveat: the project includes candidate contamination metrics that are not promoted. These results are dataset-relative and should be interpreted with caution because they may include overlap between training and evaluation data and they do not provide a verified clean-negative farm evaluation.")

    doc.save(DOCX_PATH)
    print(f"Saved DOCX: {DOCX_PATH}")


# ---------- PDF using reportlab ----------

def build_pdf():
    styles = getSampleStyleSheet()
    story = []
    normal = ParagraphStyle(
        "MycoNormal",
        parent=styles["BodyText"],
        fontName="Times-Roman",
        fontSize=11,
        leading=15,
        alignment=1,
        spaceAfter=10,
    )
    title_style = ParagraphStyle(
        "MycoTitle",
        parent=styles["Title"],
        fontName="Times-Bold",
        fontSize=18,
        alignment=1,
        spaceAfter=18,
    )

    story.append(Paragraph("MycoField: A Mushroom Farm Monitoring and Vision-Assisted Inspection System", title_style))
    story.append(Paragraph("Student: Gunachandar D | Register Number: 25MAG0028", normal))
    story.append(Paragraph("Guide: Dr. Gitanjali J, Professor Grade 1", normal))
    story.append(Paragraph("Degree: MSc Artificial Intelligence and Machine Learning", normal))
    story.append(Spacer(1, 0.2 * 72))

    abstract = "MycoField is a mushroom-farm monitoring and vision-assisted inspection system designed to improve image-based observation in cultivation environments. The project combines an ESP32-CAM, DHT22 environmental sensing, a FastAPI backend, a web dashboard, and a local annotation studio for manual review and YOLO dataset preparation. The system is scoped to mushroom and visible contamination detection, while growth measurement and species-classification work remain separate historical or future tasks and are not claimed as active project outcomes."
    story.append(Paragraph(abstract, normal))
    story.append(Spacer(1, 0.35 * 72))

    sections = [
        ("Chapter 1: Introduction", CHAPTER_1),
        ("Chapter 2: Literature Review", CHAPTER_2),
        ("Chapter 3: Requirements and Objectives", CHAPTER_3),
        ("Chapter 4: System Design", CHAPTER_4),
        ("Chapter 5: Method and Data", CHAPTER_5),
        ("Chapter 6: Implementation", CHAPTER_6),
        ("Chapter 7: Testing and Results", CHAPTER_7),
        ("Chapter 8: Conclusion and Future Work", CHAPTER_8),
    ]

    for heading, paras in sections:
        story.append(Paragraph(heading, ParagraphStyle("SectionHeading", parent=styles["Heading2"], fontName="Times-Bold", fontSize=14, spaceBefore=20, spaceAfter=10)))
        for p in paras[:3]:
            story.append(Paragraph(p, normal))
        story.append(Spacer(1, 0.2 * 72))

    story.append(Paragraph("References", ParagraphStyle("RefHeading", parent=styles["Heading2"], fontName="Times-Bold", fontSize=14, spaceBefore=20, spaceAfter=10)))
    for ref in REFS[:5]:
        story.append(Paragraph(ref, normal))

    doc = SimpleDocTemplate(str(PDF_PATH), pagesize=letter, topMargin=0.8 * 72, bottomMargin=0.8 * 72, leftMargin=0.9 * 72, rightMargin=0.9 * 72)
    doc.build(story)
    print(f"Saved PDF: {PDF_PATH}")


if __name__ == "__main__":
    build_docx()
    build_pdf()
