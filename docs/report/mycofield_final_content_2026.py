"""Evidence-grounded content for the new MycoField MSc dissertation."""

CHAPTERS = [
    {
        "number": 1,
        "title": "INTRODUCTION",
        "sections": [
            {
                "title": "1.1 Background of Mushroom Cultivation and Digital Monitoring",
                "blocks": [
                    ("p", "Mushroom production is a managed biological process in which visual crop condition and environmental context are both relevant to day-to-day observation. Growers inspect bags, clusters, and the surrounding cultivation area while also considering temperature and humidity. Images can preserve a view of the crop at a particular moment, but an image alone does not establish how a crop has changed over time or what environmental conditions preceded it."),
                    ("p", "Digital monitoring can organize these observations into a common review surface. A camera image, a sensor record, and a model output remain different kinds of evidence: the image records appearance, the sensor reports a measured environmental variable, and the detector proposes image regions. MycoField brings selected image and record workflows together in a browser-based proof of concept, without claiming that the integration by itself constitutes an agronomic decision system.")
                ],
            },
            {
                "title": "1.2 Challenges in Visual Mushroom Inspection",
                "blocks": [
                    ("p", "Manual visual inspection is indispensable, yet repeated review of many images can be time-consuming and difficult to compare consistently. Small caps, overlapping clusters, reflective plastic, substrate textures, shadows, and camera viewpoint can make localization ambiguous. A box drawn around a visible region is a geometric annotation; it is not automatically a verified species label, disease diagnosis, maturity grade, or contamination finding."),
                    ("p", "The challenge is therefore not only to produce a detector. The data path must preserve which image was reviewed, how a box was defined, what class vocabulary was used, and whether an empty annotation was deliberately confirmed. MycoField addresses part of this engineering problem through an explicit human annotation and review workflow. Its output remains advisory and requires interpretation by a person familiar with the cultivation context.")
                ],
            },
            {
                "title": "1.3 Role of Computer Vision in Agricultural Monitoring",
                "blocks": [
                    ("p", "Computer-vision detectors estimate locations and class scores from pixels. In a conventional object-detection formulation, a model returns a set of candidate bounding boxes and confidence values. Such predictions can prioritize image regions for review, but their reliability depends on the distribution of training examples, annotation consistency, the operating threshold, and the match between evaluation images and the intended deployment environment."),
                    ("p", "Mushroom research has applied detection, segmentation, measurement, and classification to distinct questions [2]-[9]. Those methods are not interchangeable. A detector trained to localize visible mushrooms does not thereby estimate cap diameter; a disease classifier does not become a contamination-region detector; and temporal tracking requires repeated, identity-linked observations that a single-image endpoint does not provide.")
                ],
            },
            {
                "title": "1.4 IoT and Environmental Observation in Mushroom Cultivation",
                "blocks": [
                    ("p", "Internet-connected sensors can make environmental readings available to monitoring software, while cameras provide visual records. In the MycoField deployment description, the project team reports an ESP32-CAM and a DHT22 sensor, with farm images and records stored in Supabase. The checked-in repository contains dashboard read paths for farm records, but it does not contain the device firmware or the device-side Supabase writer. This distinction limits what can be reproduced from the software repository alone."),
                    ("p", "The present dissertation consequently describes the hardware arrangement as team-reported deployment context, not as an experimentally characterized instrumentation platform. No sensor calibration, sampling interval, wiring specification, network reliability measurement, or device energy study is asserted. A future reproducibility package should record these details alongside timestamps and image identifiers before environmental correlations are attempted.")
                ],
            },
            {
                "title": "1.5 Problem Statement",
                "blocks": [
                    ("p", "The project addresses a practical gap between image acquisition, visual screening, and the preparation of reliable detection data. A user needs a web workflow through which an image can be submitted, task-specific detections can be returned, and source images can be reviewed and annotated without confusing unreviewed images with verified negative examples. Model development further requires traceable labels and a defensible separation between training, validation, and test evidence."),
                    ("p", "MycoField implements a proof of concept for these connected software tasks. It does not establish independent farm accuracy, continuous fixed-camera operation, crop trajectories, harvest readiness, or biological diagnosis. The research problem is therefore framed as the implementation and evidence-aware evaluation of a modular monitoring and annotation workflow, rather than as a claim that automated decisions have been solved.")
                ],
            },
            {
                "title": "1.6 Research Motivation",
                "blocks": [
                    ("p", "A central motivation is to make the model-development loop inspectable. An annotation interface that preserves review decisions can make data preparation more explicit than a directory of images and text labels alone. It can also expose uncertainty: if the reviewer cannot decide whether a region belongs to a class, the image can remain uncertain rather than being silently converted to a positive or negative training example."),
                    ("p", "A second motivation is to report negative or inconclusive experiments honestly. The mushroom candidate did not improve the measured recall or mAP values over the recorded baseline on the comparison split. The contamination candidate has encouraging source-split metrics but is not independently comparable to the older production checkpoint, and no confirmed-negative or farm validation result is available. Retaining these caveats is part of the technical outcome.")
                ],
            },
            {
                "title": "1.7 Aim of the Dissertation",
                "blocks": [
                    ("p", "The aim is to document, implement, and critically assess MycoField as a browser-based mushroom monitoring and contamination-screening proof of concept with a human-reviewed Annotation Studio. The dissertation explains the actual software paths, the data-management decisions, the model tasks, the evidence available for the evaluated candidates, and the limits that prevent source-dataset metrics from being interpreted as farm performance.")
                ],
            },
            {
                "title": "1.8 Specific Objectives",
                "blocks": [
                    ("list", [
                        "Describe the browser dashboard and FastAPI services used for image submission, screening, and result presentation.",
                        "Explain mushroom localization and contamination-region screening as separate inference tasks.",
                        "Document the Annotation Studio workflow for archive inspection, manual boxes, review states, history, validation, and YOLO export.",
                        "Summarize the candidate evaluation evidence with the correct dataset, split, checkpoint role, and limitations.",
                        "Distinguish repository-verified software from the team-reported ESP32-CAM, DHT22, and Supabase deployment.",
                        "Define a staged plan for semantic label review, confirmed negatives, leakage-aware testing, and independent farm validation."
                    ])
                ],
            },
            {
                "title": "1.9 Scope of the Current Proof of Concept",
                "blocks": [
                    ("p", "The implemented scope covers manual image upload and analysis, a browser dashboard, FastAPI endpoints, configured YOLO-based mushroom and contamination paths, and a local dataset manager. The manager supports archive inspection before import, image and class management, normalized box editing, explicit review decisions, revision and review histories, dataset validation, split assignment where required, reviewed-dataset preview, and YOLO export. These capabilities constitute software workflow evidence, not proof that every prediction is correct."),
                    ("table", "scope")
                ],
            },
            {
                "title": "1.10 Key Project Contributions",
                "blocks": [
                    ("p", "The main engineering contribution is the integration of two task-specific visual screening paths with a dataset-preparation interface in one software project. The second contribution is a traceable manual review process that represents box provenance, revisions, and review status in structured local data. The third contribution is the explicit separation of candidate training and promotion: dataset preparation and evaluation do not silently replace the application-selected production checkpoints."),
                    ("p", "The dissertation does not claim a new detector architecture or a validated biological classifier. Its contribution is system-level integration and the documented evidence boundary around it. This framing allows the software implementation to be assessed on its own merits while making clear which scientific questions remain open.")
                ],
            },
            {
                "title": "1.11 Research Questions",
                "blocks": [
                    ("list", [
                        "How can a browser dashboard and FastAPI backend expose separate mushroom and contamination screening workflows without collapsing their meanings?",
                        "How can manual annotation states and revision history reduce ambiguity in local dataset preparation?",
                        "What do the recorded candidate metrics support, and which conclusions remain invalid because of split overlap, unverified annotation semantics, missing negatives, or absent farm data?",
                        "What additional data and protocol are required before fixed-camera longitudinal monitoring can be evaluated?"
                    ])
                ],
            },
            {
                "title": "1.12 Ethical and Operational Boundaries",
                "blocks": [
                    ("p", "The system is a decision-support prototype. It should not be used as the sole basis for discarding a crop, applying a treatment, or asserting the presence or absence of disease. A low-confidence or empty output is not evidence of biological absence. Images and environmental records may contain operationally sensitive information; deployment must use appropriately managed credentials and access controls, which are outside the experimental claims of this dissertation."),
                    ("p", "The report also avoids presenting uncertain or unmatched detections as confirmed model errors. Unless a human has reviewed a prediction against a trusted annotation, an unmatched prediction is annotation-relative. The student must review the final dataset version, production configuration, certificate, and institutional submission details before submission.")
                ],
            },
            {
                "title": "1.13 Organization of the Dissertation",
                "blocks": [
                    ("p", "Chapter 2 reviews mushroom vision, agricultural monitoring, object-detection evaluation, and dataset quality. Chapter 3 states requirements and operational constraints. Chapter 4 presents architecture and data models. Chapter 5 formulates the detection, annotation, and evaluation methods. Chapter 6 documents implementation and development decisions. Chapter 7 presents the measured results and testing evidence with limitations. Chapter 8 synthesizes contributions, unresolved risks, and future work. Chapter 9 lists the references; appendices contain supplementary specifications and examples.")
                ],
            },
        ],
    },
    {
        "number": 2,
        "title": "LITERATURE SURVEY",
        "sections": [
            {
                "title": "2.1 Review Scope and Selection",
                "blocks": [
                    ("p", "This chapter focuses on studies that inform the system's task boundaries: mushroom detection, image measurement, disease classification, datasets, tracking, and evaluation. The supplied Review 2 bibliography is not treated as self-verifying. Bibliographic records used here were checked against Crossref/OpenAlex metadata or the arXiv record, and only details supported by those records are included. The literature is used to contextualize methods, not to infer MycoField performance."),
                    ("p", "The strongest comparisons are task-level rather than score-level. Dataset composition, camera geometry, labels, and target definitions differ across publications; comparing their headline values with the MycoField candidate metrics would therefore be misleading. The survey instead asks what each research direction measures, what evidence it requires, and how that informs the limits of this proof of concept.")
                ],
            },
            {
                "title": "2.2 Mushroom Computer Vision: A Field-Level View",
                "blocks": [
                    ("p", "Yin, Yi, and Hu review computer vision and machine learning applications across the mushroom industry, including cultivation, quality assessment, and automation [3]. Their synthesis provides context for the breadth of mushroom vision tasks and reinforces that an application-specific model must be interpreted within its data and workflow. The review is not evidence that a particular MycoField label set or deployment condition has been evaluated."),
                    ("p", "The wider literature includes object detection, semantic or instance segmentation, cap measurement, disease classification, and temporal growth analysis. Each task has different annotation requirements. Detection needs localized boxes; measurement needs a calibrated scale or geometric reference; disease classification needs defensible image-level labels; tracking needs repeated observations and identity association. MycoField's current image endpoints implement only static-image screening and localization.")
                ],
            },
            {
                "title": "2.3 Object Detection Foundations",
                "blocks": [
                    ("p", "Single-stage detectors such as the original YOLO formulation jointly estimate object locations and classes in one network evaluation [1]. This design supports practical inference pipelines, but performance depends on the target domain, image resolution, class definitions, and training examples. The system's use of a YOLO-family detector is an implementation choice; it does not imply that the original YOLO model or its reported benchmark results are directly comparable to the configured MycoField checkpoint."),
                    ("p", "Two-stage approaches can separate region proposals and recognition; instance-segmentation methods such as Mask R-CNN extend detection with per-instance masks [10]. A mask may better represent irregular contamination or touching mushroom boundaries, but it requires denser annotations and a different evaluation protocol. The present application returns boxes, so segmentation results in the literature are background for possible future work rather than evidence about the current implementation.")
                ],
            },
            {
                "title": "2.4 Mushroom Detection and Localization",
                "blocks": [
                    ("p", "Chen and colleagues describe an improved YOLOv5s-based method for detecting Agaricus bisporus in cultivation imagery [2]. The study is relevant because it treats mushroom localization as a detector task in a production-like setting. Its dataset, architecture modifications, and protocol are study-specific; the paper's reported performance cannot be transferred to oyster mushroom imagery or to the MycoField farm without a shared, independently evaluated test set."),
                    ("p", "The current MycoField pipeline makes the localization problem harder in a different way: it uses a primary checkpoint, a support checkpoint, overlapping crops for search, agreement filtering, duplicate suppression, and scene-object filtering. The implementation-level decision to require overlap between primary and support detections is a precision-oriented heuristic. It may reject plausible objects when the detectors disagree, so the system also records rejection diagnostics rather than treating the returned count as ground truth.")
                ],
            },
            {
                "title": "2.5 Mushroom Measurement and Segmentation",
                "blocks": [
                    ("p", "Lu and Liaw present a CNN-based image-measurement method for common mushroom caps [4]. Measurement is a distinct inference objective: localization alone does not yield physical size unless image geometry is calibrated or a known scale is available. This distinction is important for MycoField because no validated scale calibration, depth sensor, or size-estimation result is documented."),
                    ("p", "A morphology and iterative marker-controlled watershed method has also been reported for segmenting Agaricus bisporus [5]. Classical segmentation can exploit image structure and domain assumptions but may be sensitive to lighting, touching caps, and substrate appearance. These studies show that visible-object counting and measurement are active research problems; they do not establish that MycoField currently segments individual caps or measures growth.")
                ],
            },
            {
                "title": "2.6 Disease and Contamination Classification",
                "blocks": [
                    ("p", "Albayrak and colleagues evaluate pretrained deep-learning models for classifying Agaricus bisporus disease imagery [9]. Image-level disease classification asks which label best describes an image or crop, while MycoField's contamination path returns localized boxes for a single contamination class. These task definitions differ in labels, outputs, and validation needs. The detection output should therefore be described as visible-region screening, not a diagnosis."),
                    ("p", "Disease categories may be visually subtle and can overlap with normal substrate, bruising, moisture, or camera artifacts. A robust diagnostic claim would require a validated label protocol, expert review, and independent samples across relevant conditions. The reviewed contamination candidate lacks semantic validation and confirmed-negative evaluation, so its scores are evidence about agreement with the stored annotations under that split, not evidence of diagnostic sensitivity in a farm.")
                ],
            },
            {
                "title": "2.7 Mushroom Datasets and Annotation",
                "blocks": [
                    ("p", "Duman and co-authors publish an annotated oyster mushroom image dataset with environmental context [6]. Its importance for this dissertation is methodological: image labels and associated context can support research, but a dataset's intended use and collection conditions define what generalization questions it can answer. MycoField's candidate split was prepared from a local oyster dataset; the two resources are not combined in this dissertation unless a direct provenance record establishes that relationship."),
                    ("p", "The M18K preprint describes more than 18,000 mushroom instances across 423 RGB-D image pairs, with detection and instance-segmentation annotations [7]. RGB-D imagery and dense instance labels offer information absent from a simple RGB box dataset. Its existence also cautions against treating a single small dataset as representative of the broader mushroom domain. Dataset size alone does not settle semantic quality, group leakage, or farm transfer.")
                ],
            },
            {
                "title": "2.8 Temporal Tracking and Growth Monitoring",
                "blocks": [
                    ("p", "Charisis, Nuwayhid, and Argyropoulos report a Mask R-CNN-based tracking pipeline for oyster-mushroom cluster growth in time-lapse imagery [8]. This work illustrates that longitudinal monitoring requires temporal data, association across frames, and a defined cluster identity. A sequence of unrelated still images is not sufficient to infer a growth trajectory."),
                    ("p", "MycoField's future plan for a fixed camera and Day 1-Day 14 capture is motivated by this dependency, but those data have not been collected in the reviewed evidence. Tracking, stage estimation, growth curves, and harvest readiness are therefore research directions. They should be evaluated only after defining acquisition conditions, bag identifiers, timestamps, ground truth, and handling of occlusion or crop movement.")
                ],
            },
            {
                "title": "2.9 IoT and Environmental Monitoring",
                "blocks": [
                    ("p", "Environmental sensing and visual inference are complementary but not interchangeable. A temperature or relative-humidity record measures a physical variable through a sensor; a detector estimates a visual class from pixels. Connecting both streams can support later analysis, but only if timestamps, units, calibration, and sample association are documented. MycoField's reported ESP32-CAM/DHT22/Supabase setup supplies deployment context, not a verified sensor-study result."),
                    ("p", "The system's repository-side evidence is strongest for dashboard/API reads and local annotation management. Device-side write logic is maintained outside the repository, so the complete sensing-to-cloud path cannot be independently reproduced from checked-in code. This is an integration boundary that should be documented explicitly rather than hidden behind a single architecture box.")
                ],
            },
            {
                "title": "2.10 Evaluation Metrics for Object Detection",
                "blocks": [
                    ("p", "Precision and recall depend on a matching rule between predicted and annotated boxes. The PASCAL VOC challenge formalized widely used object-detection benchmark conventions, including intersection-over-union matching and average precision [11]. COCO extends evaluation across multiple IoU thresholds and object settings [12]. A reported mAP value is meaningful only with its evaluator, threshold convention, class set, confidence handling, and test annotations."),
                    ("p", "A dataset-split metric is not an operational metric. It quantifies agreement with a set of labels under a protocol; it does not measure camera uptime, end-to-end latency, or farm-level utility. The MycoField candidate reports therefore retain the split name and checkpoint role beside each value and use the term annotation-relative where unmatched boxes are not visually adjudicated.")
                ],
            },
            {
                "title": "2.11 Dataset Leakage and Generalization",
                "blocks": [
                    ("p", "Random image-level splitting can overstate generalization when near-duplicate frames, repeated images, or related capture bursts occur across partitions. Group-aware splits attempt to keep related samples together, but their effectiveness depends on the grouping signal. A dataset can pass exact and near-duplicate checks while still sharing scenes or capture sessions with a checkpoint's historical training data."),
                    ("p", "The contamination candidate test contains 111 images, of which 107 overlap the older production checkpoint's training split. Its candidate scores therefore cannot be used as an independent comparison against that production model. The mushroom baseline's historical training overlap is not measured because the original training path is unavailable. These facts make source provenance a first-order validity issue, not a footnote.")
                ],
            },
            {
                "title": "2.12 Comparative Literature Analysis",
                "blocks": [
                    ("p", "Table 2.1 compares selected studies by task and methodological contribution. The table avoids ranking models by reported score because image domains, annotations, model architectures, and test protocols are not shared. Its relevance column identifies what the work contributes to the MycoField design discussion, not a claim of equivalence."),
                    ("table", "literature")
                ],
            },
            {
                "title": "2.13 Research Gaps Relevant to MycoField",
                "blocks": [
                    ("p", "The literature suggests a progression from static localization to validated measurement and temporal analysis. MycoField implements the first step as a web proof of concept and contributes a local workflow for reviewing labels. Its current evidence does not close the gaps of farm-representative evaluation, semantic adjudication, verified negative sampling, or repeatable device integration."),
                    ("p", "The dissertation's research gap is consequently bounded and operational: how to connect screening software to an auditable data-preparation path while preserving task and evidence boundaries. The project does not claim that no previous work combines sensors and vision. Instead, it documents a specific implementation and identifies the additional data, annotation, and validation steps required before stronger agricultural conclusions can be drawn.")
                ],
            },
        ],
    },
    {
        "number": 3,
        "title": "SYSTEM REQUIREMENTS AND SPECIFICATION",
        "sections": [
            {
                "title": "3.1 Problem Formulation",
                "blocks": [
                    ("p", "The current system accepts an image and returns task-specific screening output. For mushroom localization, the output is a set of candidate boxes and confidence values; for contamination screening, the output is a separate one-class set of boxes and a threshold-derived status. Annotation is a third workflow: a person labels source images and records explicit review states. These tasks must remain separate in the API, data model, evaluation, and dissertation terminology."),
                    ("p", "Let an input image be I. A detector produces D(I) = {(b_i, c_i)}, where b_i is a rectangle in image coordinates and c_i is a model confidence score. A post-processing function P applies the configured thresholds and filters to form the displayed set P(D(I)). This notation describes the output shape only; it does not imply that c_i is a calibrated probability or that an empty set proves class absence.")
                ],
            },
            {
                "title": "3.2 Stakeholder and User Analysis",
                "blocks": [
                    ("p", "The principal user roles represented by the current workflows are a farm operator reviewing dashboard observations, an annotator editing image labels, and a dataset maintainer preparing a reviewed export. A project administrator may configure model paths or deployment services, but the application does not thereby establish role-based access control. The use-case diagram therefore represents functional actors and boundaries, not an authorization system."),
                    ("p", "Users need a visible distinction between confirmed detections, review-needed cases, and data-management decisions. Annotation actions must not silently alter source archives, and model output must not trigger an unverified biological action. These requirements are reflected in explicit review controls and in the separation between prediction endpoints and dataset-export endpoints.")
                ],
            },
            {
                "title": "3.3 Functional Requirements",
                "blocks": [
                    ("p", "Requirements are stated as observable behaviors. A status of implemented means the behavior is present in the repository or documented runtime; it does not imply that deployment conditions have been independently measured. Proposed requirements are intentionally separated from implemented behavior."),
                    ("table", "functional")
                ],
            },
            {
                "title": "3.4 Non-Functional Requirements",
                "blocks": [
                    ("p", "The system should reject malformed, unsupported, or oversized images with an explicit response, preserve source data while edits are made, and keep model outputs task-specific. Maintainability depends on clear boundaries between API routing, inference, dashboard rendering, local persistence, and candidate workflows. Reliability claims are limited to software behavior covered by repository tests; they do not imply continuous cloud or camera availability."),
                    ("table", "nonfunctional")
                ],
            },
            {
                "title": "3.5 Software Requirements",
                "blocks": [
                    ("p", "Repository code identifies Python, FastAPI, Uvicorn, SQLAlchemy, SQLite, HTML, CSS, JavaScript, Ultralytics, PyTorch, OpenCV, and Pillow in the implemented application and tooling. Exact package versions should be taken from the active dependency manifests when reproducing a specific run. No version is asserted here unless it is tied to a recorded environment file or checkpoint metadata."),
                    ("p", "The browser client communicates with FastAPI endpoints. Local dataset records and annotation state are stored through SQLAlchemy-backed persistence, while working image and archive files are managed beneath the local dataset workspace. Configured Supabase paths support farm-data reads in the dashboard; the device-side writer remains outside the checked-in source.")
                ],
            },
            {
                "title": "3.6 Hardware Requirements",
                "blocks": [
                    ("p", "The team reports using an ESP32-CAM and DHT22 in the farm setup. The development computer must be capable of running the Python backend, a browser, and the configured inference runtime, but fixed CPU, GPU, memory, camera, and network specifications have not been verified as project requirements. This dissertation does not convert an available checkpoint or local development machine into a universal hardware claim."),
                    ("p", "A reproducible hardware specification should include board revision, camera sensor and lens, mounting geometry, sensor model and calibration, capture interval, firmware revision, power supply, network conditions, and the exact cloud schema. Those details should be confirmed by the project team before presentation or deployment claims.")
                ],
            },
            {
                "title": "3.7 Input Data and Output Specifications",
                "blocks": [
                    ("p", "Still-image upload accepts JPEG, PNG, and WEBP content subject to MIME/content agreement, a 10 MB upload ceiling, and a 40-megapixel pixel limit in the dashboard inference path. The image is decoded and converted to RGB before model processing. Dataset archive inspection applies separate archive/member and expanded-size controls; its limits should not be confused with the still-image endpoint limits."),
                    ("p", "Inference output includes task-specific detections and an annotated image payload. The mushroom task reports a prediction label, count, strongest confidence, detections, and diagnostic rejection details. Contamination output is separately thresholded and can indicate a review-needed state at the lower review threshold in the combined upload workflow. Neither status is a biological diagnosis.")
                ],
            },
            {
                "title": "3.8 Dataset and Annotation Requirements",
                "blocks": [
                    ("p", "A valid object-detection annotation requires a declared class and a finite, normalized box contained within the image. A positive confirmation requires at least one valid box; a confirmed-negative decision requires no boxes and an explicit reviewer action. Empty source label files are treated as unknown unless a reviewer confirms that no target is present."),
                    ("p", "The manager retains source archive information, image paths, image dimensions, source classification labels, classes, annotation provenance, annotation revisions, and review events. This structure supports traceability but cannot establish that the human label is semantically correct. That requires a separate review protocol and, where appropriate, domain expertise.")
                ],
            },
            {
                "title": "3.9 API and Interface Requirements",
                "blocks": [
                    ("p", "The browser interface provides dashboard and Annotation Studio views. The backend exposes routes for still-image inference, URL/frame workflows, dashboard data, archive inspection/import, image/class management, annotations, review history, validation, previews, and export. API presence is not equivalent to a complete tested deployment; user-visible failures such as unavailable checkpoints should be explicit rather than success-shaped."),
                    ("p", "The annotation interface must keep original ZIP folder labels distinct from manually assigned detection classes. The ZIP label is a source classification attribute used for filtering; it is not automatically converted into an object box. This distinction is critical when classification datasets are inspected in a detection-oriented workspace.")
                ],
            },
            {
                "title": "3.10 Data Storage Requirements",
                "blocks": [
                    ("p", "Four data paths are kept conceptually distinct: farm records read from the configured cloud service; local annotation metadata and working files; prepared training/evaluation datasets; and model checkpoints with inference outputs. SQLite/SQLAlchemy serve local application and dataset-manager persistence. Supabase is described only as the team's reported farm record/image service with repository-side read paths."),
                    ("p", "The database schema shown later is limited to SQLAlchemy dataset-manager entities inspected in the repository. It does not represent the Supabase schema, device writer, all operational tables, or a universal project data model.")
                ],
            },
            {
                "title": "3.11 Reliability and Error Handling",
                "blocks": [
                    ("p", "The image reader distinguishes unsupported content, invalid or undecodable images, and oversized input. The inference routes report an unavailable model separately from request-validation failures and generic analysis failures. Dataset APIs validate archive paths, image content, class identifiers, and normalized coordinates before persisting or exporting data."),
                    ("p", "A model confidence threshold is an operational control, not a calibration guarantee. The contamination production threshold is 0.50, with a 0.10 review threshold in the combined upload workflow. The application can therefore preserve low-confidence boxes for review without presenting them as confirmed contamination. Threshold behavior still needs validation on an independent farm set.")
                ],
            },
            {
                "title": "3.12 Privacy and Security Considerations",
                "blocks": [
                    ("p", "Farm images, timestamps, and sensor observations may reveal operational information. Credentials must remain in deployment configuration rather than report text or source examples. This dissertation does not reproduce keys, private image URLs, or unredacted operational records. The available evidence does not establish multi-user authorization, cloud synchronization for annotation, or a formal privacy impact assessment."),
                    ("p", "Archive import is an input boundary. The dataset manager normalizes filenames and archive paths, applies size/member limits, checks image decoding, and rejects path traversal conditions. These controls reduce common malformed-input risks but are not a substitute for a dedicated security review or for safe deployment configuration.")
                ],
            },
            {
                "title": "3.13 Operational Constraints",
                "blocks": [
                    ("p", "The dashboard depends on configured model files and, for farm observations, configured cloud access. A live camera proxy may fail even when a saved-image path works; an actual demonstration should include a fallback image. Model paths and deployed checkpoints can differ from candidate files present in the repository, so the demonstration configuration must be confirmed before quoting active model behavior."),
                    ("p", "Other constraints include uncertain contamination semantics, lack of confirmed negatives, possible overlap between historical and evaluation data, variable visual conditions, and the absence of independent farm metrics. The system should communicate these limits through documentation and user interpretation rather than claiming reliability based on code completeness alone.")
                ],
            },
            {
                "title": "3.14 Requirement-to-Test Traceability",
                "blocks": [
                    ("p", "A verification method is assigned to each requirement so that a test plan is not mistaken for a completed result. Backend automated tests provide evidence for repository behavior. Model evaluation reports provide dataset-split evidence. Hardware and cloud workflows require an end-to-end check on the actual deployment; no numerical latency, uptime, or sensor accuracy result is inferred from their inclusion in a plan."),
                    ("table", "traceability")
                ],
            },
            {
                "title": "3.15 Dataset Split Integrity and Sampling Constraints",
                "blocks": [
                    ("p", "A dataset split is a statement about which examples were available for fitting, model selection, and final evaluation. It is not, by itself, evidence that those examples are independent at the level relevant to deployment. Multiple frames may come from the same bag, camera burst, room, or cultivation cycle; such related observations can make a random image-level split easier than evaluation on a genuinely new operating unit."),
                    ("p", "Split integrity should therefore be checked using the strongest available grouping key. When capture-session or bag identifiers exist, all related images should be assigned together. Hash-based exact-duplicate checks and visual near-duplicate checks can detect additional leakage, but neither replaces a reliable source manifest. If identifiers are missing, the limitation should be reported and the evaluation treated as diagnostic."),
                    ("p", "Sampling should also include the cases that a detector is likely to miss: empty scenes, partial objects, occlusions, unusual viewpoints, and difficult lighting. A test set constructed only from pre-existing positive boxes cannot measure false alerts on negatives and may overstate recall if missed examples were never annotated. For the present project, these risks are relevant because the contamination candidate has no confirmed-negative examples and its older-checkpoint overlap is known.")
                ],
            },
            {
                "title": "3.16 Chapter Summary",
                "blocks": [
                    ("p", "The requirements define MycoField as a task-separated, human-reviewed proof of concept. They emphasize explicit input validation, traceable annotation decisions, local/cloud boundary clarity, and careful interpretation of model output. The next chapter maps those requirements onto the verified software components and data paths.")
                ],
            },
        ],
    },
    {
        "number": 4,
        "title": "DESIGN APPROACH AND SYSTEM ARCHITECTURE",
        "sections": [
            {
                "title": "4.1 Design Principles",
                "blocks": [
                    ("p", "The architecture follows four practical principles. First, inference tasks remain separate so that mushroom localization and contamination-region screening do not share an ambiguous class vocabulary. Second, human decisions remain explicit in dataset work: inspection, annotation, confirmation, and export are distinct actions. Third, candidate artifacts are kept separate from production configuration. Fourth, each diagram distinguishes repository-verified software from the reported external device/cloud path."),
                    ("p", "These principles favor an incremental proof of concept over a monolithic agricultural automation claim. The browser presents observations and review controls; FastAPI provides request handling and service boundaries; local persistence stores dataset-management state; and model files are loaded by task-specific inference helpers. The architecture does not include an implemented longitudinal tracker.")
                ],
            },
            {
                "title": "4.2 High-Level System Architecture",
                "blocks": [
                    ("p", "Figure 4.1 shows the verified application path and the qualified farm-data context. A browser communicates with FastAPI for dashboard and inference functions. The dashboard can read configured farm records through Supabase REST paths. The reported ESP32-CAM/DHT22 write path is outside the repository and is therefore drawn with a dashed boundary. The local dataset manager uses SQLAlchemy and SQLite for metadata, and local files for source archives, images, and exported datasets."),
                    ("figure", "architecture")
                ],
            },
            {
                "title": "4.3 Browser Dashboard Architecture",
                "blocks": [
                    ("p", "The dashboard is delivered from the HTML template in the backend project and uses browser-side HTML, CSS, and JavaScript. Its responsibilities include presenting configured farm observations, requesting image analysis, displaying screening outputs, and exposing the Annotation Studio entry point. It is not the model runtime: image decoding, model loading, and post-processing occur on the backend."),
                    ("p", "This separation permits the same inference endpoint to serve a browser request without placing detector weights in client code. It also introduces a service dependency: the browser needs a reachable backend, and selected dashboard features additionally depend on configured external records or image URLs. These dependencies should be tested independently during a demonstration.")
                ],
            },
            {
                "title": "4.4 FastAPI Backend Architecture",
                "blocks": [
                    ("p", "FastAPI routes in the dashboard API serve the HTML interface and inference endpoints. Dataset-management routes are grouped under `/api/v1/datasets` and depend on a SQLAlchemy session. Shared helpers decode images, load task-specific detectors, prepare outputs, and map exceptions to explicit HTTP responses. The repository also contains service modules for frame processing and growth insights; the presence of a legacy or auxiliary module does not establish a validated growth-analysis deliverable."),
                    ("p", "A route-level boundary is useful for separating request validation from model execution. Uploads are checked for declared MIME type, matching decoded format, maximum bytes, and pixel count. Model-file errors are surfaced as service-unavailable responses, while malformed uploads are returned as client errors. This behavior makes the software failure mode visible to the interface.")
                ],
            },
            {
                "title": "4.5 Mushroom Detection Architecture",
                "blocks": [
                    ("p", "The mushroom path loads a primary detector and a support/background detector. It searches the full image or overlapping image tiles, maps crop-relative coordinates back to the source image, and retains primary detections only when a support detection overlaps sufficiently and both meet the configured agreement threshold. Accepted box coordinates are averaged between the pair, then duplicate detections are suppressed. The detector family and its general use are documented by Ultralytics [13]."),
                    ("p", "A separate general detector is used for scene-object filtering. For example, high-confidence person regions can suppress overlapping mushroom proposals under the configured geometric rules. These rules are application-level heuristics, not learned mushroom semantics. The pipeline is designed to reduce unsupported proposals in cluttered images, but it can also remove real objects when models disagree or an overlap rule is too aggressive."),
                    ("figure", "mushroom_pipeline")
                ],
            },
            {
                "title": "4.6 Contamination Screening Architecture",
                "blocks": [
                    ("p", "The contamination path loads a one-class detector independently of the mushroom models. The direct contamination endpoint uses the production confidence threshold of 0.50. In the combined upload analysis, candidates are collected from a lower review threshold of 0.10; outputs at or above 0.50 are shown as detected, while lower-confidence candidates can be surfaced as requiring manual review. The returned status is therefore a thresholded screening state, not a confirmed biological classification."),
                    ("p", "The post-processing path can exclude detections substantially covered by scene objects or overlapping mushroom boxes. That filter is intended to reduce obvious visual confusion, but its correctness depends on the quality and geometry of the compared boxes. A missing detection is not a verified clean image, and a predicted box is not a diagnosis."),
                    ("figure", "contamination_pipeline")
                ],
            },
            {
                "title": "4.7 Annotation Studio Architecture",
                "blocks": [
                    ("p", "The Annotation Studio is a browser-facing workflow backed by dataset APIs and local storage. An annotator selects an imported image, draws or edits normalized boxes, assigns a declared detection class, saves a draft or explicit review state, and can inspect revision or status history. A dataset maintainer can preview the eligible reviewed subset and explicitly create an export."),
                    ("p", "The design avoids treating source folder names as object labels. A ZIP category remains a classification label for filtering and provenance, while the box class is chosen separately. It also keeps empty annotations distinct from confirmed-negative decisions. This explicit state model is central to the workflow because absence of a text row may mean unreviewed, unknown, or genuinely negative."),
                    ("figure", "annotation_workflow")
                ],
            },
            {
                "title": "4.8 Dataset Import and Export Architecture",
                "blocks": [
                    ("p", "Archive import begins with inspection rather than immediate ingestion. The API stores the original archive, inspects its structure, class configuration, image content, and labels, and records an inspection result. Import creates working copies beneath the local dataset manager while preserving the archive path as provenance. Validated edits are persisted separately from the source archive."),
                    ("p", "Reviewed export accepts only eligible confirmed positives and confirmed negatives, checks class identifiers and box bounds, builds YOLO-format images and labels, and records a manifest. Export does not start training. Candidate training is a separate explicit operation that writes a new candidate artifact; promotion remains a separate decision."),
                    ("figure", "dataset_lifecycle")
                ],
            },
            {
                "title": "4.9 Local Persistence and Cloud Data Flow",
                "blocks": [
                    ("p", "Local SQLite and SQLAlchemy persist dataset records, image metadata, classes, boxes, provenance, annotation revisions, review events, and archive inspection records. The source code defines foreign-key relationships from dataset images to datasets and from annotations/revisions/reviews to images. These entities support the Annotation Studio; they are not the schema of the external farm database."),
                    ("p", "The configured Supabase connection is a separate read path for dashboard farm data. The project team reports the device-side write path, but its firmware and writer are not in the reviewed repository. Consequently the architecture identifies a cloud read boundary and a reported external producer, not a fully source-verified end-to-end IoT pipeline."),
                    ("figure", "local_cloud_flow")
                ],
            },
            {
                "title": "4.10 UML Use-Case Diagram",
                "blocks": [
                    ("p", "Figure 4.7 models the functional interactions of an operator, annotator, and dataset maintainer. The operator submits images and reviews screening output. The annotator edits boxes and records a review status. The maintainer validates and exports a reviewed dataset. Administrative model promotion is shown as an external controlled decision, not as an automatic Annotation Studio action."),
                    ("figure", "use_case")
                ],
            },
            {
                "title": "4.11 Component Diagram",
                "blocks": [
                    ("p", "The component diagram separates the browser interface, FastAPI routing, image validation, inference helpers, detector checkpoints, dataset API, ORM models, local SQLite database, local working files, and configured Supabase reads. Arrows indicate data or control flow, not trust guarantees. The dashed hardware/cloud producer boundary marks the part for which source-level implementation evidence is absent."),
                    ("figure", "component")
                ],
            },
            {
                "title": "4.12 Activity Diagram for Image Analysis",
                "blocks": [
                    ("p", "The image-analysis activity begins when a user selects a supported file. The backend validates content and dimensions, decodes RGB pixels, and dispatches to one or both task-specific paths. Post-processing applies threshold and overlap logic, an annotated preview is prepared, and the browser displays the task-specific result. Invalid input and missing model files terminate with explicit error responses rather than being converted to a normal prediction."),
                    ("figure", "inference_flow")
                ],
            },
            {
                "title": "4.13 Activity Diagram for Annotation and Export",
                "blocks": [
                    ("p", "The annotation activity begins with archive inspection and user-confirmed import. For each image, the annotator can add, edit, or remove boxes and choose a class. The image may remain a draft, be explicitly confirmed positive, be confirmed negative after clearing boxes, or be marked uncertain/rejected/skipped. Only eligible, structurally valid records proceed to a reviewed-dataset preview and explicit export."),
                    ("figure", "annotation_flow")
                ],
            },
            {
                "title": "4.14 Sequence Diagram for Image Inference",
                "blocks": [
                    ("p", "Figure 4.11 shows a representative request sequence. The browser submits an upload to FastAPI; the upload reader validates MIME/content and dimensions; the inference service calls task-specific detector wrappers; post-processing builds structured detections; and the response returns to the browser. The sequence describes the code path and not a guarantee that an external cloud record or device is reachable."),
                    ("figure", "inference_sequence")
                ],
            },
            {
                "title": "4.15 Sequence Diagram for Annotation Review",
                "blocks": [
                    ("p", "Figure 4.12 shows the local review sequence. The browser requests the image and stored annotations, submits normalized coordinates and an explicit review status, and the dataset API validates class and bounds. Accepted edits are persisted with revision and review history and local annotation artifacts are updated. Export is performed only after the separate preview and confirmation actions."),
                    ("figure", "annotation_sequence")
                ],
            },
            {
                "title": "4.16 Data-Flow Diagram",
                "blocks": [
                    ("p", "The data-flow view distinguishes raw farm images/records, uploaded still images, task-specific detector outputs, local annotation records, reviewed YOLO exports, candidate checkpoints, and dashboard presentation. This is a useful safeguard against conflating data paths. In particular, a cloud farm observation is not automatically an Annotation Studio training example, and an exported dataset is not automatically the deployed model."),
                    ("p", "The model-evaluation evidence also belongs to a separate path: prepared source datasets feed train/validation/test partitions; inference outputs are compared with stored annotations; and the resulting metrics are written to reports. Human adjudication and independent farm data are required to support stronger claims than annotation-relative scores."),
                    ("figure", "data_flow")
                ],
            },
            {
                "title": "4.17 Database and Data-Model Design",
                "blocks": [
                    ("p", "Figure 4.14 shows a simplified schema derived from the checked-in SQLAlchemy models. A dataset has many images and dataset-scoped classes. An image can have many annotations, annotation revisions, and review events. Annotation provenance is associated with an annotation. Dataset inspection records retain an original archive and may point to an imported dataset. The diagram omits unrelated project tables and does not represent Supabase."),
                    ("p", "The stored annotation coordinates are normalized and include class identifiers and names. Dataset images also retain dimensions, source paths, split, original classification label, source-label path, and review status. Separating source archive metadata from working records supports a reviewable transformation rather than destructive editing of the original ZIP."),
                    ("figure", "data_model")
                ],
            },
            {
                "title": "4.18 Architectural Design Decisions and Trade-Offs",
                "blocks": [
                    ("p", "Local persistence for annotation work keeps the workspace distinct from the cloud farm record path and allows versioned exports to be created without writing training labels into farm storage. The trade-off is that local metadata does not provide collaborative cloud synchronization or multi-user access control. These capabilities are not claimed."),
                    ("p", "Using a second support detector and overlap rules in the mushroom path is a heuristic trade-off between proposal coverage and false detections. Tile search can preserve detail in larger images but increases inference work and creates duplicate candidates across overlapping crops. The current implementation suppresses duplicates; no throughput benchmark is asserted."),
                    ("p", "Keeping candidate checkpoints separate protects the production path from unreviewed experiments. This reduces the risk of silent regression but means a trained candidate is not immediately reflected in the dashboard. The explicit promotion boundary is an intentional operational control.")
                ],
            },
            {
                "title": "4.19 Chapter Summary",
                "blocks": [
                    ("p", "The architecture consists of a browser interface, FastAPI application, separate image-analysis paths, local dataset-management persistence, and configured cloud reads for farm observations. The Annotation Studio is a substantive local workflow with review state and history. External hardware writes, biological interpretation, candidate promotion, and longitudinal analytics remain beyond the verified architecture.")
                ],
            },
        ],
    },
    {
        "number": 5,
        "title": "METHODOLOGY AND ALGORITHMIC FORMULATION",
        "sections": [
            {
                "title": "5.1 End-to-End Project Methodology",
                "blocks": [
                    ("p", "The project method has two connected but distinct tracks. The application track validates an image, runs task-specific inference, filters candidate detections, and returns a structured result. The data-development track inspects an archive, imports working files, supports manual labels and review, validates structure, creates a reviewed export, and only then permits a separately initiated candidate run."),
                    ("p", "Evaluation is not treated as the last step of model training alone. It includes provenance review, split analysis, checkpoint identification, metric calculation, and scrutiny of annotation semantics. A model is not promoted merely because a training process completed or a source-split score is numerically high.")
                ],
            },
            {
                "title": "5.2 Dataset Acquisition and Provenance",
                "blocks": [
                    ("p", "The candidate reports identify a 555-image oyster mushroom dataset for mushroom detection, with 8,243 boxes in the candidate comparison record and an 84-image test split. A separate clean contamination dataset contains 742 labeled images and 786 boxes, split 520/111/111 for train, validation, and test. These counts are tied to their respective report snapshots and must not be merged with other local dataset versions."),
                    ("p", "The contamination report records 665 empty-label records as unknown and excludes them from negative evaluation; it reports zero confirmed negatives. The source review also notes that dataset snapshots can differ. The dissertation therefore cites the matched candidate reports, identifies their version context, and recommends freezing exact manifests before a future reproduction.")
                ],
            },
            {
                "title": "5.3 Image Preprocessing and Validation",
                "blocks": [
                    ("p", "For direct inference uploads, the backend restricts accepted MIME types to JPEG, JPG, PNG, and WEBP, checks that decoded file content matches the declared type, limits the upload to 10 MB, limits dimensions to 40 megapixels, verifies image integrity, and converts to RGB. The dataset archive path has separate safety checks for ZIP paths, archive sizes, image sizes, member counts, and decodability."),
                    ("p", "This validation protects the application boundary and ensures that downstream code receives decoded image data. It does not normalize lighting, remove background variation, or guarantee that the model sees the same distribution as its training data. Any learned or deterministic preprocessing beyond these verified checks is described only where the source implementation supports it.")
                ],
            },
            {
                "title": "5.4 Object-Detection Fundamentals",
                "blocks": [
                    ("p", "A detector associates a class score with a predicted box. In normalized center-width-height coordinates, a box is represented as (x_c, y_c, w, h), where each quantity is scaled relative to image width or height. The corresponding corner coordinates are x_min = x_c - w/2, y_min = y_c - h/2, x_max = x_c + w/2, and y_max = y_c + h/2. The dataset API constrains normalized values to the image bounds."),
                    ("p", "Intersection over Union (IoU) compares a predicted region B_p with an annotated region B_g: IoU = area(B_p intersect B_g) / area(B_p union B_g). IoU is used in matching and overlap filtering, but a geometric match does not establish semantic correctness. If the annotation is incomplete or wrong, both metrics and diagnostic matches inherit that limitation.")
                ],
            },
            {
                "title": "5.5 YOLO-Based Mushroom Detection",
                "blocks": [
                    ("p", "The configured mushroom application loads a primary YOLO detector and a support detector from separate checkpoint paths. Both are evaluated on the original image or a set of crops. A primary detection is retained only when a support detection is present, meets the agreement confidence, and overlaps the primary box at the configured agreement IoU. The output confidence is the lower of the two confidences, and the reported box is the coordinate-wise mean."),
                    ("p", "These steps define a consensus-like heuristic rather than a formally calibrated ensemble. The procedure can suppress unstable proposals, but it may reduce recall when a true object is found by only one model. The measured production and candidate metrics in Chapter 7 evaluate the model checkpoints under the recorded evaluator; they should not be assumed to measure every application post-processing branch identically.")
                ],
            },
            {
                "title": "5.6 Primary and Support Detector Agreement",
                "blocks": [
                    ("p", "The implementation uses 0.20 as the primary and support inference threshold and as the minimum confidence for agreement. It requires an IoU of at least 0.20 between a primary and its strongest-overlap support candidate. The consensus score is the minimum confidence of the matched pair. The exact logic is visible in the application source and can be summarized as: reject below-threshold primary; find support candidate with maximum IoU; reject absent or low-confidence support; reject insufficient overlap; average coordinates for accepted pairs."),
                    ("p", "The choice of a low candidate threshold before agreement allows the consensus rule to consider weaker proposals, while the agreement condition filters them. This is a design choice, not an optimized operating point established by a farm validation study. Threshold sensitivity should be measured on a dedicated, reviewed holdout.")
                ],
            },
            {
                "title": "5.7 Image Tiling and Prediction Merging",
                "blocks": [
                    ("p", "The mushroom search path uses 256-pixel tiles for ordinary images and 512-pixel tiles when the largest image dimension exceeds 1,024 pixels, with 25 percent overlap. Each crop is passed to the detector at an inference image size of 640 pixels, and crop offsets are added back to map detections into original-image coordinates. Overlapping crops may return the same object more than once."),
                    ("p", "Duplicate suppression sorts detections by confidence and retains a box only when its IoU with every already retained box is below 0.35. The algorithm is a deterministic greedy suppression routine. No latency or throughput result is supplied, so the dissertation makes no claim that tiling meets a real-time service target.")
                ],
            },
            {
                "title": "5.8 Overlap Filtering and Scene-Object Suppression",
                "blocks": [
                    ("p", "A general detector is used to identify selected non-mushroom scene classes. Person overlap is treated specially: a person proposal must meet a higher confidence threshold and a configured coverage or IoU condition before suppressing a mushroom proposal. For other listed scene classes, a coverage rule is applied. The underlying box coverage is intersection area divided by the area of the candidate region."),
                    ("p", "The filter is not an independent object recognizer for every possible background. It operates only on configured classes and thresholds. As a result, rejection diagnostics are valuable for auditing why a detection was removed, but they do not prove that all remaining detections are mushrooms.")
                ],
            },
            {
                "title": "5.9 Contamination-Region Screening",
                "blocks": [
                    ("p", "The contamination detector is a separate one-class object detector. Its confidence threshold for the direct screening output is 0.50. In combined upload analysis, proposals are requested at 0.10 and divided into a confirmed-screening set at or above 0.50 and a review set below 0.50. The application can label a case `needs_review` when low-confidence candidates exist and no high-threshold detection is present."),
                    ("p", "The status `clear` or `not_detected` means that no eligible prediction crossed the relevant screening threshold after post-processing. It does not mean the image is biologically contamination-free. The two-threshold design is useful for human review because it separates an operational alert threshold from a lower review threshold, but it requires independent threshold validation.")
                ],
            },
            {
                "title": "5.10 Annotation Studio Workflow",
                "blocks": [
                    ("p", "The workflow is intentionally interactive. A ZIP archive is first inspected, then imported only after user confirmation. Images may be filtered by their original ZIP classification label or review state. The user draws a box, chooses a declared detection class, saves a draft or selects an explicit review action, and can revisit stored edits. A confirmed positive must have at least one box; a confirmed negative must have none."),
                    ("p", "Review states include draft, reviewed, confirmed, confirmed-negative, uncertain, rejected, skipped, unknown, and needs-review/annotation legacy states. The reviewed export path selects confirmed positives and confirmed negatives, validates boxes and class metadata, and excludes unresolved states. This design preserves the distinction between the absence of a label and an intentional negative decision.")
                ],
            },
            {
                "title": "5.11 Bounding-Box Representation and Class Mapping",
                "blocks": [
                    ("p", "For image width W and height H, normalized box coordinates are x_c = (x_1 + x_2)/(2W), y_c = (y_1 + y_2)/(2H), w = (x_2 - x_1)/W, and h = (y_2 - y_1)/H. YOLO text labels store class_id, x_c, y_c, w, and h. The API requires finite values, positive width/height, coordinates in [0,1], and box edges within image bounds."),
                    ("p", "Class IDs are dataset-scoped and must agree with the declared class name. During export, class mappings can be specified for the new dataset without rewriting the source annotations. This is important when consolidating source labels into a single contamination class: mapping is an export decision and should be recorded in the manifest.")
                ],
            },
            {
                "title": "5.12 Annotation History and Review States",
                "blocks": [
                    ("p", "Annotation revisions retain prior box snapshots when edits are saved. Review events capture state transitions, reviewer identity text, notes, and timestamps. Provenance records distinguish manually created labels from imported dataset annotations and can retain confidence/verification metadata. These records provide an audit trail for the local workflow, although the existence of a history record does not establish independent review."),
                    ("p", "The status model supports deferral of uncertain cases. A responsible annotator can preserve uncertainty instead of forcing a positive or negative label. For model evaluation, the sampling and adjudication protocol should define who can resolve an uncertain annotation, how disagreements are recorded, and whether annotators are blinded to model predictions.")
                ],
            },
            {
                "title": "5.13 Structural Validation and YOLO Export",
                "blocks": [
                    ("p", "Structural checks can identify undeclared classes, malformed coordinates, out-of-bounds boxes, invalid image files, missing labels, and split issues. They cannot determine whether a box encloses the intended biological target. A clean structural validation is therefore necessary but insufficient evidence for semantic label quality."),
                    ("p", "The reviewed export creates images/train|val|test, labels/train|val|test, data.yaml, and a manifest. Exact duplicate files are grouped during the exporter split assignment, while near-duplicate detection is not claimed for that export path. An empty split is recorded as a warning. Export completion does not automatically launch training or model promotion.")
                ],
            },
            {
                "title": "5.14 Candidate Dataset Preparation",
                "blocks": [
                    ("p", "Candidate preparation should be performed in a derived copy, not by editing raw source archives. For the mushroom comparison, the candidate report identifies 555 images, 8,243 boxes, and a 388/83/84 train/validation/test split. The candidate report's dataset path and dataset hash are the provenance anchors for those measurements. Historical baseline training overlap remains unmeasured."),
                    ("p", "For contamination, the clean candidate report records 742 labeled images, 786 boxes, and a 520/111/111 split. It reports zero exact duplicate, near-duplicate, group-leakage, and structural-error findings within its stated validation. Those checks are valuable, but the 107/111 overlap with the older production training split and the absence of confirmed negatives still limit comparative interpretation.")
                ],
            },
            {
                "title": "5.15 Model Training and Checkpoint Management",
                "blocks": [
                    ("p", "The recorded mushroom candidate was trained for 10 epochs at 512-pixel image size, batch size 1, and seed 42, initialized from the production mushroom checkpoint. The contamination candidate was initialized from `yolo11n.pt` and trained for 10 epochs at 512 pixels, batch size 1, and seed 42. These settings identify the recorded candidate runs; they do not establish a fully reproducible training environment unless the exact dependency versions and hardware are also available."),
                    ("p", "Candidate outputs are written under distinct candidate locations, leaving production checkpoints unchanged. This avoids silently deploying a candidate before reviewing the validation/test evidence. Checkpoint hashes and run metadata should be preserved in future experiment manifests so the inference artifact can be tied to the reported values.")
                ],
            },
            {
                "title": "5.16 Evaluation Methodology",
                "blocks": [
                    ("p", "Precision is TP/(TP+FP), and recall is TP/(TP+FN), where a true positive is determined by the evaluator's class and IoU matching rule. F1 is the harmonic mean 2PR/(P+R). Average precision integrates precision over recall for a class, and mean average precision averages AP across classes. mAP@50 uses an IoU match threshold of 0.50; mAP@50-95 averages over IoU thresholds from 0.50 to 0.95 in 0.05 increments."),
                    ("p", "The candidate reports provide aggregate dataset-split metrics and separate annotation-unmatched diagnostics at confidence 0.25 and IoU 0.50. Unmatched predictions and annotations are not visually adjudicated false positives/negatives. The metric definitions describe the evaluator's arithmetic; their interpretation remains conditional on annotations, split independence, class semantics, and the tested domain."),
                    ("table", "metric_definitions")
                ],
            },
            {
                "title": "5.17 Model-Promotion Criteria",
                "blocks": [
                    ("p", "A candidate should be promoted only after its task definition, data provenance, semantic annotation quality, held-out performance, and operational behavior have been reviewed. A candidate-vs-baseline comparison requires both checkpoints to be evaluated on the same untouched, independent set. If one checkpoint has seen most of the test images during training, the comparison cannot support an independent generalization claim."),
                    ("p", "For mushroom detection, the candidate recorded lower recall, mAP50, and mAP50-95 than the baseline on the reported test split and was not selected. For contamination, the candidate was not promoted because production-baseline independence, negative performance, semantic label quality, and farm performance are unresolved. Promotion remains an explicit governance decision, not an automatic result of a training script.")
                ],
            },
            {
                "title": "5.18 Algorithmic Pseudocode",
                "blocks": [
                    ("p", "The following pseudocode summarizes the verified task separation and review sequence; it is explanatory rather than a verbatim source listing."),
                    ("code", "INPUT image\\nVALIDATE MIME, bytes, dimensions, and decoded format\\nIF invalid: return explicit client error\\nRUN mushroom path when requested\\nRUN contamination path independently when requested\\nAPPLY task-specific thresholds and overlap filters\\nRETURN detections, review state, diagnostics, and preview\\n\\nFOR each dataset image:\\n    edit normalized boxes and declared classes\\n    save draft or explicit review decision\\n    validate class, bounds, and positive/negative consistency\\nPREVIEW eligible confirmed records\\nEXPORT YOLO data only after explicit confirmation\\nTRAIN candidate only as a separate deliberate operation")
                ],
            },
            {
                "title": "5.19 Computational Considerations",
                "blocks": [
                    ("p", "Tiled inference multiplies detector calls when an image is larger than the selected tile size. Overlap improves the chance that an object near a tile edge appears with sufficient context, but it creates duplicate proposals that must be merged. The support detector and general scene detector add further model calls. The system therefore favors a configurable visual search strategy over an unverified latency guarantee."),
                    ("p", "Dataset archive inspection and image decoding also consume memory and disk bandwidth. The implementation applies limits to archive size, expanded size, member count, per-image bytes, and image pixels. Operational capacity planning should measure actual runtime on the target host using representative images and concurrent requests rather than extrapolating from model family names.")
                ],
            },
            {
                "title": "5.20 Failure Modes and Reliability",
                "blocks": [
                    ("p", "Failure modes include invalid input, missing checkpoint files, network/cloud fetch failure, model disagreement, duplicate boxes from overlapping crops, scene-object suppression of a true mushroom, contamination confidence below threshold, missing or uncertain labels, and split leakage. A single `no_mushroom` or `not_detected` response cannot distinguish all of these causes unless diagnostics are retained."),
                    ("p", "Reliability should therefore be evaluated at multiple layers: input handling, detector output, post-processing, endpoint response, browser rendering, cloud connectivity, and human-review workflow. The project has automated backend tests and recorded model evaluations, but it does not have verified farm-level reliability measurements.")
                ],
            },
            {
                "title": "5.21 Uncertainty, Threshold Selection, and Calibration Boundaries",
                "blocks": [
                    ("p", "A detector confidence score ranks or thresholds model outputs; it should not be interpreted as the probability that a mushroom or contamination event is truly present unless calibration has been evaluated. The application threshold of 0.50 is an operational configuration, while the 0.10 review threshold is a lower gate for exposing uncertain contamination candidates. Neither value is shown to be optimal from the available evidence."),
                    ("p", "Threshold selection should be separated from final test evaluation. A validation set can be used to examine precision-recall trade-offs and choose a threshold based on the cost of missed detections versus unnecessary manual review. The selected value must then be frozen before the final test. If the threshold is repeatedly adjusted after observing test examples, the test set becomes part of model selection and no longer provides an unbiased final estimate."),
                    ("p", "Calibration analysis requires more than a single thresholded score. A future study could compare reliability diagrams or expected calibration error, but only after the target labels are trusted and the sample represents the intended domain. Calibration on an external source set would not automatically transfer to a farm with different lighting, substrates, devices, or class prevalence."),
                    ("p", "The review state also acts as a human-centered uncertainty channel. Low-confidence detections can be routed to a person without being counted as confirmed alerts. This is useful only if the interface clearly distinguishes candidate, confirmed, and not-detected states and if the review action is retained in a traceable record. The current software supports review states; a measured reduction in decision error or review workload has not been established.")
                ],
            },
            {
                "title": "5.22 Chapter Summary",
                "blocks": [
                    ("p", "The methodology combines task-separated detection, explicit annotation review, structural export checks, and cautious candidate evaluation. Mathematical metrics and overlap rules are useful only when their data and matching assumptions are stated. The next chapter examines how these methods are implemented in the repository and how the development work is organized.")
                ],
            },
        ],
    },
    {
        "number": 6,
        "title": "IMPLEMENTATION, DEVELOPMENT PROCESS, AND MILESTONES",
        "sections": [
            {
                "title": "6.1 Development Environment",
                "blocks": [
                    ("p", "The repository is developed in a Windows environment and contains a Python backend, browser assets, model artifacts, dataset-management utilities, and tests. The exact development environment should be reproduced from the repository's dependency manifests and runtime configuration. The dissertation avoids asserting a specific GPU, CPU, or memory profile because the reviewed evidence does not establish fixed project requirements."),
                    ("p", "The backend test suite was run during the source review and completed with 103 passing tests and one non-failing Pydantic deprecation warning. This is repository-test evidence from the checked-out environment, not proof of cloud, camera, firmware, or farm operation.")
                ],
            },
            {
                "title": "6.2 Repository and Module Organization",
                "blocks": [
                    ("p", "The implementation separates API routes, SQLAlchemy models, service helpers, dashboard templates, model checkpoints, candidate runs, dataset reports, and automated tests. The dashboard API contains image upload validation and inference wrappers. The dataset API contains archive inspection/import, class and image operations, annotation persistence, review history, validation, preview, and export."),
                    ("p", "This organization supports code-level traceability: an examiner can follow an HTTP route into its validation helper and then into task-specific inference or persistence. It also makes clear that results generated in `ai_models/candidates` do not automatically replace checkpoint paths selected in dashboard configuration.")
                ],
            },
            {
                "title": "6.3 Frontend Implementation",
                "blocks": [
                    ("p", "The browser UI is implemented in a shared dashboard template with dashboard and annotator modes. The dashboard presents cloud snapshots, environmental readings where available, manual image analysis, and observation history. The Annotation Studio provides archive inspection/import, dataset browsing, a canvas-based box workflow, review controls, and export-related actions."),
                    ("p", "The supplied screenshots are authentic interface captures from the Review 2 report. They are included only to illustrate screens and interactions. A screenshot cannot verify cloud synchronization, inference accuracy, or hardware data flow; those claims are addressed separately using source and evaluation evidence.")
                ],
            },
            {
                "title": "6.4 Backend Implementation",
                "blocks": [
                    ("p", "FastAPI serves both HTML pages and JSON/file endpoints [14]. The dashboard router owns image analysis and observation-related behavior; the dataset router is prefixed with `/api/v1/datasets` and groups dataset-management operations. SQLAlchemy sessions are injected into routes that read or modify local dataset records."),
                    ("p", "The backend is responsible for rejecting unsupported file content, reading and decoding image bytes, choosing configured detector checkpoints, applying task-specific post-processing, and serializing a result. Exceptions associated with missing models or failed external downloads are surfaced as explicit status codes and messages.")
                ],
            },
            {
                "title": "6.5 FastAPI Routing and Request Handling",
                "blocks": [
                    ("p", "The still-image mushroom route is `POST /api/v1/predict`; the separate contamination route is `POST /api/v1/predict-contamination`. URL-based inference uses dedicated routes, and the dashboard has additional stream-frame and history endpoints. Dataset operations are organized around inspection IDs, dataset IDs, and image IDs so that an action can be scoped to a specific imported record."),
                    ("p", "Request paths distinguish upload validation errors from model execution failures. An unsupported media type returns an explicit client error; an invalid image returns a bad-request response; an oversized image returns a payload-too-large response; and missing model files produce a service-unavailable result. These response classes make system state more observable than a generic empty prediction.")
                ],
            },
            {
                "title": "6.6 Image Upload and Validation",
                "blocks": [
                    ("p", "The inference reader accepts JPEG, JPG, PNG, and WEBP MIME types and checks the actual decoded format against the declared type. It reads at most one byte beyond the 10 MB limit so that oversize files can be rejected, checks the 40-megapixel cap, verifies the image, then reopens and converts it to RGB. The validation routine is shared by task-specific inference rather than being duplicated in each endpoint."),
                    ("p", "This design reduces format ambiguity and decompression-bomb exposure. It does not imply a full adversarial-file audit; deployment hardening should also consider request timeouts, authentication, rate limits, storage retention, and secret management.")
                ],
            },
            {
                "title": "6.7 Mushroom Inference Integration",
                "blocks": [
                    ("p", "The mushroom inference helper creates search views based on image dimensions and applies primary and support checkpoints to each view. Detection coordinates are shifted into full-image space; candidate pairs are checked for confidence and overlap; accepted coordinates are averaged; and duplicate boxes are suppressed. The final response includes a prediction label, count, strongest confidence, detections, and rejected-detection diagnostics."),
                    ("p", "A general object detector can then remove some proposals that overlap configured non-mushroom classes. This combined pipeline illustrates why an application's returned output may differ from raw model output. Evaluation should identify whether it measures raw detector metrics, processed results, or both; the candidate reports record checkpoint-level evaluation and do not establish every browser-side operational outcome.")
                ],
            },
            {
                "title": "6.8 Contamination Inference Integration",
                "blocks": [
                    ("p", "The one-class contamination checkpoint is loaded separately. The detector is called at the requested confidence threshold and the returned boxes are filtered against scene-object coverage and mushroom overlap. The combined upload workflow carries both high-threshold detections and lower-confidence candidates that may be shown for human review."),
                    ("p", "The active application thresholds verified in source are 0.50 for the contamination screening decision and 0.10 for review candidates. The Review 2 diagnostic with no high-threshold box and two low-confidence candidates is therefore consistent with the conceptual difference between the production alert threshold and the review threshold. It remains one supplied-image diagnostic, not a general sensitivity estimate.")
                ],
            },
            {
                "title": "6.9 Dashboard Result Presentation",
                "blocks": [
                    ("p", "The dashboard presents model output as screening information and can render annotated images. Mushroom-positive cloud observations may be stored locally as annotated JPEGs for later history display. The response includes detection information, while the history view is concise and does not expose every box coordinate as a separate textual record."),
                    ("p", "A deployed dashboard can also show cloud records and sensor values when the corresponding configuration is available. The live-camera proxy has shown intermittent connectivity in project notes; the demonstration should use a saved image or recording as a fallback rather than treating live-stream availability as guaranteed.")
                ],
            },
            {
                "title": "6.10 SQLite and SQLAlchemy Usage",
                "blocks": [
                    ("p", "The dataset manager defines SQLAlchemy entities for datasets, dataset images, classes, image annotations, annotation provenance, annotation revisions, annotation review events, and dataset inspections, using the ORM pattern described in its official documentation [15]. Foreign keys connect images to a dataset, annotations and histories to images, provenance to annotations, and inspections to an imported dataset when present."),
                    ("p", "The local schema stores both relational fields and JSON/text metadata. It supports the application's local review process and does not imply that farm records or all model run metadata are stored in the same database. Export manifests and local filesystem paths remain part of the broader dataset lifecycle.")
                ],
            },
            {
                "title": "6.11 Supabase Integration Boundaries",
                "blocks": [
                    ("p", "Repository code contains Supabase REST read paths for farm observations and sensor records. The deployment description reports images and readings in Supabase, but the firmware and writer used by the device are external to the checked-in project. The dissertation therefore documents retrieval from a configured service and identifies the producer as team-reported."),
                    ("p", "Annotation working images are managed locally and are not silently synchronized to Supabase Storage. This boundary is important for provenance, privacy, and reproducibility. A future deployment document should include a redacted schema and an explicit data-retention policy.")
                ],
            },
            {
                "title": "6.12 ESP32-CAM and DHT22 Farm Setup",
                "blocks": [
                    ("p", "The project team reports an ESP32-CAM image source and DHT22 temperature/humidity sensor in the farm setup. This dissertation does not state a sampling interval, calibration error, capture schedule, wiring map, firmware version, or device-side protocol because those details were not present in the repository evidence reviewed."),
                    ("p", "A complete integration test would trace a device capture through upload, cloud persistence, backend retrieval, timestamp association, and browser display. Only the repository-side reads and system description are documented here. The test sequence is recommended for future verification and is not reported as a measured result.")
                ],
            },
            {
                "title": "6.13 Annotation Studio Interface",
                "blocks": [
                    ("p", "The interface guides the user from dataset upload to image-level review. ZIP archives can be inspected before import; individual images can be filtered by source category or review status; box controls allow drawing, editing, and removal; class controls select a dataset detection label; and review actions record an explicit state. A dataset preview reports eligible and excluded items before export."),
                    ("figure", "screenshot_import"),
                    ("figure", "screenshot_annotation"),
                    ("figure", "screenshot_library")
                ],
            },
            {
                "title": "6.14 Dataset Import and Management",
                "blocks": [
                    ("p", "Archive inspection parses supported dataset structure and image/label content before the user confirms import. The stored inspection is associated with its original archive path, and import creates working image files and dataset records. Safe archive path handling prevents entries from escaping the intended workspace. The original archive remains a distinct source artifact."),
                    ("p", "Image records retain dimensions, source filename/path, original label text, optional split, source classification label, and review status. These attributes let the interface show provenance without pretending that folder categories are detection boxes.")
                ],
            },
            {
                "title": "6.15 Bounding-Box Editing and Class Assignment",
                "blocks": [
                    ("p", "The editor stores box centers and dimensions as normalized values. Before saving, the API checks that coordinates are finite, widths and heights are positive, coordinates remain within [0,1], and the selected class ID/name pair exists in dataset metadata. A submission exceeding the supported annotation count is rejected."),
                    ("p", "An annotator can create a custom class, but class identifiers remain dataset-scoped and export requires contiguous IDs starting at zero. Removing or remapping a class must therefore be handled consistently with existing annotations. The UI's separate class selector is intentionally independent of source ZIP category filtering.")
                ],
            },
            {
                "title": "6.16 Annotation Review and History",
                "blocks": [
                    ("p", "Saving a new annotation set records a revision snapshot and replaces active box rows only after validation. Provenance rows track the label source, while review-event records preserve status changes, notes, and timestamps. These records help explain how a working label reached its current state."),
                    ("p", "The workflow distinguishes `confirmed` from `confirmed_negative`. A positive confirmation with zero boxes is invalid; a negative confirmation with boxes is invalid. `uncertain`, `rejected`, `skipped`, and `unknown` images remain outside the confirmed training subset. This avoids interpreting inactivity as a label decision.")
                ],
            },
            {
                "title": "6.17 Dataset Validation and Export",
                "blocks": [
                    ("p", "The validation endpoint reports structural conditions such as image/label integrity, box boundaries, class metadata, and dataset statistics. Warnings are diagnostic and do not automatically alter boxes. The reviewed-dataset preview checks which states are eligible, what classes and splits will be used, and whether export issues remain."),
                    ("p", "The export writes a YOLO-compatible ZIP with `data.yaml`, images, labels, and an export manifest. Confirmed-negative images receive empty label files, while uncertain and unreviewed records are excluded. The manifest records counts, split allocation, statuses, and the fact that training has not started.")
                ],
            },
            {
                "title": "6.18 Candidate Training Workflow",
                "blocks": [
                    ("p", "Training scripts and run records support candidate experiments, but the Annotation Studio does not launch training when a dataset is created. A maintainer must inspect the export, its class map, split counts, negative examples, and validation evidence before deliberately initiating a separate run. Candidate outputs are stored separately from production model paths."),
                    ("p", "A run manifest should bind the dataset hash, source version, split manifest, model initialization, hyperparameters, code revision, runtime versions, and checkpoint hash. Where historical production training provenance is unavailable, that uncertainty should remain explicit rather than being repaired through inference.")
                ],
            },
            {
                "title": "6.19 Error Handling and Diagnostics",
                "blocks": [
                    ("p", "The implementation uses explicit exceptions and error responses for invalid uploads, missing dataset records, invalid labels, missing local files, model-file failures, and cloud download failures. Detection diagnostics record rejected mushroom boxes with reasons such as low confidence, missing support overlap, disagreement, and duplicate overlap."),
                    ("p", "These diagnostic fields improve inspectability, but they are not a substitute for human verification. A `no_mushroom` classification may result from thresholding, model disagreement, missing checkpoint, or genuinely empty imagery; error paths and structured status help distinguish these cases.")
                ],
            },
            {
                "title": "6.20 Development Challenges and Resolutions",
                "blocks": [
                    ("p", "A major challenge is dataset meaning. An empty YOLO label can represent missing annotation rather than a confirmed negative. The resolution is to use explicit review states and include only confirmed positives and confirmed negatives in reviewed exports. A second challenge is contamination-test overlap with the older production checkpoint. The resolution is not to claim a head-to-head independent comparison."),
                    ("p", "A further challenge is source-version drift: project artifacts contain different dataset counts for different versions. The resolution is to cite counts from the exact report used for the candidate result and to freeze a manifest before future training. A final challenge is that the hardware writer is external; the resolution is to qualify integration claims and list the device-side artifacts needed for reproducibility.")
                ],
            },
            {
                "title": "6.21 Work Breakdown Structure",
                "blocks": [
                    ("p", "The work can be organized into requirements and scope, image/data inspection, detector integration, dashboard/API construction, annotation workflow, candidate preparation, evaluation, and deployment verification. The status table distinguishes completed software paths from active review and future work."),
                    ("table", "work_breakdown")
                ],
            },
            {
                "title": "6.22 Development Milestones and Risk Management",
                "blocks": [
                    ("p", "The most consequential risks are semantic label error, duplicate or historical training overlap, absent hard negatives, configuration drift, external hardware uncertainty, and the tendency to interpret a detector score as a diagnosis. Each risk has a mitigation that targets its cause: expert review, group-aware splits, verified negative collection, checkpoint/config manifests, deployment documentation, and task-specific user language."),
                    ("table", "risks")
                ],
            },
            {
                "title": "6.23 Operational Reproducibility and Deployment Checks",
                "blocks": [
                    ("p", "A reproducible release should bind the running application to an explicit version of its source, configuration, model files, and data access paths. The source repository and candidate reports provide evidence for several of these components, but the checked artifacts do not establish one immutable deployment manifest containing every service version and checkpoint hash. This remains a release-engineering requirement rather than an assumed property."),
                    ("p", "Before deployment, a smoke-test checklist should exercise the application with a valid image, an unsupported file, a corrupt image, and an image at the configured size boundary. It should confirm that mushroom and contamination routes remain distinct, that missing model files produce a visible failure, and that review candidates are not presented as confirmed events. A separate test should confirm that local dataset actions do not unexpectedly overwrite source archives."),
                    ("p", "If cloud image reads are enabled, deployment verification should record the relevant bucket and access mode without exposing credentials in logs or dissertation material. The team-reported device writer should be tested independently for timestamp, image identity, and sensor association; its absence from the inspected repository means that successful dashboard reads cannot be used as proof of end-to-end device ingestion."),
                    ("p", "Operational monitoring should distinguish service availability from model quality. Useful records include request outcome, selected checkpoint identifier, inference duration, threshold configuration, and review state, subject to a data-minimization and retention policy. These signals support troubleshooting, but model performance still requires a labeled, independently sampled evaluation.")
                ],
            },
            {
                "title": "6.24 Chapter Summary",
                "blocks": [
                    ("p", "The implementation joins browser workflows, FastAPI services, model-specific helpers, and a local reviewable dataset manager. The strongest verified engineering feature is the Annotation Studio's explicit state/history/export path. Hardware and cloud production details remain qualified, while candidate training and model promotion remain separate deliberate actions.")
                ],
            },
        ],
    },
    {
        "number": 7,
        "title": "EXPERIMENTAL RESULTS, TESTING, AND DISCUSSION",
        "sections": [
            {
                "title": "7.1 Evaluation Objectives",
                "blocks": [
                    ("p", "The evaluation asks three bounded questions: how the recorded production and candidate mushroom checkpoints performed on the documented split; what the clean contamination candidate's stored-label metrics show; and which software workflows have automated test evidence. The chapter does not treat source-split evaluation as a substitute for farm validation."),
                    ("p", "Every metric is presented with a task, split, checkpoint role, and provenance. Where a baseline's historic training data overlap is unknown or known to intersect the test set, that fact appears beside the result. Results are not combined across dataset versions.")
                ],
            },
            {
                "title": "7.2 Dataset Inventory and Provenance",
                "blocks": [
                    ("p", "The mushroom detection candidate report identifies a one-class basic mushroom task, with maturity labels kept separate, and a prepared dataset containing 555 images and 8,243 boxes. The recorded split is 388 train, 83 validation, and 84 test images. These figures are specific to the comparison artifact and should not be replaced by counts from the separate maturity or inventory reports."),
                    ("p", "The contamination candidate report identifies 742 labeled images and 786 boxes with 520/111/111 train/validation/test images. It records 665 empty-label images as unknown and excluded and zero confirmed negatives. Structural validation reported zero exact/near-duplicate cross-split pairs, zero group leaks, and zero structural errors for that candidate dataset."),
                    ("table", "dataset_inventory")
                ],
            },
            {
                "title": "7.3 Dataset Preparation and Split Design",
                "blocks": [
                    ("p", "The candidate datasets were prepared in task-specific paths, and reports retain dataset hashes or validation summaries where available. A split partitions images for fitting, selection, and final evaluation; the test set is useful only to the extent that it is independent of model selection and historical training. The 84-image mushroom test and 111-image contamination test are modest source-dataset samples, not farm-wide sampling frames."),
                    ("p", "The contamination split's duplicate and group checks address leakage within that candidate dataset. They do not resolve overlap with the training data of an older checkpoint. Nor do they establish that training, validation, and test images cover the range of farms, crop ages, camera angles, and visual backgrounds expected in deployment."),
                    ("table", "dataset_splits")
                ],
            },
            {
                "title": "7.4 Duplicate and Leakage Considerations",
                "blocks": [
                    ("p", "The contamination candidate's test set contains 111 images. The project report states that 107 of these images overlap the older production contamination checkpoint's training split. This prevents the stored test scores from serving as an independent production-versus-candidate comparison. The candidate itself was trained from `yolo11n.pt`, but the test metrics remain annotation-relative and their semantic label quality is not established."),
                    ("p", "For mushroom detection, the historical training-data path recorded for the production checkpoint is no longer available locally. Training overlap with the candidate evaluation images is therefore not measured and cannot be ruled out. The results should be read as a documented diagnostic comparison on the report's split, not as a definitive estimate of future unseen-farm performance.")
                ],
            },
            {
                "title": "7.5 Production Mushroom Detector Evaluation",
                "blocks": [
                    ("p", "The read-only production mushroom checkpoint was evaluated on the candidate report's validation and test splits. On the 84-image test split, the report gives precision 0.7966, recall 0.7404, mAP@50 0.8104, and mAP@50-95 0.4776. Training overlap with this evaluation set is not measured because the historical dataset path is unavailable."),
                    ("p", "These values quantify agreement with the stored annotations under the reported evaluation protocol. They do not measure performance on farm images, verified-negative backgrounds, or an independent operational holdout. The recorded historical claim of a different 847-by-705 four-detection baseline with 83.63 percent was explicitly marked unverified and is not used."),
                    ("table", "mushroom_results")
                ],
            },
            {
                "title": "7.6 Mushroom Candidate Evaluation",
                "blocks": [
                    ("p", "The candidate was initialized from the production mushroom checkpoint and trained for 10 epochs at 512-pixel image size, batch size 1, and seed 42. On the same 84-image test split, it recorded precision 0.8023, recall 0.6441, mAP@50 0.7496, and mAP@50-95 0.4147. Its validation precision, recall, mAP@50, and mAP@50-95 were 0.7074, 0.6777, 0.7370, and 0.3971."),
                    ("p", "The small precision increase on the test split does not make the candidate superior overall. Its recorded recall fell by approximately 0.0963 in absolute terms, mAP@50 by approximately 0.0608, and mAP@50-95 by approximately 0.0629 relative to the production baseline. These are arithmetic differences between the reported values, not a significance test. The candidate was not selected for promotion.")
                ],
            },
            {
                "title": "7.7 Production-versus-Candidate Comparison",
                "blocks": [
                    ("p", "Both checkpoints were measured on the same report-defined split, which provides a useful controlled diagnostic comparison at the dataset level. However, the absence of verified historical overlap information for the production checkpoint limits independence. The candidate's lower recall and mAP values are sufficient to explain why it was not selected under the recorded comparison, but they do not prove a general production advantage across farms or image conditions."),
                    ("p", "At confidence 0.25 and IoU 0.50, the annotation-relative diagnostic recorded 840 matches, 183 unmatched predictions, and 354 unmatched annotations for the baseline; the candidate recorded 779 matches, 182 unmatched predictions, and 415 unmatched annotations. Because source annotations were not visually adjudicated, these counts must not be relabeled as verified true positives, false positives, or false negatives."),
                    ("table", "mushroom_diagnostics")
                ],
            },
            {
                "title": "7.8 Contamination Dataset Description",
                "blocks": [
                    ("p", "The clean contamination candidate is a one-class dataset with 742 labeled images and 786 boxes. Its split contains 520 training images, 111 validation images, and 111 test images. Dataset validation reports zero exact duplicate pairs, zero near-duplicate cross-split pairs, zero group leakage, and zero structural errors within the checked dataset."),
                    ("p", "The 665 empty-label records were categorized as unknown and excluded from the reviewed negative set; no confirmed negatives were available. This distinction is essential: without verified background/clean examples, false-positive performance on non-contaminated images cannot be measured. Structural cleanliness does not establish that the positive boxes semantically denote contamination."),
                    ("table", "contamination_inventory")
                ],
            },
            {
                "title": "7.9 Contamination Candidate Results",
                "blocks": [
                    ("p", "The candidate was initialized from `yolo11n.pt` and trained for 10 epochs at 512-pixel image size, batch size 1, and seed 42. On the held-out dataset test split, the recorded precision was 0.8867, recall 0.8270, F1 0.8558, mAP@50 0.8771, and mAP@50-95 0.6590. Validation values were 0.7817, 0.7221, 0.7507, 0.7099, and 0.5959 respectively."),
                    ("p", "The test set is not an independent comparison against the older production checkpoint: 107 of 111 test images overlap that checkpoint's historical training split. No production baseline metrics were independently measured on the clean candidate test. Consequently the numbers characterize agreement with the stored candidate annotations under its test evaluator; they do not establish production performance or farm accuracy."),
                    ("table", "contamination_results")
                ],
            },
            {
                "title": "7.10 Confidence Threshold and Diagnostic Analysis",
                "blocks": [
                    ("p", "Application source uses 0.50 as the contamination alert threshold and 0.10 as the lower review threshold. Review 2 reports one supplied-image diagnostic in which no contamination box crossed the production threshold, while two lower-confidence boxes survived the application's review filtering. This demonstrates why alert and review outputs must be distinguished; it is not evidence that the detector generally fails."),
                    ("p", "A separate test-set diagnostic at confidence 0.25 and IoU 0.50 recorded 96 annotation matches, 15 predictions unmatched to annotations, and 27 annotations unmatched to predictions across 111 test images. As with the mushroom diagnostic, these are source-annotation-relative counts, not manually confirmed errors. The threshold used for this diagnostic differs from the production alert threshold."),
                    ("table", "contamination_diagnostics"),
                    ("figure", "screenshot_screening")
                ],
            },
            {
                "title": "7.11 Annotation Quality and Negative-Label Limitations",
                "blocks": [
                    ("p", "The Review 2 report records a preliminary audit of 24 sampled targets in which all remained uncertain. This sample does not establish that all labels are wrong; it establishes that the reviewed subset did not resolve semantic questions. A future annotation protocol should define contamination criteria, include expert adjudication for uncertain cases, record reviewer agreement, and retain a separate confirmed-negative category."),
                    ("p", "The absence of confirmed negatives prevents estimation of false alarms on clean scenes. Unknown empty-label records cannot be used as negatives without review. This is not a minor reporting gap: precision depends on the evaluated negative context, and a detector can appear strong on positive-only or incomplete-label data while producing unacceptable alerts in actual use.")
                ],
            },
            {
                "title": "7.12 Confusion Matrix Analysis Where Available",
                "blocks": [
                    ("p", "No verified image-level confusion matrix is presented because the available records do not establish a complete semantically adjudicated positive/negative set. The box-matching diagnostics are reported as matches and unmatched counts, with their confidence and IoU settings. Converting these to a conventional confusion matrix would imply a verified ground truth that the evidence does not support."),
                    ("p", "A future evaluation can compute per-class precision, recall, F1, AP, and confusion analyses after the annotation protocol defines how to treat ignored regions, uncertain boxes, empty images, and class disagreements. Reviewers should also examine error examples, not only aggregate values.")
                ],
            },
            {
                "title": "7.13 Backend and API Testing",
                "blocks": [
                    ("p", "The repository's backend test suite completed with 103 passing tests and one non-failing Pydantic deprecation warning in the source review. Tests are present for uploads, dataset APIs, detector regression, training workflows, alerts, health, camera paths, and candidate handling. The reported test count is a suite-level result; this dissertation does not infer line coverage or claim that every production integration is represented."),
                    ("p", "Automated tests provide evidence about the code paths exercised by the test environment. They do not establish that the deployed Supabase service, ESP32-CAM firmware, camera network, or final demo configuration was available at the time of testing.")
                ],
            },
            {
                "title": "7.14 Integration and Workflow Testing",
                "blocks": [
                    ("p", "The application code and automated tests cover backend interfaces and dataset-manager behavior. The documented end-to-end workflow is: inspect an archive, import it, edit annotations, record review decisions, validate, preview eligible records, export a dataset, and deliberately start a candidate run. The workflow itself is implemented, but no separately measured completion time or human-usability study is available."),
                    ("p", "The complete farm loop from device capture through Supabase write, backend read, analysis, and operator action was not source-verified. It is therefore listed as a future deployment integration test rather than a successful end-to-end result.")
                ],
            },
            {
                "title": "7.15 User-Interface and Edge-Case Testing",
                "blocks": [
                    ("p", "The repository contains browser UI and test coverage for relevant API behavior. Screenshots in this dissertation show interface structure, not a scored usability test. Input tests should include empty files, MIME/content mismatch, corrupted images, oversize files, extreme dimensions, unsafe ZIP paths, undeclared classes, non-finite coordinates, out-of-bounds boxes, and contradictory review states."),
                    ("p", "The current implementation contains guards for many of these cases. A comprehensive user-interface study, accessibility audit, mobile browser matrix, and production network test are not claimed unless documented separately. The responsive web interface should not be confused with a validated native mobile client.")
                ],
            },
            {
                "title": "7.16 Annotation Studio Functional Evaluation",
                "blocks": [
                    ("p", "The Annotation Studio provides the central human-in-the-loop contribution. It supports archive inspection/import, dataset browsing, source-label filtering, manual boxes, class selection, drafts, positive and negative confirmation, uncertainty/rejection/skip states, history, structural validation, reviewed export, and split-related operations. The API enforces positive/negative consistency and coordinate bounds before saving."),
                    ("p", "The workflow improves traceability by linking edits to image identifiers, revisions, and review events. It does not guarantee semantic correctness, inter-annotator agreement, or unbiased sampling. Those properties require an explicit review study and remain future evaluation work."),
                    ("table", "annotation_features")
                ],
            },
            {
                "title": "7.17 End-to-End Workflow Analysis",
                "blocks": [
                    ("p", "A useful end-to-end interpretation separates four checkpoints: source data inspection, human-reviewed annotation, dataset export, and candidate evaluation. At each transition, an artifact should be retained: archive inspection report, annotation revisions and review states, export manifest, and candidate run metadata. If one artifact is missing, downstream metrics become harder to reproduce."),
                    ("p", "For inference, a corresponding trace should preserve input identity, selected checkpoint hash, threshold configuration, post-processing settings, output boxes, and human review. Current endpoints return structured outputs and diagnostics, but the study does not claim a complete immutable inference ledger for every farm observation.")
                ],
            },
            {
                "title": "7.18 Interpretation of Findings",
                "blocks": [
                    ("p", "The mushroom candidate demonstrates that retraining alone does not guarantee improvement. Although its test precision is slightly higher, its recall and both reported mAP values are lower than the production baseline, so the candidate was not selected. That decision is consistent with the project's stated evidence boundary and avoids promoting a model based on a single favorable metric."),
                    ("p", "The contamination candidate's source-split results are numerically strong relative to its stored annotations, but the overlap with the older production training split prevents an independent comparison. Missing confirmed negatives and unresolved semantics further constrain their meaning. The correct conclusion is that a candidate was trained and evaluated but not promoted, with several validity questions still open.")
                ],
            },
            {
                "title": "7.19 Threats to Validity",
                "blocks": [
                    ("p", "Construct validity is limited by unresolved definitions of contamination and uncertain target labels. Internal validity is threatened by historical training overlap for contamination and unknown historical overlap for the mushroom baseline. External validity is limited by the absence of independent farm data and background/empty examples. Measurement validity is limited because unmatched boxes have not been visually adjudicated."),
                    ("p", "Reproducibility is also affected by dataset-version drift, unavailable device-side code, and the need to verify the deployed checkpoint configuration. The safeguards are to retain exact manifests and checkpoint hashes, freeze the evaluation set, document hardware/cloud setup, and report confidence intervals or repeated trials only after a suitable protocol is available.")
                ],
            },
            {
                "title": "7.20 Confirmatory Evaluation Protocol",
                "blocks": [
                    ("p", "A confirmatory study should begin by defining separate target rubrics for mushroom localization and visible contamination regions. The contamination rubric should specify inclusion and exclusion examples, how mixed or occluded regions are handled, how non-contamination substrate is treated, and which cases are intentionally ignored. Reviewers should label images without seeing model predictions, and disagreements should be adjudicated according to a documented procedure."),
                    ("p", "The study should build a data manifest that records source archive, image hash, capture session, bag or cultivation-cycle group where available, split assignment, class mapping, and label-review state. Exact and near-duplicate analysis should be performed before partitioning; groups that share a capture burst or physical scene should remain in one partition. The final test should be frozen and kept separate from threshold tuning."),
                    ("p", "The evaluation should include verified positive and negative examples from the intended operating environment. On the validation partition, choose task-specific thresholds and state the cost assumptions. On the held-out test, report per-class precision, recall, F1 at the fixed threshold, mAP at stated IoU conventions, and negative-set false-alert behavior. Provide representative error cases with reviewer adjudication and separate box-localization disagreement from class-semantic disagreement."),
                    ("p", "For a production comparison, evaluate the candidate and production checkpoints on the same independent test set and record each checkpoint hash and historical training provenance. If provenance cannot be recovered, describe the comparison as partially independent or diagnostic. Include the device, camera, image dimensions, lighting context, and capture unit in the test report so that performance is interpretable beyond an aggregate score.")
                ],
            },
            {
                "title": "7.21 Interpreting Annotation-Relative Diagnostics",
                "blocks": [
                    ("p", "At the fixed confidence and IoU settings, the mushroom comparison includes 84 images and 1,194 stored boxes. The baseline matched 840 stored boxes, with 183 unmatched predictions and 354 unmatched annotations; the candidate matched 779, with 182 unmatched predictions and 415 unmatched annotations. These counts describe geometric agreement with the stored labels under the chosen matching procedure. They are not a human-verified confusion matrix."),
                    ("p", "An unmatched prediction can be a false positive, a valid object absent from the annotation, or a box that fails the IoU criterion despite identifying the right object. An unmatched annotation can be a missed object, a semantically incorrect label, an ambiguous region, or a localization mismatch. The counts are useful for prioritizing review, but only adjudication can determine which interpretation applies to an individual case."),
                    ("p", "The small difference in unmatched-prediction counts between the two checkpoints does not cancel the increase in unmatched annotations for the candidate, nor does any one count establish overall superiority. Metric comparison should include the complete precision, recall, and mAP results, identical evaluation settings, known checkpoint provenance, and uncertainty from the finite sample. Because baseline historical training overlap was not measured, even an internally consistent table remains limited as an estimate of generalization."),
                    ("p", "A useful follow-up is a blinded review of stratified examples from each diagnostic category, including matched pairs and unmatched boxes. Reviewers should see the image and annotation but not the checkpoint identity, then record class correctness, localization acceptability, ambiguity, and missing-label status. This audit would estimate how much of each disagreement category reflects model behavior versus label quality.")
                ],
            },
            {
                "title": "7.22 Chapter Summary",
                "blocks": [
                    ("p", "The available results support a cautious engineering conclusion: the application and annotation workflows are implemented, the backend test suite passes, and candidate model experiments were recorded. The mushroom candidate was not promoted because recall and mAP declined. The contamination candidate remains unpromoted because of test overlap, missing negatives, unresolved annotation semantics, and absent farm validation. No biological or farm-accuracy claim follows from these metrics.")
                ],
            },
        ],
    },
    {
        "number": 8,
        "title": "SUMMARY, CONTRIBUTIONS, LIMITATIONS, AND FUTURE ENHANCEMENTS",
        "sections": [
            {
                "title": "8.1 Summary of the Problem and Objectives",
                "blocks": [
                    ("p", "This dissertation examined how a mushroom-farm proof of concept can connect browser-based image screening with a disciplined process for preparing object-detection data. The project sought to localize mushrooms, screen separately for visible contamination regions, provide dashboard access to configured observations, and support manual annotation with explicit review status and export."),
                    ("p", "The central objective was not to claim that a detector diagnoses crop health. Instead, the work documented the implementation and the evidence available to evaluate it, while identifying the additional data and review required to make stronger performance claims.")
                ],
            },
            {
                "title": "8.2 Summary of the Implemented System",
                "blocks": [
                    ("p", "MycoField comprises a browser dashboard, FastAPI backend, task-specific YOLO-based inference paths, local dataset persistence, and a manual Annotation Studio. The application validates uploaded image types and sizes, returns screening results and annotated images, and can read configured farm observations through Supabase paths. The team reports ESP32-CAM and DHT22 hardware in the deployment; device firmware and its cloud writer are outside the repository."),
                    ("p", "The Annotation Studio supports the workflow from ZIP inspection to reviewed YOLO export. It preserves source archives, separates folder labels from detection classes, stores revision and review history, and requires explicit confirmed-negative decisions. Creating an export does not train a model or modify production checkpoints.")
                ],
            },
            {
                "title": "8.3 Main Engineering Contributions",
                "blocks": [
                    ("p", "The first contribution is a modular browser-to-backend integration for separate mushroom and contamination screening. The second is a task-aware post-processing pipeline for mushroom proposals that combines primary/support model agreement, tiling, duplicate suppression, and scene-object filtering. The third is a local data workflow that makes annotation states and dataset export explicit."),
                    ("p", "A further contribution is the evidence-focused model-selection record. Candidate outputs remain separate from production, and the dissertation explains why available metrics do not justify promotion. This makes the report more useful for follow-up engineering than a result narrative that reports only favorable scores.")
                ],
            },
            {
                "title": "8.4 Contribution of Annotation Studio",
                "blocks": [
                    ("p", "Annotation Studio contributes a practical layer between raw archives and training-ready data. Its value lies in provenance and process: an archive is inspected before import, boxes are edited against the source image, class IDs are checked, review decisions are stored, and only eligible records proceed to export. The tool can preserve uncertain cases rather than forcing them into a training label."),
                    ("p", "The studio improves structural discipline but cannot guarantee that an annotator's class judgment is correct. Future work should measure inter-annotator agreement, conduct expert adjudication on a representative sample, and record the label rubric. Those steps are essential before the resulting data can be treated as a trusted benchmark.")
                ],
            },
            {
                "title": "8.5 Mushroom Detection Findings",
                "blocks": [
                    ("p", "The reported mushroom comparison indicates that the candidate did not outperform the production baseline on recall, mAP@50, or mAP@50-95. The candidate's modest precision increase does not offset those declines for a general claim of superiority. The candidate remained unpromoted."),
                    ("p", "The baseline's training overlap with the evaluation images is not measured, and the comparison dataset contains no background/empty scenes for hard-negative testing. The reported metrics are therefore useful diagnostics on a supplied split, not an independent farm performance estimate.")
                ],
            },
            {
                "title": "8.6 Contamination Screening Findings",
                "blocks": [
                    ("p", "The clean contamination candidate achieved the documented test metrics against its source annotations. Yet 107 of 111 test images overlap the older production checkpoint's training split, no confirmed negatives exist, semantic quality is not measured, and farm accuracy is not measured. The candidate was not promoted."),
                    ("p", "The supplied-image threshold diagnostic and uncertain sample audit raise questions that should be investigated with a reviewed test set. They do not prove that all labels are incorrect or that the production model is broadly ineffective. The appropriate next step is targeted label and threshold review, not a broad claim.")
                ],
            },
            {
                "title": "8.7 Testing and Integration Findings",
                "blocks": [
                    ("p", "The automated backend suite completed with 103 passing tests and one non-failing deprecation warning. Candidate dataset validation and model-evaluation reports provide additional evidence about particular software/data paths. No end-to-end firmware/cloud reliability, sensor calibration, live-camera uptime, or farm performance result is reported."),
                    ("p", "The work demonstrates that software integration and careful evidence qualification can coexist: application routes and annotation workflows can be described in detail without claiming that unverified external dependencies were validated.")
                ],
            },
            {
                "title": "8.8 Limitations of Dataset Quality and Evaluation",
                "blocks": [
                    ("p", "Contamination labels require semantic review; empty labels are unknown rather than negatives; and the clean contamination candidate has no confirmed-negative examples. Mushroom baseline training overlap is not known. The candidate test results are tied to their source annotations and are not independently adjudicated."),
                    ("p", "The dataset reports also contain version/count differences across project artifacts. To avoid mixing experiments, this dissertation uses the counts associated with the exact candidate comparison or contamination report. Future work should publish a frozen dataset manifest with hashes, splits, classes, inclusion rules, and a documented audit trail.")
                ],
            },
            {
                "title": "8.9 Limitations of Hardware and Deployment Evidence",
                "blocks": [
                    ("p", "ESP32-CAM, DHT22, and Supabase are described as a team-reported setup. The firmware, wiring map, and device-side writer are not present in the checked-in repository. The dashboard's cloud read path therefore cannot independently substantiate the full device-to-cloud lifecycle."),
                    ("p", "The active checkpoint and thresholds must be confirmed on the final demonstration system. Network and camera conditions can differ from development. No sensor calibration, throughput, latency, power, or operational uptime values are asserted.")
                ],
            },
            {
                "title": "8.10 Limitations of Independent Farm Validation",
                "blocks": [
                    ("p", "Farm generalization is not measured. External or source-dataset performance cannot substitute for images collected under the intended camera, substrate, bag, lighting, crop age, and operator conditions. A future validation protocol should reserve independent cultivation cycles or farm units rather than random frames from the same scene."),
                    ("p", "The test design should include both positive and confirmed-negative images, report conditions and failure categories, and avoid reusing farm-validation images for tuning. If the sample is small, uncertainty should be reported and claims should remain limited.")
                ],
            },
            {
                "title": "8.11 Limitations of Longitudinal Growth Analysis",
                "blocks": [
                    ("p", "No fixed-CCTV Day 1-Day 14 sequence or persistent cultivation-bag identity is present in the reviewed evidence. Current static-image detections cannot be interpreted as growth trajectories. Growth-stage estimation, cap-size change, harvest readiness, and contamination timelines remain future work."),
                    ("p", "A temporal study must address camera movement, occlusion, cluster growth and merging, lighting changes, sensor synchronization, bag identity, and biological ground truth. It should begin with a data-collection and annotation protocol rather than with model architecture selection.")
                ],
            },
            {
                "title": "8.12 Future Dataset Collection Strategy",
                "blocks": [
                    ("p", "The first future stage is to freeze the task definitions and annotation handbook. Collect images across multiple bags and cultivation cycles, record timestamps and relevant conditions, preserve original files, and document camera geometry. Sample both clear and candidate-contamination scenes so that confirmed negatives are part of the dataset rather than inferred from missing labels."),
                    ("p", "The next stage is independent human review. Annotators should label a representative sample independently, resolve disagreements under a written rubric, and preserve uncertain cases. Split by cultivation bag, capture session, or farm unit where feasible; publish hashes and group identifiers; and reserve a genuinely untouched test set."),
                    ("p", "Sampling should span the expected range of crop stages, camera distances, viewpoints, substrate appearance, lighting, occlusion, and operational conditions. The sample should not be selected only from images where an initial detector already proposes a box; such selection would hide missed detections and bias the measured recall. A sampling log should account for every image selected, excluded, or rejected and state why."),
                    ("p", "Data governance should establish who may access raw farm imagery, how long images are retained, whether faces or identifying details can appear, and how a request to remove an image is handled. Dataset versions should be immutable after a model is evaluated; corrected labels should create a new version and trigger a documented re-evaluation rather than silently changing the benchmark.")
                ],
            },
            {
                "title": "8.13 Future Fixed-Camera Monitoring",
                "blocks": [
                    ("p", "A fixed-camera pilot should determine field of view, mounting stability, illumination, capture interval, image storage, and bag association before training a temporal model. The Day 1-Day 14 plan should include practical handling for missing frames, device downtime, crop obstruction, and change in camera pose."),
                    ("p", "A collection should be treated as a prospective dataset, with protocol deviations recorded. Images should be linked to environmental readings through a documented time tolerance and timezone policy. The camera is a proposed next step, not an implemented feature of the current POC.")
                ],
            },
            {
                "title": "8.14 Future Tracking and Growth Measurement",
                "blocks": [
                    ("p", "After time-series data and ground truth exist, a tracking study can associate detected clusters or bags across frames. Detection boxes alone are not persistent identities. Evaluation should measure association errors and track fragmentation before using tracks to estimate growth."),
                    ("p", "Physical size estimation requires a scale reference, calibrated geometry, depth data, or another validated mapping from pixels to dimensions. Growth-stage and harvest-readiness labels require agronomic definitions and independent assessment. A future model should report task-specific errors, confidence intervals, and performance under camera and crop variation.")
                ],
            },
            {
                "title": "8.15 Future Contamination Evaluation",
                "blocks": [
                    ("p", "The immediate contamination priority is a blinded semantic audit of representative boxes and a curated set of confirmed-negative scenes. The test set should be independent at image, capture-session, and checkpoint-training levels. Uncertain examples should have a documented adjudication outcome or remain excluded."),
                    ("p", "Threshold selection should be performed on a validation set using a stated operational cost trade-off, then frozen before the final test. Report precision-recall curves, class-specific AP, false-alert behavior on negatives, and error examples. Only after this protocol should a model be considered for promotion."),
                    ("p", "Before changing the production threshold, replay a fixed, consented set of images through the currently selected checkpoint and preserve both high-threshold alerts and low-threshold review candidates. A reviewer should record whether each candidate is actionable, visually uncertain, or outside the class definition. The resulting threshold report should include how many cases move between states as the threshold changes, without describing unreviewed outputs as validated labels.")
                ],
            },
            {
                "title": "8.16 Future System Improvements",
                "blocks": [
                    ("p", "System improvements should prioritize reproducibility and visibility: deployment manifests, checkpoint hashes, explicit version banners, structured inference logs, stable cloud error messages, and export manifests bound to immutable data hashes. These changes support auditability without implying a new machine-learning capability."),
                    ("p", "Further engineering can include authentication and role controls if the application is deployed to multiple users, managed retention for farm images, accessibility checks, and an automated smoke-test environment. These features are future proposals; their inclusion in a roadmap is not a claim of current implementation."),
                    ("table", "future_priorities")
                ],
            },
            {
                "title": "8.17 Release and Research Readiness Gates",
                "blocks": [
                    ("p", "A future release should pass three distinct gates rather than treating a successful build as evidence of operational readiness. The software gate covers versioned configuration, valid and invalid image handling, visible failure states, and confirmation that the displayed screening state matches the configured checkpoint and threshold. The data gate covers reviewed labels, explicit negatives, group-aware splits, and an untouched test manifest. The field gate covers the intended camera, lighting, network, cloud-read, and device-write paths."),
                    ("p", "A model-promotion decision should be made only after the data and field gates are satisfied. The candidate and production checkpoint should be evaluated on the same independent test sample, with the selection threshold fixed in advance and performance reported for both positive and negative cases. Human adjudication should be available for ambiguous examples, and operational costs such as missed events and review burden should be stated before a threshold is chosen."),
                    ("p", "If a gate fails, the appropriate outcome is a documented limitation or a return to data collection and review, not an informal adjustment of the claim. This decision framework separates prototype completeness from evidence of suitability and provides a practical route for extending the present work without presenting planned capabilities as already delivered.")
                ],
            },
            {
                "title": "8.18 Final Conclusion",
                "blocks": [
                    ("p", "MycoField demonstrates a software proof of concept that connects browser-based mushroom and contamination screening with a structured manual annotation workflow. The Annotation Studio is a substantial contribution because it makes review state, label history, and export eligibility explicit. The available mushroom and contamination experiments are informative but constrained by source-data, overlap, and semantic-validity limitations."),
                    ("p", "The dissertation's final conclusion is deliberately bounded: the system's software workflows are implemented and the backend test suite passes, but independent farm accuracy and biological diagnosis are not established. Mushroom growth tracking, fixed-camera longitudinal capture, and harvest-readiness analysis remain future research. A carefully reviewed, leakage-aware farm dataset is the necessary next step.")
                ],
            },
        ],
    },
]

