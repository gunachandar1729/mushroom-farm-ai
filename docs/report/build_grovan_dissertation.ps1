$ErrorActionPreference = 'Stop'

$root = 'D:\mushroom-farm-ai'
$reportDir = Join-Path $root 'docs\report'
$outputPath = Join-Path $reportDir 'Grovan_Vision_AI_Smart_Mushroom_Analytics_MSc_Dissertation.docx'
$figDir = Join-Path $reportDir 'grovan_figures'
$diagramDir = Join-Path $reportDir 'diagrams'

$wdFormatXMLDocument = 12
$wdSectionBreakNextPage = 2
$wdPageBreak = 7
$wdCollapseEnd = 0
$wdAlignParagraphCenter = 1
$wdAlignParagraphJustify = 3
$wdFieldTOC = 13
$wdFieldSequence = 12
$wdHeaderFooterPrimary = 1
$wdPageNumberStyleArabic = 0
$wdPageNumberStyleLowercaseRoman = 2
$wdRelativeHorizontalPositionPage = 1

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$word.ScreenUpdating = $false
$doc = $word.Documents.Add()
$selection = $word.Selection

function Set-ParagraphStyle([string]$styleName) {
    $script:selection.Style = $script:doc.Styles.Item($styleName)
}

function Add-Text([string]$text, [string]$styleName = 'Normal', [int]$alignment = 3) {
    Set-ParagraphStyle $styleName
    $script:selection.ParagraphFormat.Alignment = $alignment
    if ($alignment -ne $script:wdAlignParagraphJustify) {
        $script:selection.ParagraphFormat.FirstLineIndent = 0
    }
    $script:selection.TypeText($text)
    $script:selection.TypeParagraph()
}

function Add-Heading([string]$text, [int]$level = 1) {
    Set-ParagraphStyle ("Heading " + $level)
    $script:selection.ParagraphFormat.KeepWithNext = $true
    $script:selection.TypeText($text)
    $script:selection.TypeParagraph()
}

function Add-PageBreak {
    $script:selection.InsertBreak($script:wdPageBreak)
}

function Add-Field([string]$code) {
    $range = $script:selection.Range
    $script:doc.Fields.Add($range, $script:wdFieldTOC, $code, $true) | Out-Null
    $script:selection.SetRange($script:doc.Content.End - 1, $script:doc.Content.End - 1)
}

function Add-Caption([string]$label, [string]$caption, [int]$position) {
    Set-ParagraphStyle 'Caption'
    $script:selection.ParagraphFormat.Alignment = $script:wdAlignParagraphCenter
    $script:selection.InsertCaption($label, " — " + $caption, '', $position, $false)
    $script:selection.TypeParagraph()
}

function Add-Table([string[]]$headers, [object[]]$rows) {
    $rowCount = $rows.Count + 1
    $colCount = $headers.Count
    $table = $script:doc.Tables.Add($script:selection.Range, $rowCount, $colCount)
    $table.Style = 'Table Grid'
    $table.AllowAutoFit = $true
    $table.AutoFitBehavior(2)
    $table.Rows.Item(1).HeadingFormat = $true
    $table.Rows.Item(1).Range.Bold = $true
    $table.Rows.Item(1).Range.Font.Color = 0xFFFFFF
    $table.Rows.Item(1).Shading.BackgroundPatternColor = 0x603A18
    $table.Range.Font.Name = 'Times New Roman'
    $table.Range.Font.Size = 9
    for ($c = 0; $c -lt $colCount; $c++) {
        $table.Cell(1, $c + 1).Range.Text = [string]$headers[$c]
    }
    for ($r = 0; $r -lt $rows.Count; $r++) {
        for ($c = 0; $c -lt $colCount; $c++) {
            $value = [string]$rows[$r][$c]
            $table.Cell($r + 2, $c + 1).Range.Text = $value
        }
    }
    $table.Range.ParagraphFormat.SpaceAfter = 2
    $table.Range.ParagraphFormat.SpaceBefore = 1
    $table.Rows.AllowBreakAcrossPages = $false
    $script:selection.SetRange($table.Range.End, $table.Range.End)
    $script:selection.TypeParagraph()
}

function Add-Figure([string]$path, [string]$caption, [double]$maxWidthInches = 6.1) {
    if (!(Test-Path -LiteralPath $path)) { throw "Required report image is missing: $path" }
    $script:selection.ParagraphFormat.Alignment = $script:wdAlignParagraphCenter
    $image = $script:selection.InlineShapes.AddPicture($path, $false, $true)
    $image.LockAspectRatio = -1
    $maxWidth = $maxWidthInches * 72
    if ($image.Width -gt $maxWidth) { $image.Width = $maxWidth }
    $script:selection.TypeParagraph()
    Add-Caption 'Figure' $caption 1
}

function Add-TableCaption([string]$caption) {
    Add-Caption 'Table' $caption 0
}

function Add-SectionBreak {
    $script:selection.InsertBreak($script:wdSectionBreakNextPage)
}