TABLES = {
    "scope": {
        "title": "Implemented proof-of-concept scope and future work",
        "headers": ["Area", "Current evidence", "Boundary"],
        "rows": [
            ["Image screening", "Browser upload; FastAPI; separate mushroom and contamination paths", "Screening output is not diagnosis"],
            ["Annotation", "Manual boxes, classes, review states, history, validation, YOLO export", "No automatic annotation or semantic guarantee"],
            ["Farm data", "Team-reported ESP32-CAM/DHT22; configured Supabase read paths", "Firmware and device-side writer are external"],
            ["Longitudinal analysis", "Not implemented as a validated deliverable", "Fixed CCTV, tracking, growth, readiness are future work"],
        ],
    },
    "literature": {
        "title": "Selected literature comparison by task and relevance",
        "headers": ["Study", "Task and method", "Evidence or contribution", "Limit / relevance to MycoField"],
        "rows": [
            ["Yin et al. (2022) [3]", "Critical review of mushroom-industry vision and ML", "Maps multiple application directions", "Review context; not a MycoField benchmark"],
            ["Lu and Liaw (2020) [4]", "CNN-based mushroom-cap image measurement", "Studies image-based cap measurement", "Measurement requires geometry/scale; not current POC output"],
            ["Chen et al. (2023) [5]", "Morphology and marker-controlled watershed segmentation", "Separates A. bisporus in cultivation imagery", "Segmentation task differs from box detection"],
            ["Chen et al. (2023) [2]", "Improved YOLOv5s for A. bisporus detection", "Mushroom localization in cultivation scenes", "Different dataset and model; scores not comparable"],
            ["Duman et al. (2024) [6]", "Annotated oyster images with environmental context", "Dataset resource for ML research", "Dataset provenance does not establish farm transfer"],
            ["Zakeri et al. (2024) [7]", "M18K RGB-D detection/instance-segmentation benchmark", "18,000+ instances in 423 RGB-D pairs", "Preprint and RGB-D setup differ from this RGB POC"],
            ["Charisis et al. (2025) [8]", "Mask R-CNN-based time-lapse cluster tracking", "Studies temporal growth monitoring", "Requires sequence/identity data absent here"],
            ["Albayrak et al. (2025) [9]", "Pretrained models for A. bisporus disease classification", "Image-level disease-classification study", "Classification is not contamination-box screening"],
            ["Redmon et al. (2016) [1]", "Single-stage YOLO detection formulation", "Foundational object-detection architecture", "Method context only; not the configured checkpoint"],
            ["He et al. (2017) [10]", "Mask R-CNN instance segmentation", "Extends detection with instance masks", "Masks require different labels and evaluation"],
        ],
    },
    "functional": {
        "title": "Functional requirements and implementation status",
        "headers": ["ID", "Requirement", "Status", "Verification"],
        "rows": [
            ["FR-01", "Accept supported still images and return explicit input errors", "Implemented", "Upload/API tests; source inspection"],
            ["FR-02", "Provide mushroom localization as a distinct task", "Implemented", "Detector evaluation and inference-route tests"],
            ["FR-03", "Provide separate contamination-region screening", "Implemented", "Candidate report; inference-route tests"],
            ["FR-04", "Inspect a ZIP before confirmed import", "Implemented", "Dataset API tests"],
            ["FR-05", "Create/edit boxes and assign declared detection classes", "Implemented", "Annotation API validation and UI workflow"],
            ["FR-06", "Record explicit review state and history", "Implemented", "Dataset API tests and schema inspection"],
            ["FR-07", "Validate and export reviewed YOLO data", "Implemented", "Dataset API tests; export manifest"],
            ["FR-08", "Track individual bags and growth across dates", "Future", "Requires fixed-camera time series and ground truth"],
            ["FR-09", "Promote a candidate automatically after training", "Not implemented", "Promotion is a separate explicit decision"],
        ],
    },
    "nonfunctional": {
        "title": "Non-functional requirements and evidence boundary",
        "headers": ["ID", "Requirement", "Implementation approach", "Evidence boundary"],
        "rows": [
            ["NFR-01", "Input integrity", "MIME/content, byte, pixel, decode checks", "Backend behavior; not full security certification"],
            ["NFR-02", "Data provenance", "Original archives and local working copies", "Local dataset-manager records"],
            ["NFR-03", "Traceable annotation", "Revision and review-event records", "Traceability does not verify semantic truth"],
            ["NFR-04", "Task separation", "Distinct inference paths and class meanings", "Screening outputs are not diagnosis"],
            ["NFR-05", "Maintainability", "Separate routes, services, models, and UI", "Repository structure; no maintainability study"],
            ["NFR-06", "Operational availability", "Explicit errors for model/network failures", "No uptime or latency study"],
            ["NFR-07", "Privacy", "No secrets or personal data in dissertation", "No formal privacy impact assessment"],
        ],
    },
    "traceability": {
        "title": "Requirement-to-test traceability",
        "headers": ["Requirement group", "Verification method", "Evidence available", "Result status"],
        "rows": [
            ["Image upload and error handling", "Automated backend tests; source review", "Backend suite; route/helper implementation", "Suite passed; no coverage percentage claimed"],
            ["Dataset archive and annotation APIs", "API tests and schema review", "Dataset tests and SQLAlchemy models", "Covered by passing suite; no manual usability score"],
            ["Mushroom candidate quality", "Held-out dataset evaluation", "Comparison JSON and baseline report", "Measured; baseline historical overlap unknown"],
            ["Contamination candidate quality", "Dataset metrics plus leakage/label review", "Candidate comparison and clean-data report", "Measured on source split; not independent farm evidence"],
            ["Hardware/cloud write path", "Device-to-cloud end-to-end test", "Team-reported deployment; writer source absent", "Not independently verified"],
            ["Longitudinal growth", "Bag-linked time-series validation", "No validated sequence evidence", "Future work"],
        ],
    },
    "metric_definitions": {
        "title": "Object-detection evaluation measures",
        "headers": ["Measure", "Definition", "Interpretation and caveat"],
        "rows": [
            ["Precision", "TP / (TP + FP)", "Share of matched predictions among predictions; depends on label completeness and matching rule"],
            ["Recall", "TP / (TP + FN)", "Share of annotated targets matched; missing labels can distort interpretation"],
            ["F1", "2PR / (P + R)", "Harmonic mean at a selected operating point; not reported for mushroom comparison"],
            ["IoU", "Area intersection / area union", "Geometric overlap between predicted and reference boxes"],
            ["AP", "Area under a class precision-recall curve", "Depends on evaluator's ranking, matching, and interpolation convention"],
            ["mAP@50", "Mean AP at IoU = 0.50", "More permissive localization criterion than averaged multi-IoU AP"],
            ["mAP@50-95", "Mean AP from IoU 0.50 to 0.95 in 0.05 steps", "Stricter localization summary; still annotation-relative"],
        ],
    },
    "work_breakdown": {
        "title": "Work breakdown and milestone status",
        "headers": ["Work package", "Activities", "Status supported by evidence"],
        "rows": [
            ["Scope and requirements", "Define task boundaries and evidence rules", "Documented in Review 2 and project reports"],
            ["Inference integration", "Upload validation, separate model paths, dashboard output", "Implemented; backend tests pass"],
            ["Dataset management", "Inspect/import, edit labels, review, validate, export", "Implemented in repository"],
            ["Candidate experiments", "Prepare splits, train candidates, evaluate reports", "Recorded; candidates not promoted"],
            ["Semantic audit", "Review ambiguous contamination targets and negatives", "Incomplete; 24-target sample remained uncertain"],
            ["Deployment reproduction", "Archive device firmware and writer/configuration", "Pending; source is external"],
            ["Farm validation", "Independent, group-aware field evaluation", "Not measured"],
            ["Longitudinal study", "Fixed-camera sequence and growth analysis", "Future work"],
        ],
    },
    "risks": {
        "title": "Risk analysis and mitigation",
        "headers": ["Risk", "Consequence", "Current mitigation/evidence", "Next action"],
        "rows": [
            ["Uncertain contamination labels", "Biased AP and misleading errors", "24 sampled targets remained uncertain", "Expert rubric and blinded adjudication"],
            ["No confirmed-negative set", "False-alert behavior unknown", "665 empty-label records excluded as unknown", "Collect and explicitly confirm negatives"],
            ["Production-test overlap", "Invalid independent comparison", "107/111 contamination test images overlap old production training", "Use a new untouched, group-level holdout"],
            ["Unknown mushroom baseline overlap", "Baseline generalization uncertain", "Historical training path unavailable", "Recover provenance or qualify comparison"],
            ["Dataset version drift", "Counts and results may be mismatched", "Reports are kept task/version-specific", "Freeze hashes, splits, and manifests"],
            ["Unverified device writer", "Deployment claims not reproducible", "Boundary disclosed", "Archive firmware, wiring map, and cloud protocol"],
            ["Threshold mistaken for diagnosis", "Unsafe interpretation of output", "Separate task language and review threshold", "Validate thresholds and human escalation"],
            ["Future tracking claimed prematurely", "Unsupported growth conclusions", "Clearly marked future scope", "Collect linked time series and ground truth"],
        ],
    },
    "dataset_inventory": {
        "title": "Candidate dataset inventory tied to evaluation reports",
        "headers": ["Task/report", "Images", "Boxes", "Split", "Key caveat"],
        "rows": [
            ["Mushroom candidate comparison", "555", "8,243", "388 / 83 / 84", "One-class mushroom detection; baseline historical overlap not measured"],
            ["Clean contamination candidate", "742 labeled", "786", "520 / 111 / 111", "665 empty labels are unknown/excluded; zero confirmed negatives"],
        ],
    },
    "dataset_splits": {
        "title": "Dataset split counts and validation context",
        "headers": ["Dataset", "Train", "Validation", "Test", "Leakage/independence context"],
        "rows": [
            ["Mushroom candidate comparison", "388", "83", "84", "Baseline historical overlap cannot be ruled out"],
            ["Clean contamination candidate", "520", "111", "111", "107/111 test images overlap older production training"],
        ],
    },
    "mushroom_results": {
        "title": "Mushroom detector metrics from the comparison report",
        "headers": ["Checkpoint role", "Split", "Precision", "Recall", "mAP@50", "mAP@50-95"],
        "rows": [
            ["Production baseline (read-only)", "Validation", "0.7573", "0.7035", "0.7900", "0.4418"],
            ["Candidate (not selected)", "Validation", "0.7074", "0.6777", "0.7370", "0.3971"],
            ["Production baseline (read-only)", "Test (84 images)", "0.7966", "0.7404", "0.8104", "0.4776"],
            ["Candidate (not selected)", "Test (84 images)", "0.8023", "0.6441", "0.7496", "0.4147"],
        ],
    },
    "mushroom_diagnostics": {
        "title": "Mushroom test-set annotation-relative box diagnostics",
        "headers": ["Checkpoint", "Images", "Reference boxes", "Matches", "Unmatched predictions", "Unmatched annotations"],
        "rows": [
            ["Production baseline", "84", "1,194", "840", "183", "354"],
            ["Candidate", "84", "1,194", "779", "182", "415"],
        ],
        "note": "Diagnostic settings: confidence 0.25, IoU 0.50, image size 640. Unmatched boxes are relative to stored annotations, not visually verified errors.",
    },
    "contamination_inventory": {
        "title": "Clean contamination candidate data and validation",
        "headers": ["Property", "Recorded value", "Interpretation"],
        "rows": [
            ["Labeled images / boxes", "742 / 786", "Candidate-report counts"],
            ["Train / validation / test", "520 / 111 / 111", "Image split counts"],
            ["Empty-label records", "665", "Unknown and excluded; not verified negatives"],
            ["Confirmed-negative images", "0", "Negative false-positive performance unavailable"],
            ["Exact/near duplicate pairs", "0 / 0", "Within reported candidate validation"],
            ["Group leakage / structural errors", "0 / 0", "Structural pass does not establish semantic correctness"],
        ],
    },
    "contamination_results": {
        "title": "Clean contamination candidate metrics against stored annotations",
        "headers": ["Checkpoint role", "Split", "Precision", "Recall", "F1", "mAP@50", "mAP@50-95"],
        "rows": [
            ["Candidate (not promoted)", "Validation", "0.7817", "0.7221", "0.7507", "0.7099", "0.5959"],
            ["Candidate (not promoted)", "Test (111 images)", "0.8867", "0.8270", "0.8558", "0.8771", "0.6590"],
        ],
        "note": "107/111 test images overlap the older production checkpoint's training split. Metrics are annotation-relative; semantic quality, confirmed-negative performance, independent production comparison, and farm performance are not measured.",
    },
    "contamination_diagnostics": {
        "title": "Contamination test-set annotation-relative diagnostic",
        "headers": ["Images", "Reference boxes", "Matches", "Unmatched predictions", "Unmatched annotations", "Settings"],
        "rows": [
            ["111", "123", "96", "15", "27", "Confidence 0.25; IoU 0.50"],
        ],
        "note": "Counts are relative to source annotations, not visually adjudicated false positives or false negatives.",
    },
    "annotation_features": {
        "title": "Annotation Studio functions and evidence boundaries",
        "headers": ["Function", "Implemented behavior", "What it does not establish"],
        "rows": [
            ["Archive import", "Inspect ZIP, then explicitly import a working copy", "Does not verify source-label semantics"],
            ["Box editing", "Draw/edit/remove normalized boxes; select classes", "Does not automatically annotate images"],
            ["Review state", "Draft, confirmed, confirmed-negative, uncertain, rejected, skipped, unknown", "An empty label alone is not a confirmed negative"],
            ["History", "Store box revisions and review events", "Does not prove independent reviewer agreement"],
            ["Validation", "Check structure, classes, coordinates, statistics", "Does not guarantee biological/visual correctness"],
            ["Export", "Preview eligible records and create YOLO dataset on confirmation", "Does not start training or promote a checkpoint"],
        ],
    },
    "future_priorities": {
        "title": "Staged future development priorities",
        "headers": ["Stage", "Deliverable", "Acceptance evidence"],
        "rows": [
            ["1. Freeze scope", "Task definitions, class rubric, checkpoint/config manifest", "Versioned hashes and signed-off annotation protocol"],
            ["2. Review labels", "Adjudicated positives, uncertain cases, verified negatives", "Audit records and reviewer agreement summary"],
            ["3. Build independent data", "Bag/cycle-grouped farm collection", "Untouched holdout with provenance and conditions"],
            ["4. Evaluate thresholds", "Frozen threshold and task-specific model report", "Precision/recall/AP plus negative false-alert analysis"],
            ["5. Verify deployment", "Device firmware, cloud writer, read path, camera fallback", "Reproducible end-to-end log and configuration"],
            ["6. Study time series", "Fixed-camera linked sequence and tracking ground truth", "Track and measurement metrics on independent sequences"],
        ],
    },
}

FIGURES = {
    "architecture": "High-level MycoField architecture and verified boundaries",
    "mushroom_pipeline": "Mushroom detection, support agreement, tiling, and filtering pipeline",
    "contamination_pipeline": "Separate contamination-screening path and threshold states",
    "annotation_workflow": "Human annotation workflow with explicit review decisions",
    "dataset_lifecycle": "Dataset archive inspection through reviewed YOLO export and separate training",
    "data_flow": "Data-flow separation for farm records, local annotations, exports, and models",
    "local_cloud_flow": "Local and cloud persistence boundaries",
    "use_case": "UML use-case view for operator, annotator, and dataset maintainer",
    "component": "Software component diagram with external deployment boundary",
    "inference_flow": "Activity diagram for still-image validation and inference",
    "annotation_flow": "Activity diagram for annotation, review, validation, and export",
    "inference_sequence": "Sequence diagram for image upload and inference",
    "annotation_sequence": "Sequence diagram for annotation save and reviewed export",
    "data_model": "Verified local dataset-manager data model",
    "screenshot_import": "Annotation Studio: archive inspection and image upload",
    "screenshot_annotation": "Authentic Review 2 screenshot: manual box editing and review controls",
    "screenshot_library": "Authentic Review 2 screenshot: dataset library and annotation entry points",
    "screenshot_screening": "Authentic Review 2 screenshot: cloud screening and manual image-analysis panels",
}