try {
    foreach ($section in $doc.Sections) {
        $section.PageSetup.PaperSize = 7
        $section.PageSetup.TopMargin = 108
        $section.PageSetup.BottomMargin = 72
        $section.PageSetup.LeftMargin = 72
        $section.PageSetup.RightMargin = 72
        $section.PageSetup.HeaderDistance = 36
        $section.PageSetup.FooterDistance = 36
    }
    $normal = $doc.Styles.Item('Normal')
    $normal.Font.Name = 'Times New Roman'
    $normal.Font.Size = 12
    $normal.ParagraphFormat.Alignment = $wdAlignParagraphJustify
    $normal.ParagraphFormat.LineSpacingRule = 1
    $normal.ParagraphFormat.LineSpacing = 18
    $normal.ParagraphFormat.SpaceAfter = 8
    $normal.ParagraphFormat.FirstLineIndent = 24
    foreach ($styleName in @('Heading 1','Heading 2','Heading 3')) {
        $style = $doc.Styles.Item($styleName)
        $style.Font.Name = 'Times New Roman'
        $style.Font.Color = 0x183A5D
        $style.ParagraphFormat.KeepWithNext = $true
        $style.ParagraphFormat.SpaceBefore = 12
        $style.ParagraphFormat.SpaceAfter = 6
    }
    $doc.Styles.Item('Heading 1').Font.Size = 16
    $doc.Styles.Item('Heading 1').Font.Bold = $true
    $doc.Styles.Item('Heading 2').Font.Size = 13
    $doc.Styles.Item('Heading 2').Font.Bold = $true
    $doc.Styles.Item('Heading 3').Font.Size = 12
    $doc.Styles.Item('Heading 3').Font.Bold = $true
    $doc.Styles.Item('Caption').Font.Name = 'Times New Roman'
    $doc.Styles.Item('Caption').Font.Size = 10
    $doc.Styles.Item('Caption').Font.Italic = $true
    $doc.Styles.Item('Caption').ParagraphFormat.KeepWithNext = $false

    # Cover page
    $selection.ParagraphFormat.Alignment = $wdAlignParagraphCenter
    $selection.ParagraphFormat.FirstLineIndent = 0
    $logo = $selection.InlineShapes.AddPicture((Join-Path $figDir 'vit_logo.jpg'), $false, $true)
    $logo.LockAspectRatio = -1
    $logo.Width = 88
    $selection.TypeParagraph()
    Add-Text 'VELLORE INSTITUTE OF TECHNOLOGY' 'Normal' $wdAlignParagraphCenter
    Add-Text 'SCHOOL OF COMPUTER SCIENCE ENGINEERING AND INFORMATION SYSTEMS' 'Normal' $wdAlignParagraphCenter
    Add-Text 'DEPARTMENT OF COMPUTER APPLICATIONS' 'Normal' $wdAlignParagraphCenter
    Add-Text 'PAAML698 — DISSERTATION-I' 'Normal' $wdAlignParagraphCenter
    Add-Text '' 'Normal' $wdAlignParagraphCenter
    Set-ParagraphStyle 'Title'
    $selection.Font.Name = 'Times New Roman'
    $selection.Font.Size = 24
    $selection.Font.Bold = $true
    $selection.Font.Color = 0x183A5D
    $selection.TypeText('GROVAN VISION AI: SMART MUSHROOM ANALYTICS')
    $selection.TypeParagraph()
    Add-Text 'A dissertation submitted in partial fulfilment of the requirements for the degree of' 'Normal' $wdAlignParagraphCenter
    Add-Text 'MASTER OF SCIENCE IN ARTIFICIAL INTELLIGENCE AND MACHINE LEARNING' 'Normal' $wdAlignParagraphCenter
    Add-Text 'Submitted by' 'Normal' $wdAlignParagraphCenter
    Add-Text 'GUNACHANDAR DEENADAYALAN' 'Normal' $wdAlignParagraphCenter
    Add-Text 'Registration Number: 25MAG0028' 'Normal' $wdAlignParagraphCenter
    Add-Text 'Under the supervision of' 'Normal' $wdAlignParagraphCenter
    Add-Text 'Dr. Gitanjali J, Professor Grade 1' 'Normal' $wdAlignParagraphCenter
    Add-Text 'Department of Computer Applications, SCORE' 'Normal' $wdAlignParagraphCenter
    Add-Text 'Vellore Institute of Technology, Vellore' 'Normal' $wdAlignParagraphCenter
    Add-Text 'Submission date: To be completed by the student' 'Normal' $wdAlignParagraphCenter

    Add-SectionBreak
    Add-Heading 'DECLARATION' 1
    Add-Text 'I hereby declare that the dissertation entitled “Grovan Vision AI: Smart Mushroom Analytics”, submitted for the award of the degree of Master of Science in Artificial Intelligence and Machine Learning in the Department of Computer Applications, School of Computer Science Engineering and Information Systems, Vellore Institute of Technology, Vellore, is a record of project work undertaken by me under the supervision of Dr. Gitanjali J, Professor Grade 1. The work, its limitations, and the supporting evidence are described to the best of my knowledge and are distinguished from future work and unverified deployment details.'
    Add-Text 'I further declare that this dissertation has not been submitted, either in part or in full, for the award of any other degree or diploma at this or another institution. All sources consulted are cited in the references. Any final declaration concerning originality and academic-integrity requirements remains subject to the University''s prescribed process.'
    Add-Text 'Place: Vellore' 'Normal' 0
    Add-Text 'Date: ____________________' 'Normal' 0
    Add-Text 'Student signature: ______________________________' 'Normal' 0
    Add-Text 'Gunachandar Deenadayalan | 25MAG0028' 'Normal' 0

    Add-PageBreak
    Add-Heading 'CERTIFICATE' 1
    Add-Text 'This is to certify that the dissertation entitled “Grovan Vision AI: Smart Mushroom Analytics”, submitted by Gunachandar Deenadayalan (25MAG0028) for the award of the degree of Master of Science in Artificial Intelligence and Machine Learning in the Department of Computer Applications, School of Computer Science Engineering and Information Systems, Vellore Institute of Technology, Vellore, is a record of work carried out under my supervision during the prescribed academic period.'
    Add-Text 'The certificate is provided as a submission template. It must be reviewed and signed only by the authorised guide and University officials; no approval or examination outcome is implied by this document.'
    Add-Text 'Place: Vellore' 'Normal' 0
    Add-Text 'Date: ____________________' 'Normal' 0
    Add-Text 'Project Guide: ______________________________' 'Normal' 0
    Add-Text 'Dr. Gitanjali J, Professor Grade 1' 'Normal' 0
    Add-Text 'Internal Examiner 1: _________________________' 'Normal' 0
    Add-Text 'Internal Examiner 2: _________________________' 'Normal' 0
    Add-Text 'Head of Department: _________________________' 'Normal' 0

    Add-PageBreak
    Add-Heading 'ACKNOWLEDGEMENT' 1
    Add-Text 'I express my sincere gratitude to my project guide, Dr. Gitanjali J, Professor Grade 1, Department of Computer Applications, SCORE, Vellore Institute of Technology, for academic guidance and review. I thank the faculty and staff of the School of Computer Science Engineering and Information Systems for the learning environment and institutional support provided during this work.'
    Add-Text 'I acknowledge the contributions of the project team and peers who supported discussion of the application workflow and farm-monitoring context. The implementation and evaluation described here are limited to the evidence available in the project repository and supplied Review 2 material; hardware and deployment details maintained outside the repository are explicitly identified as such.'
    Add-Text 'Finally, I thank my family for their encouragement throughout the project and preparation of this dissertation.'
    Add-Text 'Gunachandar Deenadayalan' 'Normal' 0
    Add-Text '25MAG0028' 'Normal' 0

    Add-PageBreak
    Add-Heading 'EXECUTIVE SUMMARY' 1
    Add-Text 'Grovan Vision AI: Smart Mushroom Analytics is an applied computer-vision and farm-monitoring proof of concept focused on mushroom detection, image-based contamination-region screening, and a human-reviewed dataset preparation workflow. The project brings image analysis and selected farm-history views into a browser dashboard supported by a FastAPI backend. The team reports an ESP32-CAM and DHT22 farm setup with Supabase storage for farm images and records. In the checked repository, the device firmware and device-side write client are not present; the backend contains Supabase read integrations. A separate local SQLite-backed dataset manager supports image records, box annotations, review history, and dataset revisions.'
    Add-Text 'The work treats mushroom detection and contamination detection as separate object-detection tasks. The mushroom candidate source contains 555 images and 8,243 in-bounds boxes after candidate preparation. It contains no background images, and the source annotations require semantic review. A recorded production-baseline evaluation reports precision 0.7966, recall 0.7404, mAP@0.50 0.8104, and mAP@0.50:0.95 0.4776. The 10-epoch candidate was not selected: its corresponding metrics were 0.8023, 0.6441, 0.7496, and 0.4147. Historical baseline training overlap cannot be ruled out.'
    Add-Text 'The contamination candidate was prepared from 742 labelled images and 786 boxes, split into 520/111/111 train/validation/test images. The 665 empty-label source images remain UNKNOWN; there are zero confirmed negatives. A candidate initialised from YOLO11n was trained for 10 epochs at 512-pixel input size, batch size 1, and seed 42. Test metrics were precision 0.8867, recall 0.8270, F1 0.8558, mAP@0.50 0.8771, and mAP@0.50:0.95 0.6590. These values measure agreement with supplied annotations, not independently verified biological contamination or farm accuracy. 107 of the 111 test images overlap the older production checkpoint training split. The candidate was not promoted and production checkpoints and thresholds remain unchanged.'
    Add-Text 'A principal contribution is the local Annotation Studio workflow: manual box creation and correction, explicit review states, history, structural validation, duplicate-aware split handling, and versioned YOLO export. Empty labels are not silently converted into negative ground truth; only explicitly confirmed positives and confirmed negatives are eligible for the reviewed export. Dataset creation does not automatically train a model.'
    Add-Text 'The project demonstrates integration potential, not a validated autonomous agronomic decision system. Independent farm performance, confirmed-negative false-positive behaviour, sensor calibration, contamination-label semantic quality, and longitudinal growth tracking are NOT MEASURED. Growth measurement, stage prediction, fixed-camera time-series analysis, and harvest-readiness prediction are outside the current validated scope.'
    Add-Text 'Keywords: mushroom detection; contamination screening; YOLO; annotation review; data leakage; IoT; FastAPI; SQLite; Supabase; farm monitoring.'

    Add-PageBreak
    Add-Heading 'TABLE OF CONTENTS' 1
    Add-Field 'TOC \o "1-3" \h \z \u'
    Add-PageBreak
    Add-Heading 'LIST OF FIGURES' 1
    Add-Field 'TOC \h \z \c "Figure"'
    Add-PageBreak
    Add-Heading 'LIST OF TABLES' 1
    Add-Field 'TOC \h \z \c "Table"'
    Add-PageBreak
    Add-Heading 'LIST OF ABBREVIATIONS AND SYMBOLS' 1
    Add-TableCaption 'Abbreviations and symbols'
    Add-Table @('Abbreviation','Meaning') @(
        @('AI','Artificial intelligence'), @('API','Application programming interface'),
        @('CEA','Controlled-environment agriculture'), @('CNN','Convolutional neural network'),
        @('CPU','Central processing unit'), @('DHT22','Digital temperature and humidity sensor; team-reported device model'),
        @('FN / FP','False negative / false positive'), @('F1','Harmonic mean of precision and recall'),
        @('GPIO','General-purpose input/output'), @('HTTP','Hypertext transfer protocol'),
        @('IoU','Intersection over Union'), @('IoT','Internet of Things'),
        @('mAP','Mean average precision'), @('NMS','Non-maximum suppression'),
        @('SQL','Structured query language'), @('SQLite','Embedded relational database engine'),
        @('Supabase','Hosted backend platform used here for farm records/image integration'),
        @('UI','User interface'), @('YOLO','You Only Look Once family of object detectors')
    )

    # Separate preliminary pagination from the Arabic chapter sequence.
    Add-SectionBreak

    # CHAPTER 1
    Add-Heading 'CHAPTER 1 — INTRODUCTION' 1
    Add-Heading '1.1 Background and context' 2
    Add-Text 'Mushroom cultivation is a controlled-environment activity in which the condition of the growing substrate, visible fruiting bodies, and temperature and humidity can influence day-to-day operational decisions. Observation is commonly performed by growers or staff inspecting shelves, bags, and image records. Repeated visual checks are informative but can be time-consuming and subjective, especially when images are captured under changing illumination, viewpoints, occlusion, and background conditions.'
    Add-Text 'Computer vision provides a means to locate objects and image regions and to present them for review. A detection model does not establish biological identity by itself: its output depends on the classes, box definitions, annotation quality, camera domain, and operating threshold. For a farm workflow, model output is best treated as a screening cue that assists a human operator rather than a diagnosis or an automatic instruction to discard a cultivation bag.'
    Add-Text 'Internet-connected camera and sensor systems can complement image analysis by making observations and environmental records available in a common interface. The present project is a software proof of concept that links uploaded-image inference, selected camera and environment views, cloud history, and a local annotation/development workflow. The scope is deliberately limited to the evidence actually implemented or documented.'
    Add-Heading '1.2 Problem statement' 2
    Add-Text 'The central problem is the lack of a single, evidence-aware workflow for reviewing mushroom images, screening visible regions, organising annotations, and presenting related farm observations. A detector trained on public or previously collected images may fail when the camera angle, substrate, lighting, fruiting stage, or local contamination appearance differs. Dataset errors create a second problem: missing labels, unreviewed empty labels, duplicated images across partitions, or inconsistent target definitions can make test metrics look more persuasive than the underlying evidence justifies.'
    Add-Text 'This project addresses the software workflow around that problem. It provides distinct mushroom and contamination inference paths, a browser dashboard and API, and a manual workspace for inspecting data and creating reviewed bounding boxes. The repository does not contain the device-side firmware or write client, and the available candidate evaluations do not establish independent farm accuracy. Therefore the dissertation evaluates a prototype and its dataset-development process, not a validated autonomous crop-management system.'
    Add-Heading '1.3 Motivation' 2
    Add-Text 'The work is motivated by three practical needs. First, a farm operator should be able to review a visual observation without manually locating every possible object in the full image. Second, model development requires a transparent path from source image to human-reviewed label to validated export. Third, evaluation must distinguish annotation-relative benchmark performance from performance on independent farm images. These needs motivate the inclusion of explicit review states, versioned export, and prominent interpretation limits in the report.'
    Add-Heading '1.4 Aim and objectives' 2
    Add-Text 'The aim is to develop and document a proof-of-concept smart mushroom analytics workflow that combines image-based object detection, farm-observation presentation, and human-reviewed dataset preparation.'
    Add-TableCaption 'Project objectives and evidence'
    Add-Table @('ID','Objective','Evidence / boundary') @(
        @('O1','Provide a browser-based interface and FastAPI services for mushroom-image review.','Dashboard and API routes exist; the report does not claim an always-on production service.'),
        @('O2','Support mushroom detection and separate contamination-region screening.','Distinct detector paths and evaluation records; biological accuracy is not established.'),
        @('O3','Build a manual annotation workflow for project datasets.','Box editing, explicit review state, history, validation, and YOLO export are documented.'),
        @('O4','Present relevant farm image and environment records where configured.','Team reports ESP32-CAM/DHT22/Supabase deployment; device writer is external to repository.'),
        @('O5','Evaluate candidate models with task-appropriate metrics and disclose limits.','Candidate results and test-overlap caveats are recorded; independent farm accuracy is NOT MEASURED.')
    )
    Add-Heading '1.5 Scope and exclusions' 2
    Add-Text 'Included: uploaded-image analysis, configured mushroom detector outputs, a separate contamination-screening route, image-backed observation history, selected camera/environment dashboard elements, local dataset import and inspection, manual bounding-box editing, explicit review status, annotation revision/history, structural checks, and YOLO-format dataset export. Project artifacts include model-candidate preparation and evaluation documentation.'
    Add-Text 'Excluded from validated results: continuous fixed-CCTV object tracking, per-bag identity tracking over days, growth measurement, stage classification, harvest-readiness prediction, yield prediction, confirmed sensor calibration, autonomous treatment recommendations, and independently validated contamination diagnosis. Historical species, disease, and maturity experiments are separate learning tasks and must not be merged into the current mushroom/contamination objectives.'
    Add-Heading '1.6 Stakeholders and intended use' 2
    Add-Text 'The primary user is a farm operator or reviewer who views observations and decides whether additional inspection is warranted. A dataset annotator creates or corrects boxes and explicitly records whether an image is positive, negative, uncertain, rejected, skipped, or still unknown. A model developer validates a prepared dataset, trains an isolated candidate, and compares metrics before any independent promotion decision. A supervisor or examiner reviews the traceability of the project evidence.'
    Add-Heading '1.7 Contributions' 2
    Add-Text 'The practical contribution is a connected but intentionally separated workflow: runtime inference is not conflated with annotation, annotation is not conflated with training, and training does not silently replace a production checkpoint. The reporting contribution is a task-specific account of dataset composition, split caveats, model metrics, cloud/local storage boundaries, and what remains unmeasured. The diagrams and Review 2 screenshots in this dissertation describe the project state represented by the supplied evidence; screenshot labels are not treated as independent experimental validation.'
    Add-Heading '1.8 Organisation of the dissertation' 2
    Add-Text 'Chapter 2 reviews relevant work on agricultural vision, object detection, mushroom monitoring, sensing, and data workflows. Chapter 3 specifies users, requirements, assumptions, and constraints. Chapter 4 describes the system architecture and data model. Chapter 5 explains the annotation, dataset, inference, training, and evaluation pipelines. Chapter 6 records implementation and integration decisions. Chapter 7 presents development planning, risk management, and software verification. Chapter 8 reports experimental results and their limitations. Chapter 9 summarises the contribution and proposes staged future work. Appendices provide interface evidence and concise technical reference material.'

    # CHAPTER 2
    Add-PageBreak
    Add-Heading 'CHAPTER 2 — LITERATURE SURVEY' 1
    Add-Heading '2.1 Review method and evidence limits' 2
    Add-Text 'This is a focused narrative survey based on the references supplied with the Review 2 project material and selected foundational detector/evaluation papers. It is not a systematic review: database search strings, screening counts, and a reproducible PRISMA-style selection protocol were not supplied. The survey therefore explains the design context and identifies gaps; it does not claim comprehensive coverage of all mushroom-vision research. Several supplied references lack full author or publication metadata and are explicitly flagged for verification in the bibliography.'
    Add-Heading '2.2 Computer vision in smart agriculture' 2
    Add-Text 'Agricultural vision systems transform images into detections, segmentations, or classifications that can support inspection and monitoring. The practical deployment problem is broader than choosing a network architecture. A system must define the target precisely, collect representative images, account for acquisition conditions, make output reviewable, and ensure that the evaluation partition reflects the intended use. In specialty-crop settings, image appearance may vary with cultivar, growth stage, substrate, camera pose, moisture, and illumination. A high aggregate score on a narrow image collection cannot establish robustness across these conditions.'
    Add-Text 'The mushroom-industry review in the supplied literature highlights a multi-disciplinary setting involving sensing, imaging, automation, and machine learning [7]. For the present work, the relevant implication is to separate the software components and report what each one actually measures. Environmental monitoring provides contextual readings; it does not validate a vision prediction. Similarly, a vision model that detects a box does not itself establish the biological status of the region.'
    Add-Heading '2.3 Object detection and evaluation' 2
    Add-Text 'Object detection predicts one or more class-labelled rectangular regions in an image. YOLO-family detectors formulate detection as a single network inference pipeline and have been widely used as a speed-oriented alternative to region-proposal pipelines [18]. Subsequent YOLO variants improve network and training designs; the project''s contamination candidate uses pretrained YOLO11n weights, while the precise production runtime configuration must be frozen and recorded for a final demonstration.'
    Add-Text 'A detection box is commonly represented by its centre coordinates and width and height. In normalized YOLO labels, x-centre, y-centre, width, and height are relative to image width and height. During evaluation, a prediction and ground-truth box may be matched when their Intersection over Union exceeds a threshold. Precision measures the share of emitted matched predictions; recall measures the share of reference boxes recovered. Average precision summarizes a precision–recall curve; mAP averages over classes and, in COCO-style reporting, may be aggregated over multiple IoU thresholds [19]. Metrics remain conditional on the test labels and matching protocol.'
    Add-Text 'Precision and recall express different error trade-offs. A higher confidence threshold typically reduces weaker detections but can omit objects; a lower threshold may increase both recall and false detections. The chosen operating point should be selected with task-specific error costs and verified negatives, not by inspecting one appealing example. Confidence values are model scores and are not calibrated probabilities unless a calibration procedure is separately established.'
    Add-Heading '2.4 Vision for mushroom monitoring' 2
    Add-Text 'Research in mushroom vision includes detection, segmentation, measurement, disease classification, and growth monitoring. A reported YOLOv5s-based Agaricus detector illustrates adaptation of an object detector to mushroom imagery [10]. Other studies consider cap measurement or segmentation, while newer datasets combine annotated oyster images with environmental context [8,9,12]. A RGB-D mushroom dataset and benchmark broadens the data modality beyond RGB [11]. These papers illustrate different targets and acquisition conditions; their results are not directly comparable unless labels, species, image domains, and test protocols align.'
    Add-Text 'The literature on oyster-mushroom time-lapse growth tracking [13] and multi-task segmentation/depth estimation [16] concerns temporal or geometric outcomes that require sequences, stable capture, and object identity across time. The current repository does not contain an independently validated bag-level temporal dataset. Accordingly, growth tracking is identified as future research rather than represented as an implemented result.'
    Add-Heading '2.5 Contamination and disease imagery' 2
    Add-Text 'Visible contamination screening is particularly sensitive to target definition. A box may represent a colony, a coloured region, a whole substrate bag, or an image-level suspected condition. Those are not interchangeable labels. A disease-classification dataset, a single-class contamination-box dataset, and a human-confirmed diagnosis answer different questions. Papers on mushroom disease classification [6,14] can inform data and model choices, but they do not establish the validity of the one-class `contamination` boxes in this project.'
    Add-Text 'The current project audit identified 665 empty-label contamination images whose original meaning is undocumented. The safe interpretation is UNKNOWN, not “clean”. The resulting candidate dataset contains no confirmed negatives, making false-positive behaviour on clean substrate unmeasured. Until target semantics and negatives are reviewed, benchmark scores should be described as agreement with supplied annotations only.'
    Add-Heading '2.6 IoT environmental monitoring and dashboards' 2
    Add-Text 'Mushroom-house monitoring studies commonly combine temperature and relative-humidity sensing with microcontrollers or network services [1–5]. Such measurements can support situational awareness, but an experimental report should distinguish sensor readings from calibrated reference measurements, and a dashboard display from verified continuous operation. Review 2 and the project checklist identify the team-reported hardware as ESP32-CAM and DHT22. A planning note elsewhere refers to DHT20; because the device firmware and physical wiring are outside this repository, the present report uses the Review 2/team-confirmed DHT22 description and flags the discrepancy for hardware evidence.'
    Add-Text 'Cloud storage and dashboards can make remote images and records accessible to reviewers. In this project, Supabase is configured for farm history/image retrieval in the backend, while the local SQLite-backed dataset manager stores annotation-oriented entities. These roles are deliberately distinguished: the presence of a cloud client in the repository does not prove that device-side writes, row-level policies, or storage retention have been independently verified.'
    Add-Heading '2.7 Comparative synthesis' 2
    Add-TableCaption 'Literature themes and relevance to the project'
    Add-Table @('Theme','Representative supplied work','Transferable insight','Project implication') @(
        @('Environmental sensing','Mushroom cultivation monitoring [1–5]','Temperature/humidity records help contextualize conditions.','Display as contextual readings; calibrate and document sensor path.'),
        @('Mushroom detection','YOLO-based Agaricus detection [10]','Detection is task- and domain-specific.','Keep mushroom boxes separate from disease/contamination classes.'),
        @('Measurement / segmentation','Cap measurement and watershed approaches [8,9]','Precise measurement requires suitable geometry and segmentation.','No validated size or growth measurement is claimed.'),
        @('Datasets / modalities','Mushroom RGB-D benchmark and oyster dataset [11,12]','Dataset composition and acquisition modality shape evaluation.','Document source, labels, splits, and camera-domain gaps.'),
        @('Temporal monitoring','Oyster cluster tracking and multi-task depth work [13,16]','Time-series identities and stable imagery are prerequisites.','Treat longitudinal tracking as future work.'),
        @('Disease classification','Deep-learning disease studies [6,14]','Image-level disease labels differ from localised boxes.','Do not reinterpret classification folders as detector labels.')
    )
    Add-Heading '2.8 Research gap and project position' 2
    Add-Text 'The focused survey suggests a gap between isolated models and a traceable farm-facing workflow. This project contributes a prototype that connects inference, selected farm records, and manual annotation/data export. Its main research limitation is not the absence of a sophisticated architecture; it is the lack of semantically reviewed, independently collected farm data that would allow a credible generalization claim. The project position is therefore methodological and integrative: make it possible to curate and assess candidate data without promoting an unverified model.'

    # CHAPTER 3
    Add-PageBreak
    Add-Heading 'CHAPTER 3 — REQUIREMENTS AND SPECIFICATION' 1
    Add-Heading '3.1 Operational problem formulation' 2
    Add-Text 'Let an input RGB image be I. A detector produces a set D = {(b_i, c_i, s_i)}, where b_i is a bounding box, c_i is a task-specific class, and s_i is a confidence-like score. The mushroom and contamination tasks use distinct data and model paths. The application renders the detections and may persist an annotated visual for review. The detector output is advisory: it does not classify cultivation health in a clinically or biologically validated sense, and it does not trigger an automatic farm intervention.'
    Add-Text 'The data-curation problem is to convert imported images into a versioned, reviewable object-detection dataset while preserving original inputs. For each image, annotation and review state are separate concerns. A set of boxes can be saved as a draft; an explicit reviewer action confirms a positive or negative. A boxless image with unknown review status remains unknown. Export eligibility is thus a function of explicit status and structural validity, not simply the presence or absence of a label file.'
    Add-Heading '3.2 Stakeholders and user requirements' 2
    Add-TableCaption 'Stakeholder needs and system responses'
    Add-Table @('Stakeholder','Need','System response','Limit') @(
        @('Farm operator','Review current images, visible detections, environment and history.','Dashboard, upload/inference paths and image-backed history.','Availability and device writing depend on external deployment configuration.'),
        @('Annotator','Create correct boxes and explicitly record image review.','Canvas/list editing, status transitions, notes, revisions and review history.','Human review quality is not automatically guaranteed.'),
        @('Model developer','Prepare valid splits, train candidates safely and compare results.','Dataset validator, manifests, candidate output locations and metric records.','No candidate is promoted by dataset export or training alone.'),
        @('Examiner / supervisor','Trace claims to evidence and understand limitations.','Documented architecture, tables, screenshots and explicit NOT MEASURED statements.','Some reference metadata and external hardware evidence need confirmation.')
    )
    Add-Heading '3.3 Functional requirements' 2
    Add-TableCaption 'Functional requirements and verification evidence'
    Add-Table @('ID','Requirement','Acceptance evidence / status') @(
        @('FR-01','Serve the dashboard and annotation interface in a browser.','Dashboard routes are defined; Review 2 interface screenshots supplied.'),
        @('FR-02','Accept supported image uploads and run mushroom analysis.','Backend inference path and result structure exist; final demo configuration must be frozen.'),
        @('FR-03','Keep contamination screening separate from mushroom detection.','Separate model path, threshold settings, and candidate evidence.'),
        @('FR-04','Import/inspect datasets without editing original archives.','Dataset manager stores working copies under its project data area.'),
        @('FR-05','Create, update and review normalized bounding boxes.','Annotation API and local SQLAlchemy entities support box state.'),
        @('FR-06','Record explicit review status and history.','Supported statuses, notes and review-event endpoints are documented.'),
        @('FR-07','Validate and export only reviewed data.','Preview and create-reviewed-dataset workflow excludes unresolved statuses.'),
        @('FR-08','Display image-backed cloud farm history when configured.','Supabase read integration; image checks and record view exist.'),
        @('FR-09','Avoid automatically changing production during candidate work.','Candidate-only output and explicit promotion boundary documented.')
    )
    Add-Heading '3.4 Non-functional requirements' 2
    Add-Text 'Correctness requires task-compatible labels, validation of box coordinates, visible errors for invalid data, and reproducible split manifests. Reliability requires stable API behaviour, bounded image processing, explicit timeouts for remote resources, and preservation of source data. Usability requires that review status be visible and that a user can distinguish a draft, confirmed positive, confirmed negative, uncertain, rejected, skipped, or unknown item. Maintainability benefits from separating API routing, model services, local dataset persistence, templates, and candidate-training scripts.'
    Add-Text 'Security and privacy requirements include keeping API keys in environment configuration rather than source files, not exposing credentials in screenshots, validating remote URLs and uploads, and applying appropriate cloud access policies. The dissertation does not constitute a security audit and does not certify deployed cloud policy. Performance is described qualitatively because no reproducible end-to-end latency or throughput benchmark is included in the verified evidence.'
    Add-Heading '3.5 Hardware and software environment' 2
    Add-TableCaption 'Known infrastructure and evidence boundary'
    Add-Table @('Component','Known project description','Evidence boundary') @(
        @('Camera / edge device','Team-reported ESP32-CAM used for farm image capture.','Firmware, wiring, capture interval, and device-side write code are outside this repository.'),
        @('Environment sensor','Review 2 identifies DHT22 temperature/humidity sensor.','Other planning notes say DHT20; verify physical module and firmware before final submission.'),
        @('Cloud services','Supabase records and image storage are configured for read paths.','Device-side writes and storage access policy are not independently inspected here.'),
        @('Web backend','Python FastAPI application with Uvicorn entry point and API routes.','Exact deployed host/version and live configuration should be recorded for presentation.'),
        @('Local dataset store','SQLAlchemy models use local SQLite by default.','This dataset/annotation store is distinct from cloud farm records.'),
        @('Vision models','YOLO-based mushroom and contamination inference/configuration.','Exact live checkpoint, image size, class order and confidence threshold must be frozen for demo.')
    )
    Add-Heading '3.6 Data requirements and assumptions' 2
    Add-Text 'Images must be decodable, tied to an identifiable dataset and task, and associated with a compatible label representation. Detection boxes must use valid normalized coordinates with positive dimensions and valid class IDs. Image-level category labels may be retained as metadata but cannot be converted into fabricated object boxes. Confirmed negatives must be explicitly reviewed and contain no boxes. In the present contamination source, the 665 empty-label examples do not meet that criterion and are excluded as unknown.'
    Add-Text 'The current split policy groups exact duplicates and detected perceptual/capture-like duplicates. This reduces measured leakage but does not prove independence at the level of cultivation bag, grow room, date, or farm cycle when those identifiers are unavailable. Farm validation must be separately collected and must not be replaced by an external public dataset.'
    Add-Heading '3.7 Constraints and success criteria' 2
    Add-Text 'Success for this phase means that the software workflow is demonstrable, annotations can be explicitly reviewed and exported, candidate evidence is reported by task, and limitations are not hidden. Success does not mean that the model has achieved production-grade contamination accuracy. A future operational readiness decision requires frozen model/configuration evidence, confirmed negative images, a semantically audited label set, independent farm testing, and documented hardware/cloud operation.'

    # CHAPTER 4
    Add-PageBreak
    Add-Heading 'CHAPTER 4 — SYSTEM DESIGN AND ARCHITECTURE' 1
    Add-Heading '4.1 Design overview' 2
    Add-Text 'The design is divided into an observation/runtime plane and a dataset-development plane. The runtime plane accepts image inputs, invokes a task-appropriate detector, returns structured detections and annotated imagery, and presents configured farm history. The dataset plane imports or inspects source images, stores working records locally, allows manual box editing and explicit review, validates a proposed dataset version, and exports a YOLO-compatible package. A separate candidate-training workflow consumes the exported dataset only after deliberate validation.'
    Add-Figure (Join-Path $diagramDir 'grovan_system_architecture.png') 'High-level architecture and external device/cloud boundary'
    Add-Text 'Figure 4.1 shows the application boundary. The team-reported edge setup is not drawn as a verified source-code component: the actual firmware and device writer are maintained outside the repository. Supabase is a cloud integration for farm records/images; SQLite is the default local store for dataset and annotation entities. Production and candidate model artifacts are intentionally separated.'
    Add-Heading '4.2 Data flow' 2
    Add-Figure (Join-Path $diagramDir 'grovan_data_flow.png') 'Runtime image-analysis flow and offline annotation/training workflow'
    Add-Text 'During runtime image analysis, a user supplies or selects an image. The API validates and decodes it, routes it to the appropriate model service, applies configured filtering and thresholds, and returns a prediction summary, boxes, diagnostics, and optionally an annotated image. Farm-history routes retrieve configured records and image URLs from Supabase. A cloud record is not automatically a model label.'
    Add-Text 'During offline curation, source files are copied or referenced in a managed working area, inspected, manually annotated, reviewed, validated, and previewed before a new version is created. The export includes labels, image files or paths, a data configuration, metadata, class mapping, split counts, and exclusions. Starting a training run and promoting its checkpoint are separate decisions.'
    Add-Heading '4.3 Use-case model' 2
    Add-Figure (Join-Path $diagramDir 'grovan_use_case.png') 'Actor groups and principal application use cases'
    Add-Text 'The use-case diagram is a role-oriented summary, not a claim that every action is restricted by a production authentication system. Farm operators inspect image-backed observations and request image screening. Dataset annotators create and review boxes and explicit states. Model developers prepare splits and evaluate candidates; any production promotion remains a separately authorised decision.'
    Add-Heading '4.4 Logical data model' 2
    Add-Figure (Join-Path $diagramDir 'grovan_data_model.png') 'Local dataset and annotation entities derived from SQLAlchemy models'
    Add-Text 'The local schema contains Dataset, DatasetImage, DatasetClass, ImageAnnotation, AnnotationProvenance, AnnotationRevision, AnnotationReviewEvent, and DatasetInspection entities. Dataset images, classes, box annotations, revisions, and review events are linked using declared foreign keys. An annotation provenance record is optional and keyed by its annotation. DatasetInspection may reference an imported dataset through a nullable foreign key. Supabase farm records are intentionally outside this local entity diagram.'
    Add-Heading '4.5 API and component boundaries' 2
    Add-Text 'FastAPI exposes dashboard HTML routes and versioned dataset routes. Dashboard routes serve the main page and annotator page. Dataset API operations include image listing and filtering, annotation statistics, annotation updates, review transitions, annotation and review history, reviewed-dataset preview, and confirmed version creation. Vision services handle image analysis; database dependencies provide local sessions; remote cloud retrieval is handled through configured Supabase settings. The precise live API contract should be compared with the deployed OpenAPI document before the viva.'
    Add-Heading '4.6 Storage and persistence design' 2
    Add-Text 'Local SQLite is configured as the default SQLAlchemy database for dataset-management records. The application''s farm dashboard has a separate Supabase integration for reading monitoring records and storage-backed images. Image files may be processed locally and mushroom-positive cloud images can be saved under the repository data/annotated_observations/ area. These are distinct persistence paths. The report does not claim that every cloud record is duplicated in SQLite or that annotation edits are synced to Supabase.'
    Add-Heading '4.7 Design decisions and trade-offs' 2
    Add-Text 'Manual annotation was selected over automatic pseudo-label generation because the project required auditable human review and the contamination target definition was uncertain. Versioned exports preserve original sources and avoid overwriting candidate data. Candidate-only training directories protect production checkpoints. Separate task models avoid mixing mushroom-presence boxes with contamination regions or image-level disease classes. These decisions increase curation effort but reduce silent semantic mixing and unintended deployment.'
    Add-Text 'The dashboard combines local inference and cloud history for operational convenience, but it also introduces network dependency, credential management, and freshness questions. The project''s bounded timeouts and image checks improve responsiveness, yet no measured service-level objective is claimed. For eventual mobile use, responsive rendering and tested touch interactions should be verified on target devices; the supplied Review 2 screenshots are desktop evidence and do not certify mobile behaviour.'

    # CHAPTER 5
    Add-PageBreak
    Add-Heading 'CHAPTER 5 — DATA, ALGORITHMS, AND PROCESSING PIPELINE' 1
    Add-Heading '5.1 End-to-end workflow' 2
    Add-Text 'The project workflow has four linked stages: acquisition or import, human/data processing, model inference or candidate training, and presentation/evaluation. At each transition, the system should retain enough metadata to identify the source, split, class mapping, and review state. The flow deliberately avoids treating a dashboard screenshot as a metric or an empty label as a negative.'
    Add-Heading '5.2 Image acquisition and preprocessing' 2
    Add-Text 'The runtime API accepts supported images through upload and can retrieve configured cloud images or camera frames. The dashboard source defines upload-byte and decoded-pixel limits, request timeouts, and JPEG frame parsing for MJPEG streams. Images are converted to RGB before downstream model handling where applicable. A production deployment must also record resizing/letterboxing behaviour, detector image size, color ordering, and exact checkpoint hashes; those details can change model outputs and must be captured with the demo configuration.'
    Add-Text 'The repository''s camera-stream and Supabase retrieval paths use remote HTTP resources. A successful retrieval proves transport and decoding for that request, not the accuracy of a sensor or camera calibration. Timestamp matching between observations and environmental readings uses a configured tolerance, and dashboard freshness should be interpreted in the context of the displayed timestamps.'
    Add-Heading '5.3 Dataset sources and task separation' 2
    Add-Text 'The mushroom detection candidate is derived from annotated oyster-mushroom imagery with one mushroom class. The contamination candidate is a separate one-class YOLO dataset. Other source folders include disease-classification, species/category, and maturity material, but those are not merged into the present detector results. The Bangladesh image archive, for example, contains five folder labels and image-level categories, not bounding boxes; the archive documentation conflicts with the delivered contents. Such categories cannot be repurposed as contamination detections.'
    Add-TableCaption 'Current task datasets and permitted interpretation'
    Add-Table @('Task','Candidate data facts','Permitted interpretation','Key limitation') @(
        @('Mushroom detection','555 images; 8,243 in-bounds boxes; 388/83/84 split.','Dataset-specific detector metrics.','No background images; source boxes require semantic review.'),
        @('Contamination detection','742 labelled images; 786 boxes; 520/111/111 split.','Candidate scores against supplied boxes.','665 empty labels unknown; no confirmed negatives.'),
        @('Disease classification','Separate four-class legacy source; 680 images.','Historical image-level experiment only.','Class compatibility and split leakage require review.'),
        @('Species/category','Separate 833-image prepared classification copy.','Category classification research only.','No detector labels; source archive metadata conflict.'),
        @('Farm validation','No verified independent result reported.','NOT MEASURED.','Actual-farm images and labels are needed.')
    )
    Add-Heading '5.4 Annotation model and review states' 2
    Add-Text 'A bounding box is stored as (xcentre, ycentre, width, height) relative to image dimensions, together with the class ID/name and coordinate-scale metadata. The corresponding YOLO text row is “class_id x_center y_center width height”. Coordinates are normalized to [0,1] by the annotation workflow. Image-level ZIP labels are retained as classification metadata and are not converted into box labels.'
    Add-Text 'The workflow supports draft, confirmed, confirmed_negative, uncertain, rejected, skipped, and unknown statuses, plus legacy states. A positive confirmation requires at least one valid box. A confirmed negative requires no boxes and an explicit user action. “Save draft” preserves edits without asserting review completion. “Save & Next” may confirm an image only when it contains a box; a boxless image uses the dedicated negative-review action. Status transitions and box revisions are recorded separately.'
    Add-Heading '5.5 Reviewed YOLO export' 2
    Add-Text 'Export preview reports eligible images, excluded review states, class mapping, split counts, and validation errors before creation. Only confirmed positives and confirmed negatives are eligible for the reviewed export. Confirmed negative examples receive an empty label file, but empty labels are trusted only because the review action is explicit. The export writes to a fresh, versioned directory and does not train a model. Exact duplicate files are kept in the same split; group-aware deterministic split targets are approximately 70/15/15, and resulting counts are reported rather than assumed.'
    Add-Text 'A duplicate-aware split is an engineering control, not proof of statistical independence. The reviewed export does not detect every near-duplicate group, and it cannot establish independence across bags or cultivation cycles without metadata. Small datasets may have empty splits, which must be addressed before evaluation. The original source archive and labels remain unchanged.'
    Add-Heading '5.6 Mushroom detector methodology' 2
    Add-Text 'The basic mushroom candidate uses the one-class “mushroom” source and prepares a candidate copy rather than modifying raw data. Preparation removes 39 out-of-bounds box rows, groups near-duplicate images and timestamp bursts, and assigns groups to train, validation, and test splits with seed 42. The resulting candidate contains 555 images and 8,243 in-bounds boxes: 388 training images, 83 validation images, and 84 test images. The source contains no empty/background images, and 8,277 of 8,282 original Pascal VOC objects were marked difficult. These facts make semantic and background review essential.'
    Add-Text 'The recorded comparison evaluates a production-baseline checkpoint and a 10-epoch candidate on the candidate test images. The candidate was not selected because recall and mAP declined, despite a small precision increase. Because the historical training path for the baseline is unavailable, the possibility of overlap cannot be excluded. The candidate was initialized from the baseline, further limiting claims of independent comparison.'
    Add-Heading '5.7 Contamination detector methodology' 2
    Add-Text 'The raw contamination export has duplicate copies and extensive near-duplicate concerns. Preparation keeps canonical images with class-0 contamination boxes, merges source-name variants, and applies foreground-crop and rotation-aware DCT matching for grouping. The validated candidate contains 742 labelled images and 786 boxes in train/validation/test splits of 520/111/111. All 665 empty-label images remain UNKNOWN and are excluded; there are zero confirmed negatives.'
    Add-Text 'The candidate run used pretrained YOLO11n initialization, 10 epochs, 512-pixel input, batch size 1, and random seed 42. The candidate was trained and evaluated in a separate candidate directory. The test split is not independent of the older production checkpoint training data: 107 of 111 test images overlap that historical split. The contamination candidate was not promoted.'
    Add-Heading '5.8 Metrics and equations' 2
    Add-Text 'For a box prediction p and ground-truth box g, Intersection over Union is IoU(p,g) = area(p ∩ g) / area(p ∪ g). At a selected class, confidence, and IoU matching protocol, precision = TP / (TP + FP), recall = TP / (TP + FN), and F1 = 2 × precision × recall / (precision + recall). Average precision is the area under the interpolated precision–recall curve. Mean average precision averages AP across classes; mAP@0.50 uses IoU threshold 0.50, while mAP@0.50:0.95 averages over IoU thresholds from 0.50 through 0.95 in 0.05 increments as reported by the detector evaluator.'
    Add-Text 'The evaluation''s TP, FP, and FN are defined relative to provided labels and matching rules. In a dataset with missing, semantically ambiguous, or incomplete labels, a prediction unmatched to a label is annotation-unmatched, not necessarily a verified false positive. A reference box without a matched prediction is annotation-unmatched, not necessarily a verified biological false negative. No confidence calibration analysis is recorded.'
    Add-Heading '5.9 Candidate selection and promotion' 2
    Add-Text 'Validation metrics are used for candidate selection; the held-out test set should be used after selection. Candidates are stored separately from production. A candidate can be promoted only after task definition, data version, test independence, farm-validation performance, operating thresholds, and rollback plan are reviewed. In this project, the mushroom candidate underperformed the recorded baseline on key metrics; the contamination candidate lacks clean independent comparison and verified negative evaluation. Neither result justifies changing production checkpoints or thresholds.'
    Add-Heading '5.10 Reproducibility record' 2
    Add-Text 'The dataset-preparation evidence records source paths, class definitions, duplicate method, split manifests, and seed. The contamination training record identifies YOLO11n initialization, epoch count, input size, batch size, seed, candidate output path, and evaluation values. Reproducibility is still bounded by unavailable raw deployment firmware, an unavailable historical baseline training path, and the need to archive exact dependency versions and checkpoint hashes with a final demo. The repository''s training scripts enforce candidate-directory separation and dataset validation gates as documented.'

    # CHAPTER 6
    Add-PageBreak
    Add-Heading 'CHAPTER 6 — IMPLEMENTATION AND INTEGRATION' 1
    Add-Heading '6.1 Application implementation' 2
    Add-Text 'The browser application is served from a dashboard template through FastAPI routes. The backend organizes inference and dataset-management APIs, configuration, SQLAlchemy models, and service modules. The image-analysis path loads configured mushroom, background, contamination, and general-object model components as required by the request flow. Response structures include a high-level prediction, detections, confidence values, annotated imagery, and diagnostic information. The confidence thresholds shown in source are implementation configuration; they are not derived from an independent farm operating-point study.'
    Add-Text 'The dashboard''s farm view queries configured Supabase tables/views and image storage. It checks image-backed records and associates environmental readings within a time tolerance where configured. The cloud/device integration must be reproduced with redacted credentials and a documented schema. The checked-in source contains read integration but not the ESP32-CAM firmware or device-side Supabase writer.'
    Add-Heading '6.2 Dataset manager implementation' 2
    Add-Text 'The local dataset manager is based on SQLAlchemy entities and a local SQLite database by default. Dataset records track name/version, source details, type, counts, status, and metadata. DatasetImage stores paths, dimensions, optional split/category metadata, original label text, and review status. DatasetClass maintains per-dataset class identity. ImageAnnotation stores normalized box geometry; AnnotationProvenance optionally records source/confidence/verification; AnnotationRevision stores box snapshots; AnnotationReviewEvent audits status changes; DatasetInspection records archive inspection and an optional imported dataset link.'
    Add-Text 'The API separates box editing from review transitions and exposes histories to support auditability. Dataset statistics report status counts, box counts, large-area boxes, and boundary-touching boxes; these are warnings and statistics, not automatic label edits. Class removal is constrained when annotations refer to the class, and export mapping is applied to a new package instead of rewriting source labels.'
    Add-Heading '6.3 Image outputs and history' 2
    Add-Text 'For image-backed observations, the application can retain annotated positive images locally under data/annotated_observations/. Observation history combines the record, image availability, and the displayed analysis state. The current project documentation specifically advises showing only image-backed records for cloud history. A displayed “no detection” result indicates that the configured path did not produce a box above its operating threshold; it is not proof of absence.'
    Add-Heading '6.4 Integration boundaries' 2
    Add-Text 'The local API, local dataset database, cloud farm storage, and edge device have different failure modes and ownership boundaries. An unavailable Supabase service should not be interpreted as an empty local dataset; an unavailable camera stream should not be interpreted as a clean observation. Credentials belong in environment configuration and must not be copied into screenshots or this dissertation. The report intentionally does not embed private URLs, access tokens, or personal data.'
    Add-Heading '6.5 Mobile and presentation considerations' 2
    Add-Text 'The project has previously identified mobile use during review presentations as a requirement. The supplied Review 2 screenshots document interface surfaces but are not mobile viewport tests. Before a live mobile demonstration, validate the target browser''s navigation, annotation canvas touch/pointer input, file selection, table overflow, and image scaling on the actual handset. Keep a desktop screenshot or recording as a fallback. This dissertation does not claim quantified mobile usability or a tested mobile-native application.'

    # CHAPTER 7
    Add-PageBreak
    Add-Heading 'CHAPTER 7 — PROJECT PLAN, RISK, AND SOFTWARE VERIFICATION' 1
    Add-Heading '7.1 Development approach' 2
    Add-Text 'Development proceeded iteratively across the dashboard, image inference, dataset curation, candidate preparation, and documentation. The most consequential engineering change was to treat annotation state and candidate evidence explicitly rather than assuming that source labels were correct. Data inspection and validation precede model training; candidates are isolated; results are interpreted with task-specific constraints.'
    Add-TableCaption 'Work breakdown structure and deliverables'
    Add-Table @('Work package','Activities','Deliverable / status') @(
        @('WP1 — Requirements and evidence','Review project scope, identify roles, separate current work from historical experiments.','Requirements and evidence boundaries documented.'),
        @('WP2 — Dashboard and API','Connect browser views, upload/inference routes, observation history and cloud reads.','Prototype interface and FastAPI endpoints.'),
        @('WP3 — Annotation workflow','Implement import, manual boxes, explicit status, revision/history, preview/export.','Human-reviewed local dataset pipeline.'),
        @('WP4 — Dataset preparation','Inspect labels, remove invalid rows in derived copies, detect duplicates, prepare splits.','Task-specific candidate data and manifests.'),
        @('WP5 — Model experiments','Train/evaluate candidates separately and record results.','Mushroom comparison; contamination candidate not promoted.'),
        @('WP6 — Evaluation and report','Report metrics, limitations, screenshots, architecture, and recommendations.','This dissertation draft; signatures and citations need final verification.')
    )
    Add-Heading '7.2 Milestones and dependencies' 2
    Add-Text 'The logical milestone sequence is: (1) freeze task definitions and source versions; (2) implement or stabilise image and dashboard workflows; (3) add human review and explicit negative semantics; (4) validate derived datasets and split manifests; (5) train isolated candidates; (6) evaluate on validation and held-out source-dataset tests; (7) document integration evidence and risks; and (8) collect independent farm validation before promotion. Model claims depend on label review and split validity; deployment claims depend on device and cloud evidence.'
    Add-Heading '7.3 Risk assessment' 2
    Add-TableCaption 'Project risks and mitigations'
    Add-Table @('Risk','Impact','Mitigation / residual status') @(
        @('Ambiguous contamination target','Model may learn bags/background rather than biological contamination.','Define target and manually audit boxes; semantic quality currently NOT MEASURED.'),
        @('Unknown empty labels','False-positive behaviour on clean examples cannot be evaluated.','Exclude 665 empties; collect explicitly reviewed negatives.'),
        @('Test leakage to old checkpoint','Independent production comparison is invalid.','Record overlap: 107/111; report comparison as NOT MEASURED.'),
        @('Domain shift to farm','Public-source scores may not transfer.','Collect separate bag/cycle-level farm validation; none reported.'),
        @('Device/cloud integration undocumented','System cannot be reproduced end-to-end from repository alone.','Archive firmware, wiring, schema, access policy and redacted test evidence.'),
        @('Sensor identity/calibration discrepancy','Incorrect hardware claim or interpretation of telemetry.','Reconcile DHT20/DHT22 references and calibrate against a known reference.'),
        @('Threshold chosen from examples','Could increase missed cases or false alarms.','Keep current thresholds; use a verified operating-point study.'),
        @('Credential exposure','Unauthorised access to cloud data.','Use environment secrets, least privilege, redaction, and separate security review.')
    )
    Add-Heading '7.4 Verification strategy' 2
    Add-Text 'Verification is split into unit/API tests, dataset-structure validation, model evaluation, and manual interface/deployment checks. API tests verify request handling and expected response semantics. Dataset validators check image readability, label syntax, class IDs, box boundaries, duplicates, and split metadata. Model evaluation reports precision, recall, F1 where available, mAP values, and label-level caveats. Manual end-to-end checks should exercise API startup, dashboard and annotator access, selected detection, annotation review, export preview, and Supabase-backed image history.'
    Add-TableCaption 'Recorded software verification summary'
    Add-Table @('Verification item','Evidence recorded','Interpretation') @(
        @('Backend test suite','Latest recorded full run: 103 passed; 1 Pydantic v2 deprecation warning.','Automated backend suite passed at the recorded run; not a substitute for farm acceptance testing.'),
        @('Mushroom candidate validator','Candidate split: 555 images; 8,243 in-bounds boxes; no detected cross-split leakage in that prepared copy.','Structural and selected duplicate checks passed; no background images and no farm validation.'),
        @('Contamination candidate validator','742 images; 786 boxes; grouped 520/111/111; zero reported detected exact/near/group leakage.','A clean validator does not fix uncertain box semantics or provide true negatives.'),
        @('Candidate promotion gate','Both current candidate experiments remain unpromoted.','Production checkpoints and thresholds unchanged.'),
        @('Flutter/mobile tests','Not verified in the available evidence.','Do not claim a tested native mobile application.')
    )
    Add-Heading '7.5 Acceptance and exit criteria' 2
    Add-Text 'For a research prototype, exit criteria include successful upload/inference on a known image, visible handling of no-box results, explicit annotation status transitions, an export preview with eligible/excluded counts, a validated candidate package, and a clear record of model parameters. For a production pilot, additional criteria are mandatory: independent farm test data, verified positives and negatives, user-defined operational error tolerances, checkpoint integrity, cloud access review, hardware calibration, failure monitoring, and rollback. Those deployment criteria are not met by the evidence summarised here.'

    # CHAPTER 8
    Add-PageBreak
    Add-Heading 'CHAPTER 8 — EXPERIMENTAL RESULTS AND DISCUSSION' 1
    Add-Heading '8.1 Evaluation protocol' 2
    Add-Text 'Results are reported per task and data split. The mushroom comparison and contamination candidate results use prepared source datasets. Precision, recall, F1, mAP@0.50, and mAP@0.50:0.95 are shown only where recorded. A dataset-level held-out split is not equivalent to an independent farm trial. The test split should not be used for model selection, and the contamination test-overlap with the old production checkpoint prevents an independent production comparison.'
    Add-Heading '8.2 Mushroom detection results' 2
    Add-Text 'The candidate mushroom dataset contains 555 images and 8,243 in-bounds boxes. Its grouped split has 388 train, 83 validation, and 84 test images. The source contains no background images, so the measured result cannot assess false detections on verified non-mushroom farm scenes. The original annotations require review: 8,277 of 8,282 Pascal VOC objects were marked difficult, and the legacy baseline training path is unavailable.'
    Add-TableCaption 'Mushroom detector metrics on the candidate test images'
    Add-Table @('Model record','Precision','Recall','mAP@0.50','mAP@0.50:0.95','Decision') @(
        @('Production baseline (read-only comparison)','0.7966','0.7404','0.8104','0.4776','Remains production configuration.'),
        @('10-epoch mushroom candidate','0.8023','0.6441','0.7496','0.4147','Not selected; lower recall and mAP.')
    )
    Add-Text 'The candidate raises precision by approximately 0.0057 absolute while reducing recall by approximately 0.0963, mAP@0.50 by approximately 0.0608, and mAP@0.50:0.95 by approximately 0.0629. A small precision gain does not compensate for the lower recall and localization-sensitive mAP values for this recorded comparison. The candidate was not promoted. Because the baseline''s historical training data are unavailable, these values must not be framed as an independent, leakage-free production comparison.'
    Add-Heading '8.3 Contamination candidate validation results' 2
    Add-Text 'The contamination candidate was trained for ten epochs from YOLO11n initialization at 512-pixel input size, batch size one, and seed 42. The validation split contains 111 images and 124 boxes. The validation metrics are the recorded operating outputs against the supplied annotations.'
    Add-TableCaption 'Contamination candidate validation metrics'
    Add-Table @('Metric','Validation result','Meaning / caveat') @(
        @('Precision','0.7817','Annotation-matched precision under the recorded evaluator.'),
        @('Recall','0.7221','Annotation-box recall under the recorded evaluator.'),
        @('F1','0.7507','Harmonic mean of recorded precision and recall.'),
        @('mAP@0.50','0.7099','Mean AP at 0.50 IoU.'),
        @('mAP@0.50:0.95','0.5959','Mean AP across the recorded IoU threshold range.')
    )
    Add-Heading '8.4 Contamination candidate held-out test results' 2
    Add-Text 'The test split contains 111 images and 123 boxes. Test scores are retained as an annotation-relative result, with the overlap caveat shown alongside. The test set is not an independent evaluation of the older production checkpoint because 107 of these 111 images were present in its historical training split.'
    Add-TableCaption 'Contamination candidate test metrics and interpretation'
    Add-Table @('Metric','Test result','Interpretation') @(
        @('Precision','0.8867','Fraction of model predictions matched to provided labels under evaluator rules.'),
        @('Recall','0.8270','Fraction of provided boxes matched under evaluator rules.'),
        @('F1','0.8558','Summary of the recorded precision and recall.'),
        @('mAP@0.50','0.8771','Annotation-relative average precision at 0.50 IoU.'),
        @('mAP@0.50:0.95','0.6590','Annotation-relative mAP averaged across IoU thresholds.')
    )
    Add-Text 'The separate diagnostic at confidence 0.25 and IoU 0.50 reported 15 annotation-unmatched predictions and 27 unmatched labels across 111 test images. These are not manually adjudicated false positives or false negatives. More than half the image area was covered by 53 of 111 candidate boxes in a separate diagnostic, consistent with broad box geometry but not sufficient to determine whether each box is semantically correct.'
    Add-Heading '8.5 Promotion decisions' 2
    Add-TableCaption 'Model decision summary'
    Add-Table @('Task / checkpoint','Evidence','Decision','Unresolved evidence') @(
        @('Mushroom baseline','Recorded baseline test metrics 0.7966 / 0.7404 / 0.8104 / 0.4776.','Keep configured production baseline; read-only comparison.','Historical training overlap cannot be ruled out; no farm accuracy.'),
        @('Mushroom candidate','Lower recall and mAP than baseline on recorded test.','Not selected.','No background images; source semantics require review.'),
        @('Contamination candidate','Validation and test scores recorded; 107/111 test overlap old production training.','Not promoted.','No verified negatives; label semantics and farm performance NOT MEASURED.')
    )
    Add-Heading '8.6 User-interface evidence' 2
    Add-Text 'The following Review 2 screenshots document the interface at the time of review. They illustrate available workflows and displayed states; they are not controlled usability results, model-accuracy evidence, sensor calibration evidence, or proof that every external integration is continuously available. Several retained screens use the legacy MycoField product label while the dissertation title is Grovan Vision AI; the report does not imply that the repository branding has been fully renamed.'
    Add-Figure (Join-Path $figDir 'ui_01_annotation_studio.png') 'Annotation Studio workspace and dataset review controls' 5.8
    Add-Figure (Join-Path $figDir 'ui_02_dataset_library.png') 'Dataset Library and available dataset actions' 5.8
    Add-Figure (Join-Path $figDir 'ui_03_manual_annotation_review.png') 'Manual annotation and review interface' 5.8
    Add-Figure (Join-Path $figDir 'ui_04_grovan_camera_dashboard.png') 'Farm dashboard and camera-monitor view' 5.8
    Add-Figure (Join-Path $figDir 'ui_05_camera_environment_observation.png') 'Camera observation and displayed environmental data' 5.8
    Add-Figure (Join-Path $figDir 'ui_06_contamination_screen_upload.png') 'Contamination image-screening and upload interface' 5.8
    Add-Figure (Join-Path $figDir 'ui_07_observation_history.png') 'Image-backed observation history view' 5.8
    Add-Heading '8.7 Overall discussion' 2
    Add-Text 'The results show that a usable software workflow and candidate-training pipeline can be assembled, but model metrics alone are not sufficient to make the prototype a dependable farm decision system. Mushroom candidate scores were below the recorded baseline on recall and both mAP metrics. The contamination candidate achieved a high test mAP relative to the supplied labels, but the lack of confirmed negatives, ambiguous target semantics, and substantial historical overlap sharply limit the interpretation.'
    Add-Text 'The annotation workflow is therefore a central project contribution, not a secondary user-interface feature. Explicit status semantics protect against treating missing labels as healthy cases, while history and versioned exports improve traceability. Further work must verify representative data and biological target definitions before optimizing thresholds or comparing architectures.'
    Add-Heading '8.8 Limitations of the reported experiments' 2
    Add-Text 'The experiments do not establish generalization across farms, camera viewpoints, lighting, mushroom varieties, or cultivation cycles. There is no independently reviewed farm-validation set reported; no confirmed clean-negative contamination set; no blinded semantic annotation audit; and no measured sensor calibration. The mushroom source has no background images and difficult-object flags dominate the original VOC annotations. Baseline training overlap is unknown for the mushroom comparison and documented for 107 of 111 contamination test images versus the prior production checkpoint. Model outputs are not calibrated probabilities and annotation-unmatched errors are not adjudicated biological errors.'
    Add-Text 'System-level performance is also not quantified: no verified latency, throughput, uptime, mobile usability, device capture reliability, or cloud consistency benchmark is presented. These omissions are planned as future measurements rather than replaced with estimates.'

    # CHAPTER 9
    Add-PageBreak
    Add-Heading 'CHAPTER 9 — CONCLUSION AND FUTURE WORK' 1
    Add-Heading '9.1 Summary of work' 2
    Add-Text 'This dissertation documented Grovan Vision AI as a mushroom-monitoring proof of concept comprising browser-based image workflows, FastAPI services, configured YOLO-based mushroom and contamination analysis, selected Supabase-backed farm-history views, and a local human-reviewed annotation pipeline. The dataset workflow supports manual bounding boxes, explicit review states, revision/history, structural validation, duplicate-aware splits, and versioned YOLO export. The report separated the cloud and local data stores and identified the external hardware integration boundary.'
    Add-Heading '9.2 Conclusions' 2
    Add-Text 'The first objective—providing an application workflow for image review—is supported by the documented routes and Review 2 UI evidence. The second objective—separate mushroom and contamination screening—is represented by distinct model/configuration paths and task-specific evaluation records. The third objective—human-reviewed annotation and dataset preparation—is supported by the implemented annotation and export workflow. The fourth objective—presenting farm records—is partially supported by configured Supabase read paths and team-reported hardware context; the device-side writer and calibration evidence remain outside the repository. The fifth objective—responsible candidate evaluation—is supported by recorded metrics and explicit non-promotion decisions.'
    Add-Text 'The project is a proof of concept, not evidence of autonomous disease diagnosis, reliable harvest prediction, or measured real-farm accuracy. The contamination candidate should not be promoted until target semantics, negative data, and independent farm performance are established. The current production checkpoint and thresholds remain unchanged.'
    Add-Heading '9.3 Limitations' 2
    Add-Text 'The main scientific limitation is the absence of an independent, semantically reviewed farm test set. The main dataset limitation is uncertain contamination annotation meaning and zero confirmed negatives. The principal integration limitation is missing device-side firmware and write-client evidence, together with unresolved DHT20/DHT22 references. The main reproducibility limitation is the unavailable historical training path for the mushroom baseline and production checkpoint overlap with the contamination test. Finally, literature metadata supplied by Review 2 is incomplete for several entries and requires verification before final submission.'
    Add-Heading '9.4 Future research roadmap' 2
    Add-TableCaption 'Prioritised research and deployment roadmap'
    Add-Table @('Priority','Work item','Evidence required before claiming completion') @(
        @('P0','Freeze the demonstration model/configuration.','Checkpoint hash, class names/order, input size, thresholds, test image, original output and annotated result.'),
        @('P1','Resolve target semantics and manually review contamination boxes.','Written annotation guide, blinded multi-review sample, adjudication and audit agreement.'),
        @('P1','Collect confirmed clean negatives and farm-representative positives.','Provenance, bag/cycle IDs, timestamps, inclusion criteria, explicit review status.'),
        @('P1','Create an independent evaluation set.','Group by farm/bag/cycle, deduplicate, keep test untouched, report per-condition metrics.'),
        @('P2','Document the device/cloud pipeline.','Firmware, wiring/pin map, verified sensor model, calibration check, redacted Supabase schema and write evidence.'),
        @('P2','Benchmark runtime and mobile usability.','Device/browser matrix, latency and failure measurements, touch workflow and accessibility checks.'),
        @('P3','Study temporal growth or maturity.','Fixed camera, persistent bag identity, longitudinal image series, reviewed size/stage labels, independent validation.')
    )
    Add-Heading '9.5 Final conclusion' 2
    Add-Text 'Grovan Vision AI demonstrates a practical path from farm images and curated annotations to a web-based screening workflow. Its strongest current contribution is the integration of human review and explicit data-quality safeguards with distinct task pipelines. The model experiments provide useful development evidence, but their limits are material and must remain visible. A defensible next phase is to improve ground truth and independent farm evaluation before considering production promotion or expanding into growth analytics.'

    # References
    Add-PageBreak
    Add-Heading 'REFERENCES' 1
    Add-Text 'Bibliographic details below follow the supplied Review 2 reference list where available. Entries with incomplete author, issue, or publisher metadata must be checked against the original publications before final submission.'
    $references = @(
        '[1] Khirruzaman, B. A. H., Abd Razak, M. I. N., Rosli, N. L., Ayob, M. Z., & Ahmad, I. (2024). Environmental Monitoring System for Mushroom Cultivation. International STEM Journal, 4(2).',
        '[2] Hendinata, L. K., & Fikri, A. I. R. (2023). Development of IoT-Based Temperature and Relative Humidity Monitoring System for Mushroom Cultivation House. Jurnal Ecotipe, 10(1). https://doi.org/10.33019/jurnalecotipe.v10i1.3919',
        '[3] Setiawan, A., Suryadhianto, U., & Hadi, C. F. (2020). Sistem Monitoring dan Control Suhu Kelembapan Pada Jamur Tiram Berbasis Internet Of Thing (IOT). Journal Zetroem, 2(1).',
        '[4] Sandikyawan, R. R., & Arifin, S. (2024). Monitoring System Indoor Mushroom Cultivation via Telegram Bot. Journal of Informatics Development, 2(2). https://doi.org/10.30741/jid.v2i2.1348',
        '[5] Wibowo, B. C., Rozaq, I. A., & Pratama, T. (2023). Implementation of Monitoring and Control Temperature and Humidity Based on IoT in the Oyster Mushroom Cultivation Room. Protek, 10(2), 85–92. https://doi.org/10.33387/protk.v10i2.4863',
        '[6] A deep learning-based approach for mushroom diseases classification. (2022). In Application of Machine Learning in Agriculture, Chapter 10, 191–212. Elsevier. [Author/editor metadata to verify.]',
        '[7] Computer vision and machine learning applied in the mushroom industry: A critical review. (2022). Computers and Electronics in Agriculture. [Author, volume, pages, DOI to verify.]',
        '[8] Lu, C.-P., & Liaw, J.-J. (2020). A novel image measurement algorithm for common mushroom caps based on convolutional neural network. Computers and Electronics in Agriculture, 171, 105336.',
        '[9] A Novel Segmentation Recognition Algorithm of Agaricus bisporus Based on Morphology and Iterative Marker-Controlled Watershed Transform. (2023). Agronomy, 13(2), 347. [Author metadata to verify.]',
        '[10] Chen, C., Wang, F., Cai, Y., Yi, S., & Zhang, B. (2023). An Improved YOLOv5s-Based Agaricus bisporus Detection Algorithm. Agronomy, 13(7), 1871. https://doi.org/10.3390/agronomy13071871',
        '[11] Zakeri, A., et al. (2024). M18K: A Comprehensive RGB-D Dataset and Benchmark for Mushroom Detection and Instance Segmentation. arXiv:2407.11275.',
        '[12] A novel dataset of annotated oyster mushroom images with environmental context for machine learning applications. (2024). Data in Brief, 57, 111074. [Author metadata to verify.]',
        '[13] Charisis, C., Nuwayhid, S., & Argyropoulos, D. (2025). A novel Mask R-CNN-based tracking pipeline for oyster mushroom cluster growth monitoring in time-lapse image datasets. Computers and Electronics in Agriculture, 237, 110590. https://doi.org/10.1016/j.compag.2025.110590',
        '[14] Albayrak, U., Golcuk, A., Aktas, S., Coruh, U., Tasdemir, S., & Baykan, O. K. (2025). Classification and Analysis of Agaricus bisporus Diseases with Pre-Trained Deep Learning Models. Agronomy, 15(1), 226. https://doi.org/10.3390/agronomy15010226',
        '[15] Mushroom growth stage detection and maturity prediction using lightweight vision and logistic models for smart cultivation. (2026). Smart Agricultural Technology, 13, 101798. [Author and publication metadata to verify.]',
        '[16] Wang, M., Nuwayhid, S., & Argyropoulos, D. (2026). MushroomSegDepth: A multitask model for segmentation and depth prediction of oyster mushrooms to support growth management. Computers and Electronics in Agriculture, 247, 111680.',
        '[17] Towards Smart Mushroom Farming: A comprehensive review of data, sensors, robotics and artificial intelligence. (2026). Smart Agricultural Technology, 14, 102129. [Author metadata to verify.]',
        '[18] Redmon, J., Divvala, S., Girshick, R., & Farhadi, A. (2016). You Only Look Once: Unified, Real-Time Object Detection. Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition, 779–788. https://doi.org/10.1109/CVPR.2016.91',
        '[19] Lin, T.-Y., Maire, M., Belongie, S., Hays, J., Perona, P., Ramanan, D., Dollár, P., & Zitnick, C. L. (2014). Microsoft COCO: Common Objects in Context. European Conference on Computer Vision, 740–755. https://doi.org/10.1007/978-3-319-10602-1_48'
    )
    foreach ($reference in $references) { Add-Text $reference 'Normal' 3 }

    # Appendices
    Add-PageBreak
    Add-Heading 'APPENDIX A — IMPLEMENTATION ARTIFACT MAP' 1
    Add-Text 'The following paths identify principal project artifacts. They are provided as navigation aids; local paths may differ on another machine.'
    Add-TableCaption 'Repository areas relevant to the dissertation'
    Add-Table @('Area','Representative paths','Role') @(
        @('Configuration','backend/app/core/config.py; backend/app/core/database.py','Environment settings and local database/session creation.'),
        @('Dataset models','backend/app/models/datasets.py','Local SQLAlchemy dataset, image, annotation, revision, review, and inspection records.'),
        @('API','backend/app/api/dashboard.py; backend/app/api/datasets.py','Dashboard, inference, cloud-history and dataset operations.'),
        @('Dataset evidence','docs/DATASETS.md; docs/ANNOTATION_WORKFLOW.md','Dataset provenance, review semantics and export behaviour.'),
        @('Training/evaluation','docs/TRAINING.md; docs/EVALUATION.md; data/reports/contamination_candidate_comparison.md','Candidate protocol, scores and caveats.'),
        @('UI evidence','docs/report/grovan_figures/','Review 2 screenshots preserved individually for report figures.'),
        @('Diagrams','docs/report/diagrams/','Standalone SVG and PNG architecture, data-flow, use-case and local schema graphics.')
    )
    Add-Heading 'APPENDIX B — ARCHITECTURE AND SEQUENCE NOTES' 1
    Add-Text 'Runtime sequence: (1) operator selects or uploads an image; (2) browser submits the image to an API route; (3) service validates size/format and decodes RGB; (4) task-specific model service runs inference; (5) API applies documented filtering and response formatting; (6) browser renders boxes, counts, diagnostics, and an optional annotated image. This sequence does not imply an automatic sensor-triggered inference loop.'
    Add-Text 'Annotation sequence: (1) annotator imports/inspects source; (2) selects image and draws or edits boxes; (3) saves draft or explicitly confirms positive/negative/uncertain/rejected/skipped; (4) backend stores current annotations, revisions and review transitions; (5) preview validates eligibility and split/class mapping; (6) user explicitly confirms a versioned export; (7) candidate training may be started later as a separate operation.'
    Add-Heading 'APPENDIX C — LOCAL DATA ENTITY SUMMARY' 1
    Add-TableCaption 'Key entities and relationship constraints'
    Add-Table @('Entity','Important fields','Relationship / interpretation') @(
        @('Dataset','id, name, version, source, task type, counts, status, metadata','Parent record for image and class collections.'),
        @('DatasetImage','dataset_id, path, width, height, split, original labels, review_status','Belongs to one dataset; may have multiple boxes, revisions, and review events.'),
        @('DatasetClass','dataset_id, class_id, name, display_name','Unique class ID within a dataset.'),
        @('ImageAnnotation','image_id, class_id/name, normalized geometry','One row per bounding box; class_id is not a declared FK to DatasetClass.'),
        @('AnnotationProvenance','annotation_id, source, confidence, verified','Optional one-to-one provenance linked to a box annotation.'),
        @('AnnotationRevision','image_id, revision_number, annotation_json','Image-level saved box-state history.'),
        @('AnnotationReviewEvent','image_id, prior/new status, reviewer, notes','Image-level audit history for status transitions.'),
        @('DatasetInspection','source/archive details, inspection_json, optional imported_dataset_id','Archive inspection may link to zero or one imported dataset.')
    )
    Add-Heading 'APPENDIX D — API WORKFLOW REFERENCE' 1
    Add-TableCaption 'Dataset workflow routes documented by the project'
    Add-Table @('Operation','Route pattern','Purpose') @(
        @('List/filter images','GET /api/v1/datasets/{dataset_id}/images','List dataset images and optional ZIP category filters.'),
        @('Annotation statistics','GET /api/v1/datasets/{dataset_id}/annotation-stats','Summarise statuses, classes, box sizes, and boundary warnings.'),
        @('Save boxes/status','PUT /api/v1/datasets/images/{image_id}/annotations','Save normalized annotation boxes and review state.'),
        @('Change review state','POST /api/v1/datasets/images/{image_id}/review','Record explicit review transition without adding boxes.'),
        @('Box history','GET /api/v1/datasets/images/{image_id}/annotation-history','Retrieve annotation revisions.'),
        @('Review history','GET /api/v1/datasets/images/{image_id}/review-history','Retrieve reviewer/status transition audit.'),
        @('Preview version','GET /api/v1/datasets/{dataset_id}/reviewed-dataset-preview','Preview eligible reviewed records and validation.'),
        @('Create version','POST /api/v1/datasets/{dataset_id}/create-reviewed-dataset','Create version only after explicit confirmation.')
    )
    Add-Text 'This table is a summary of repository documentation and does not replace the live OpenAPI schema. Verify endpoint prefixes, request bodies, and response models against the running version used for presentation.'
    Add-Heading 'APPENDIX E — ANNOTATION FORMAT AND STATE EXAMPLES' 1
    Add-Text 'Illustrative YOLO row (values are a format example, not a real project annotation):'
    Add-Text '0 0.500000 0.500000 0.200000 0.150000' 'Normal' 0
    Add-Text 'The first value is the zero-based class ID; the following values are normalized x-centre, y-centre, width, and height. An empty text file is appropriate only for an image explicitly confirmed negative. An absent label or a legacy empty label whose meaning is unknown remains unknown.'
    Add-TableCaption 'Review state and export treatment'
    Add-Table @('Status','Interpretation','Reviewed-export eligible?') @(
        @('draft','Work saved without final image review.','No'),
        @('confirmed','Human-confirmed positive with valid box(es).','Yes'),
        @('confirmed_negative','Human-confirmed no target boxes.','Yes, as empty label.'),
        @('uncertain','Reviewer cannot safely decide.','No'),
        @('rejected','Image/annotation rejected.','No'),
        @('skipped','Deferred from current queue.','No'),
        @('unknown','No reliable review decision recorded.','No')
    )
    Add-Heading 'APPENDIX F — MODEL RESULT REFERENCE' 1
    Add-TableCaption 'Candidate configuration and evidence at a glance'
    Add-Table @('Experiment','Data and parameters','Recorded results','Status') @(
        @('Mushroom baseline','555-image candidate test; original checkpoint training provenance incomplete.','P 0.7966; R 0.7404; mAP50 0.8104; mAP50-95 0.4776.','Read-only baseline.'),
        @('Mushroom candidate','10 epochs; candidate comparison on same candidate test images.','P 0.8023; R 0.6441; mAP50 0.7496; mAP50-95 0.4147.','Not selected.'),
        @('Contamination candidate','YOLO11n initialization; 10 epochs; 512px; batch 1; seed 42.','Val: P 0.7817, R 0.7221, F1 0.7507, mAP50 0.7099, mAP50-95 0.5959.','Not promoted.'),
        @('Contamination test','111 images; 123 boxes; 107/111 overlap older production train split.','P 0.8867; R 0.8270; F1 0.8558; mAP50 0.8771; mAP50-95 0.6590.','Annotation-relative only.')
    )
    Add-Text 'All contamination model results are bounded by zero confirmed negatives, unverified semantic box quality, no independent farm performance, and test overlap with the older production checkpoint. Do not state that these metrics are biological accuracy.'
    Add-Heading 'APPENDIX G — SOFTWARE VERIFICATION CHECKLIST' 1
    Add-TableCaption 'Recommended repeatable demonstration checks'
    Add-Table @('Check','Expected evidence','Result to record') @(
        @('Start API','Process starts without configuration or database errors.','Timestamp, commit/source snapshot, redacted config and logs.'),
        @('Open dashboard/annotator','Both routes load and core controls are visible.','Browser/viewport and screenshot.'),
        @('Run known mushroom image','Original input, response, class names and annotated output saved.','Checkpoint hash, threshold, latency, output file.'),
        @('Run contamination example','Use current production path; do not substitute candidate silently.','Checkpoint path/hash, score and displayed caveat.'),
        @('Review annotation','Change box and explicitly select state; history reflects transition.','Image ID, previous/new state, reviewer and notes.'),
        @('Preview export','Eligible/excluded counts, class mapping and split totals are visible.','Export version and validator report.'),
        @('Inspect cloud history','Image-backed rows display; keys and private URLs remain redacted.','Source table/view, timestamps and availability result.'),
        @('Mobile walkthrough','Navigation, touch editing, upload, and image layout tested on handset.','Device/browser/viewport and observed issues.')
    )
    Add-Heading 'APPENDIX H — SELECTED PSEUDOCODE' 1
    Add-Text 'Reviewed export eligibility:'
    Add-Text 'for each image in dataset:'
    Add-Text '    if review_status == confirmed and valid_boxes(image): include image and YOLO boxes'
    Add-Text '    elif review_status == confirmed_negative and box_count(image) == 0: include image with empty label'
    Add-Text '    else: exclude image and record its review status'
    Add-Text 'validate classes, coordinates, duplicates, split assignments, and image decoding;'
    Add-Text 'write a fresh versioned package only after explicit user confirmation.'
    Add-Text 'Candidate model gate:'
    Add-Text 'validate task labels and split manifest; train in a unique candidate directory;'
    Add-Text 'select using validation metrics; evaluate held-out test once;'
    Add-Text 'compare on the same independent data and verified farm set;'
    Add-Text 'require an explicit promotion decision; otherwise leave production unchanged.'
    Add-Heading 'APPENDIX I — REVIEW 2 FIGURE INDEX' 1
    Add-TableCaption 'Screenshots supplied from Review 2'
    Add-Table @('Figure','File','Interface evidence') @(
        @('8.1','ui_01_annotation_studio.png','Annotation Studio and dataset controls.'),
        @('8.2','ui_02_dataset_library.png','Dataset Library.'),
        @('8.3','ui_03_manual_annotation_review.png','Manual box review.'),
        @('8.4','ui_04_grovan_camera_dashboard.png','Camera dashboard.'),
        @('8.5','ui_05_camera_environment_observation.png','Observation and environment values.'),
        @('8.6','ui_06_contamination_screen_upload.png','Contamination screen/upload.'),
        @('8.7','ui_07_observation_history.png','Image-backed history.')
    )
    Add-Text 'The original screenshot assets remain separate from the DOCX in docs/report/grovan_figures/. They should be retained with the dissertation package and do not constitute independent evaluation data.'

    # Headers/footers and section numbering
    if ($doc.Sections.Count -lt 3) { throw "Expected cover, preliminary, and chapter sections; found $($doc.Sections.Count)" }
    for ($sectionIndex = 2; $sectionIndex -le $doc.Sections.Count; $sectionIndex++) {
        $section = $doc.Sections.Item($sectionIndex)
        $section.Headers.Item($wdHeaderFooterPrimary).LinkToPrevious = $false
        $section.Footers.Item($wdHeaderFooterPrimary).LinkToPrevious = $false
        $headerRange = $section.Headers.Item($wdHeaderFooterPrimary).Range
        $headerRange.Text = 'GROVAN VISION AI: SMART MUSHROOM ANALYTICS  |  25MAG0028'
        $headerRange.Font.Name = 'Times New Roman'
        $headerRange.Font.Size = 9
        $headerRange.ParagraphFormat.Alignment = $wdAlignParagraphCenter
        $footer = $section.Footers.Item($wdHeaderFooterPrimary)
        $footer.Range.Text = ''
        $footer.PageNumbers.Add() | Out-Null
        $footer.PageNumbers.RestartNumberingAtSection = $true
        $footer.PageNumbers.StartingNumber = 1
        if ($sectionIndex -eq 2) {
            $footer.PageNumbers.NumberStyle = $wdPageNumberStyleLowercaseRoman
        } else {
            $footer.PageNumbers.NumberStyle = $wdPageNumberStyleArabic
        }
        $footer.Range.ParagraphFormat.Alignment = $wdAlignParagraphCenter
        $footer.Range.Font.Name = 'Times New Roman'
        $footer.Range.Font.Size = 9
    }

    # Keep all report sections on the official template's A4 margins.
    foreach ($section in $doc.Sections) {
        $section.PageSetup.PaperSize = 7
        $section.PageSetup.TopMargin = 108
        $section.PageSetup.BottomMargin = 72
        $section.PageSetup.LeftMargin = 72
        $section.PageSetup.RightMargin = 72
    }

    $doc.Repaginate()
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    foreach ($tof in $doc.TablesOfFigures) { $tof.Update() }
    $doc.Fields.Update() | Out-Null
    $doc.SaveAs2($outputPath, $wdFormatXMLDocument)
    $doc.Close($false)
    $word.Quit()
    Write-Output "Created $outputPath"
} catch {
    if ($doc -ne $null) { $doc.Close($false) }
    if ($word -ne $null) { $word.Quit() }
    throw
}