ABBREVIATIONS = [
    ("AP", "Average Precision"),
    ("API", "Application Programming Interface"),
    ("CNN", "Convolutional Neural Network"),
    ("CV", "Computer Vision"),
    ("DHT22", "Digital temperature and relative-humidity sensor"),
    ("ESP32-CAM", "ESP32-based camera development board"),
    ("F1", "Harmonic mean of precision and recall"),
    ("FastAPI", "Python web framework used for API development"),
    ("IoU", "Intersection over Union"),
    ("IoT", "Internet of Things"),
    ("JSON", "JavaScript Object Notation"),
    ("mAP", "Mean Average Precision"),
    ("MIME", "Multipurpose Internet Mail Extensions"),
    ("ORM", "Object-Relational Mapper"),
    ("RGB", "Red, Green, Blue"),
    ("RGB-D", "Red, Green, Blue plus depth"),
    ("SQL", "Structured Query Language"),
    ("SQLite", "Embedded relational database engine"),
    ("UML", "Unified Modeling Language"),
    ("YOLO", "You Only Look Once"),
]

REFERENCES = [
    "[1] J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, \"You Only Look Once: Unified, Real-Time Object Detection,\" in Proc. IEEE Conf. Computer Vision and Pattern Recognition (CVPR), 2016. doi: 10.1109/CVPR.2016.91.",
    "[2] C. Chen, F. Wang, Y. Cai, S. Yi, and B. Zhang, \"An Improved YOLOv5s-Based Agaricus bisporus Detection Algorithm,\" Agronomy, vol. 13, no. 7, art. 1871, 2023. doi: 10.3390/agronomy13071871.",
    "[3] H. Yin, W. Yi, and D. Hu, \"Computer vision and machine learning applied in the mushroom industry: A critical review,\" Computers and Electronics in Agriculture, vol. 198, art. 107015, 2022. doi: 10.1016/j.compag.2022.107015.",
    "[4] C.-P. Lu and J.-J. Liaw, \"A novel image measurement algorithm for common mushroom caps based on convolutional neural network,\" Computers and Electronics in Agriculture, vol. 171, art. 105336, 2020. doi: 10.1016/j.compag.2020.105336.",
    "[5] C. Chen et al., \"A Novel Segmentation Recognition Algorithm of Agaricus bisporus Based on Morphology and Iterative Marker-Controlled Watershed Transform,\" Agronomy, vol. 13, no. 2, art. 347, 2023. doi: 10.3390/agronomy13020347.",
    "[6] S. Duman, A. Elewi, A. Hajhamed, R. Khankan, A. Souag, and A. Ahmed, \"A novel dataset of annotated oyster mushroom images with environmental context for machine learning applications,\" Data in Brief, vol. 57, art. 111074, 2024. doi: 10.1016/j.dib.2024.111074.",
    "[7] A. Zakeri et al., \"M18K: A Comprehensive RGB-D Dataset and Benchmark for Mushroom Detection and Instance Segmentation,\" arXiv preprint arXiv:2407.11275, 2024.",
    "[8] C. Charisis, S. Nuwayhid, and D. Argyropoulos, \"A novel Mask R-CNN-based tracking pipeline for oyster mushroom cluster growth monitoring in time-lapse image datasets,\" Computers and Electronics in Agriculture, vol. 237, art. 110590, 2025. doi: 10.1016/j.compag.2025.110590.",
    "[9] U. Albayrak et al., \"Classification and Analysis of Agaricus bisporus Diseases with Pre-Trained Deep Learning Models,\" Agronomy, vol. 15, no. 1, art. 226, 2025. doi: 10.3390/agronomy15010226.",
    "[10] K. He, G. Gkioxari, P. Dollár, and R. Girshick, \"Mask R-CNN,\" in Proc. IEEE Int. Conf. Computer Vision (ICCV), 2017, pp. 2980-2988. doi: 10.1109/ICCV.2017.322.",
    "[11] M. Everingham et al., \"The PASCAL Visual Object Classes (VOC) Challenge,\" International Journal of Computer Vision, vol. 88, pp. 303-338, 2010. doi: 10.1007/s11263-009-0275-4.",
    "[12] T.-Y. Lin et al., \"Microsoft COCO: Common Objects in Context,\" in Computer Vision - ECCV 2014, Lecture Notes in Computer Science, vol. 8693, 2014, pp. 740-755. doi: 10.1007/978-3-319-10602-1_48.",
    "[13] Ultralytics, \"YOLO11 Documentation.\" Available: https://docs.ultralytics.com/models/yolo11/. Accessed October 2026.",
    "[14] FastAPI, \"FastAPI Documentation.\" Available: https://fastapi.tiangolo.com/. Accessed October 2026.",
    "[15] SQLAlchemy, \"SQLAlchemy Documentation.\" Available: https://docs.sqlalchemy.org/. Accessed October 2026.",
]

APPENDICES = [
    {
        "title": "APPENDIX A - Configuration facts verified in source",
        "paragraphs": [
            "The values below are implementation configuration facts, not independently optimized operating points. They should be rechecked against the actual deployment before demonstration.",
        ],
        "table": "config",
    },
    {
        "title": "APPENDIX B - Annotation states and YOLO representation",
        "paragraphs": [
            "A YOLO object-detection label row contains class_id, x_center, y_center, width, and height. The four coordinates are normalized to the image dimensions. The application validates class membership, finite values, positive width/height, and image-boundary constraints.",
            "Confirmed positives require at least one box. Confirmed negatives require zero boxes and an explicit human decision. Draft, uncertain, rejected, skipped, unknown, and legacy unreviewed states are not interchangeable with a confirmed negative.",
        ],
        "table": "annotation_features",
    },
    {
        "title": "APPENDIX C - Selected API surface",
        "paragraphs": [
            "The following routes summarize the principal interfaces discussed in the dissertation. They are route names, not a claim that every endpoint was independently exercised against a production deployment.",
        ],
        "table": "api",
    },
    {
        "title": "APPENDIX D - Supplementary evaluation evidence",
        "paragraphs": [
            "The recorded diagnostic box matches use confidence 0.25 and IoU 0.50. The stored labels were not visually adjudicated for every unmatched prediction or annotation. No synthetic confusion matrix, latency chart, or training curve is supplied.",
        ],
        "table": "mushroom_diagnostics",
    },
    {
        "title": "APPENDIX E - Screenshot provenance",
        "paragraphs": [
            "Screenshots reproduced in Chapter 6 were extracted from the supplied Review 2 PDF. They are source captures, not recreated application states. They demonstrate visible interface organization only and should not be interpreted as proof of accuracy, cloud synchronization, or hardware connectivity.",
        ],
    },
    {
        "title": "APPENDIX F - Selected workflow pseudocode",
        "paragraphs": [
            "Inspect archive; show structural report; wait for user confirmation; import a working copy; review images and labels; record explicit annotation state; validate eligible labels; preview splits and class mapping; require explicit export confirmation; start candidate training only through a separate deliberate action; evaluate on a frozen test set; decide promotion separately.",
        ],
    },
]

EXTRA_TABLES = {
    "config": {
        "title": "Verified inference configuration values",
        "headers": ["Setting", "Value", "Scope"],
        "rows": [
            ["Mushroom primary/support confidence", "0.20 / 0.20", "Application inference helper"],
            ["Mushroom agreement IoU", "0.20", "Primary/support box agreement"],
            ["Mushroom tile size", "256; 512 for images with max dimension > 1,024", "Search views; 25% overlap"],
            ["Mushroom duplicate IoU", "0.35", "Greedy duplicate suppression"],
            ["Contamination alert threshold", "0.50", "Production screening decision"],
            ["Contamination review threshold", "0.10", "Combined upload review candidates"],
            ["Image upload limits", "10 MB; 40 megapixels", "Still-image inference route"],
        ],
        "note": "Configuration is not a calibration study; verify the final deployment checkpoint and settings.",
    },
    "api": {
        "title": "Selected MycoField API routes",
        "headers": ["Method and route", "Purpose"],
        "rows": [
            ["POST /api/v1/predict", "Validate and analyze a still image through mushroom and combined screening workflow"],
            ["POST /api/v1/predict-contamination", "Run the separate contamination screening endpoint"],
            ["POST /api/v1/predict-url", "Analyze a retrieved image URL"],
            ["POST /api/v1/predict-contamination-url", "Run contamination screening on a retrieved image URL"],
            ["POST /api/v1/datasets/inspect", "Inspect a ZIP archive before import"],
            ["POST /api/v1/datasets/{inspection_id}/import", "Import the inspected archive as a local working dataset"],
            ["PUT /api/v1/datasets/images/{image_id}/annotations", "Validate and save image annotations and review status"],
            ["POST /api/v1/datasets/images/{image_id}/review", "Record an explicit review-state change"],
            ["GET /api/v1/datasets/{dataset_id}/validate", "Report structural validation findings"],
            ["GET /api/v1/datasets/{dataset_id}/reviewed-dataset-preview", "Preview eligible reviewed records before creation"],
            ["POST /api/v1/datasets/{dataset_id}/create-reviewed-dataset", "Create a reviewed version after explicit confirmation"],
            ["GET /api/v1/datasets/{dataset_id}/export-yolo", "Export compatible YOLO data under the supported review rules"],
        ],
    },
}
