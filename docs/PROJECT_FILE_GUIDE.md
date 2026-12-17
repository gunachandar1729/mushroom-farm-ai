# Project file and implementation guide

This guide maps the maintained source code and the major data/artifact
directories. The `data/`, `ai_models/`, Flutter platform, and generated-output
trees include many individual images, weights, labels, caches, and build files;
they are intentionally described by purpose rather than listing every
image/weight filename. The current project scope is mushroom and contamination
detection plus manual annotation of our own data. The hardware/Supabase
description (ESP32-CAM, DHT22, Supabase records/storage) is from the project
team; the device firmware/write client is not present in this source tree.
Growth-related code is retained legacy prototype code and is outside current
scope.

## 1. End-to-end architecture

```text
ESP32-CAM + DHT22 ──> Supabase (project deployment; device writer not in repo)
                              │
                              └──> Browser dashboard ─┐
                                   Flutter prototype ──┼── HTTP ──> FastAPI
                                                       │             ├── Supabase farm-data reads
                                                       │             ├── local SQLite app/dataset metadata
                                                       │             └── local YOLO image inference
Manual review ──> local dataset manager ──> validate/export YOLO ──> candidate training scripts

Local datasets ──> scripts/inspect, prepare, validate ──> task-specific copies
                                                        └── train/evaluate candidate models
```

The annotator's working files are local and manual; this does not claim that the
deployed farm's Supabase image store is unused. Training is a separate explicit
script workflow. Growth measurement, assistant features, and FCM registration
code visible elsewhere in the repository are not part of the current project
deliverable.

## 2. Root files and folders

| Path | What it is / how it is used |
|---|---|
| `README.md` | Current project summary, truthful implementation boundaries, setup, and links. |
| `ROADMAP.md` | Actual implementation status; replaces the original stale scaffold checklist. |
| `requirements.txt` | Python backend, CV/ML, data utility, and pytest dependencies. |
| `.env.example` | Names/defaults for optional Supabase, camera, model, threshold, AI-provider, and FCM settings. Use as a template; never put secrets in source control. |
| `.env` | Local private settings if present. Do not display, share, or commit this file. |
| `backend.db` | Local SQLite database used by the running prototype; contains runtime records and should be backed up before manual changes. |
| `yolo11n.pt` | Local pretrained YOLO11 nano checkpoint used for general object detections and candidate initialization. |
| `.gitignore` | Excludes local secrets, environment/build artifacts, and other generated files. |
| `.vscode/` | Local editor configuration; not application runtime code. |
| `.venv/`, Python cache directories | Generated development artifacts; not source deliverables. |
| `backend/` | API, persistence models, services, tests, and backend-specific documentation. |
| `dashboard/` | Browser app template and static assets. |
| `mobile_app/flutter/` | Flutter application and widget-test directory. |
| `firmware/` | Hardware documentation only. The project uses ESP32-CAM and DHT22; their device firmware/write code is maintained outside this repository. |
| `ai_models/` | Model checkpoints, candidate runs, and training-related artifacts. |
| `data/` | Source/prepared/runtime datasets, manifests, local annotations, and reports. Protect original data. |
| `scripts/` | Reproducible command-line inspection, preparation, validation, training, and evaluation code. |
| `docs/` | Research workflow, dataset, training, evaluation, and this file map. |
| `docs/ANNOTATION_WORKFLOW.md` | Manual ZIP-category filtering, annotation/review states, statistics, and confirmed-only reviewed dataset creation. |
| `docs/report/MycoField_Review_2.docx`, `docs/report/MycoField_Review_2.pdf`, `docs/report/MycoField_Review_2.html` | Editable Review-2 Word report, PDF export, and source; cover identity fields are blank, screenshot placeholders remain, and deployment evidence must be added before final submission. |
| `reports/` | Generated dataset inspection artifacts, including CSV/JSON reports. |

## 3. Backend source (`backend/app/`)

### Application and APIs

| File | Responsibility |
|---|---|
| `backend/app/main.py` | Creates the FastAPI app, enables CORS for the prototype, registers routers, mounts `dashboard/static`, and creates SQLAlchemy tables at startup. `create_all` is not a migration system. |
| `backend/app/api/health.py` | Lightweight health endpoint. |
| `backend/app/api/dashboard.py` | Serves `/` and `/annotator`; Supabase-backed farm dashboard reads; mushroom/contamination image uploads and inference. Also contains legacy camera/growth prototype routes that are outside current scope. |
| `backend/app/api/datasets.py` | Local dataset ZIP inspection/import, image upload, class CRUD, paginated review queue, manual annotation read/write/history, split assignment, validation, original archive download, and YOLO export. |
| `backend/app/api/mycofield.py` | Deterministic alerts, device registration, notification preferences/status routes, and the farm-agent chat route. Registration APIs do not imply push delivery. |

### Core, models, and services

| File | Responsibility |
|---|---|
| `backend/app/core/config.py` | Pydantic settings loaded from the root `.env`; paths, Supabase read configuration, stream/model paths, thresholds, and optional AI/FCM configuration. |
| `backend/app/core/database.py` | SQLite/SQLAlchemy engine, declarative base, and request-scoped database dependency. |
| `backend/app/models/sensor.py` | Sensor reading ORM model. |
| `backend/app/models/growth.py` | Legacy growth-prototype model; not used as a current project objective. |
| `backend/app/models/contamination.py` | Persisted contamination alert model. |
| `backend/app/models/mycofield.py` | Alert, registered-device, and notification-preference ORM models. |
| `backend/app/models/datasets.py` | Dataset, image, class, bounding-box, annotation provenance/revision, and pending ZIP inspection ORM models. |
| `backend/app/services/alert_evaluation.py` | Deterministic temperature/humidity/camera-staleness rules and alert deduplication/cooldown. |
| `backend/app/services/cv_pipeline.py` | Legacy HSV/contour/ellipse measurement prototype, outside current project scope. |
| `backend/app/services/growth_insights.py` | Legacy growth-stage/environment guidance helper, outside current project scope. |
| `backend/app/services/classifier.py` | MobileNetV3-Small model-head construction used by optional/legacy classifier inference, not the primary mushroom/contamination detection task. |
| `backend/app/services/agent.py` | Builds farm context from dashboard data and local alerts; produces local grounded responses or calls an optional configured external text model. Dataset annotation images are not sent through this service. |
| `backend/app/services/notifications.py` | Reports notification configuration and explicitly reports FCM transport as disabled. |
| `backend/app/__init__.py`, `api/__init__.py`, `core/__init__.py`, `models/__init__.py`, `services/__init__.py` | Python package markers/exports. |

### Backend tests (`backend/tests/`)

- `test_health.py`: health endpoint.
- `test_datasets_api.py`: ZIP inspection/import safety, manual labels/classes/history, split/duplicate validation, and upload limits.
- `test_mycofield.py`, `test_alerts_api.py`: alert/device/preferences/API behavior.
- `test_live_camera_detection.py`, `test_upload_analysis.py`: configured camera-frame and still-image inference behavior using fixtures/mocks.
- `test_training_workflow.py`: training input validation and command workflow safeguards.
- `test_external_dataset_inventory.py`: dataset inventory and archive inspection.
- `test_contamination_candidate.py`, `test_maturity_dataset.py`, `test_mushroom_detection_candidate.py`: candidate preparation and leakage/label invariants.
- `test_detector_error_metrics.py`, `test_mushroom_detector_regression.py`: detector evaluation/matching and regression checks.

These are backend automated tests. They do not validate actual farm performance,
physical hardware, production hosting, or the Flutter app on a phone.

## 4. Browser app (`dashboard/`)

| Path | Responsibility |
|---|---|
| `dashboard/templates/index.html` | Single-file HTML/CSS/JavaScript implementation for farm dashboard and dedicated `/annotator` mode. It includes farm status/history, camera display, manual image-analysis UI, dataset library, image queue, box drawing/editing, classes, validation, and export controls. |
| `dashboard/static/mycofield-icon.svg` | Browser/site icon used by the web app. |
| `dashboard/static/.gitkeep` | Keeps the otherwise sparse static asset directory in the source tree. |
| `dashboard/README.md` | Browser UI route and behavior notes. |

The dataset panel is hidden outside the dedicated annotator view. Annotation is
manual; empty boxes plus an explicit save represent a reviewed negative. A
no-contamination label is not a YOLO object class.

## 5. Flutter app (`mobile_app/flutter/`)

| Path | Responsibility |
|---|---|
| `mobile_app/flutter/lib/main.dart` | Secondary Flutter prototype and HTTP client in one Dart file. It loads dashboard data, alerts, and legacy growth analysis; presents Home, Camera, Growth, Alerts, and AI tabs; and posts questions to `/api/v1/agent/chat`. The growth UI is outside current project scope. |
| `mobile_app/flutter/pubspec.yaml` | Flutter package manifest; current runtime dependency is `http`. |
| `mobile_app/flutter/pubspec.lock` | Resolved Dart package versions. |
| `mobile_app/flutter/test/widget_test.dart` | Flutter widget-test file. It currently contains a generated counter-template test that references `MyApp`, while the actual app entry point is `MycoFieldApp`; update this test before treating Flutter tests as passing. |
| `mobile_app/flutter/README.md` | Flutter run instructions. |
| `mobile_app/flutter/analysis_options.yaml` | Dart lint configuration. |
| `mobile_app/flutter/.metadata`, `*.iml`, `windows/`, `linux/`, `macos/`, `web/`, `android/`, `ios/` | Flutter project metadata and platform runner/build scaffolding, not additional backend services. |
| `mobile_app/flutter/.dart_tool/`, platform build outputs | Generated package/build artifacts; do not hand-edit as source. |

No `mobile/` Expo application directory exists in this project, and the mobile
client does not implement FCM token acquisition/delivery.

## 6. Hardware and firmware (`firmware/`)

The project team's final hardware description is ESP32-CAM plus DHT22, with
Supabase used for farm records/images. `firmware/README.md` documents that
deployment boundary. This repository currently contains no Arduino/C++ device
source, wiring/pin map, or device-side Supabase writer, so those implementation
details must be included separately if the submission requires reproducible
hardware firmware. BME280 is not the final sensor for the project.

## 7. Model and experiment folders (`ai_models/`)

| Path | Contents / interpretation |
|---|---|
| `ai_models/README.md` | Model-artifact directory guide. |
| `ai_models/yolov11/runs/` | Existing detection run outputs/checkpoints, including the mushroom, background, and contamination checkpoints referenced by backend defaults. |
| `ai_models/yolov11/weights/`, `configs/`, `candidates/` | Shared weights/configuration and candidate checkpoints/results. |
| `ai_models/disease_classifier/best_model.pt`, `classes.json` | Retained legacy health-classifier checkpoint and mapping; no longer loaded by live dashboard/API inference. |
| `ai_models/disease_detection/`, `ai_models/growth_measurement/` | Historical/task organization directories; neither directory establishes a validated current deliverable. Growth measurement is out of scope. |
| `ai_models/datasets/raw/`, `annotated/`, `processed/` | Model-workflow dataset organization, distinct from the runtime dataset manager in `data/dataset_manager/`. |
| `ai_models/candidates/` | Isolated YOLO candidate runs and evaluation artifacts. The clean contamination run is recorded as not promoted. |
| `ai_models/classifier_candidates/` | Image-classifier candidate runs. The 2026-09-30 MobileNet run predicts mushroom species/category from an external archive and is not wired into production inference. |

Keep candidate and production checkpoints separate. A checkpoint file or score
alone does not establish label quality, farm-domain validity, or a promotion
decision.

## 8. Data, manifests, and reports (`data/`, `reports/`)

| Path | Purpose / handling |
|---|---|
| `data/contamination_kaggle/`, `data/oyster_mushroom_yolo/`, `data/oyster_source/`, `data/mushroom_disease_*`, `data/external/` | Original or staged source datasets. Treat as read-only unless a task explicitly creates a separate derived copy. |
| `data/prepared/` | Derived task-specific candidate data; class semantics and split manifests belong to each preparation. |
| `data/manifests/` | Per-image provenance, duplicate/group, split, and exclusion records. |
| `data/reports/` | Dataset inspections, validator outputs, candidate comparisons, and NOT-MEASURED statements. |
| `data/dataset_manager/` | Runtime local dataset-manager uploads and annotations. Do not replace/delete without user approval and backup. |
| `data/farm_validation/` | Reserved for actual farm validation; external archive images must not be relabeled as farm data. |
| `data/captured_images/`, `data/sensor_logs/`, `data/supabase/`, `data/review/` | Runtime, export, or review-oriented storage areas; contents may be generated or user data. |
| `reports/contamination_dataset_inspection/` | Annotation report, duplicate report, merge decision, and manual-annotation list generated for the contamination dataset review. |

Important reports include `data/reports/dataset_version.json`,
`data/reports/dataset_inventory/`, `data/reports/contamination_clean_dataset.md`,
and `data/reports/contamination_candidate_comparison.md`. Current documented
limits include no verified contamination-negative set, no actual-farm
detection metrics, and contamination test overlap with the old production
checkpoint's training data. Do not use other-task species/disease/growth
artifacts as evidence for the primary detector.

## 9. Utility scripts (`scripts/`)

### Dataset inventory and downloads

- `inspect_external_dataset.py`: archive/project inventory, annotation/class
  inspection, image metadata, hashes, and duplicate evidence.
- `download_roboflow_dataset.py`: optional explicit downloader utility; it is
  not used by the local annotator, and remote sources/terms still require
  independent verification before use.
- `export_supabase_dataset.py`, `add_supabase_backgrounds.py`: Supabase-related
  data export/background utilities. Their existence does not mean annotation
  data is uploaded to Supabase Storage.

### Dataset preparation and validation

- `prepare_classification_dataset.py`: group-aware train/validation/test ImageFolder split preparation.
- `prepare_external_species_dataset.py`: prepare the external species/category archive as a separate task.
- `prepare_disease_contamination_review.py`: create a review-only copy and reports for disease/contamination label compatibility.
- `prepare_yolo_mushroom_dataset.py`: prepare mushroom detection data from YOLO source labels.
- `prepare_mushroom_detection_candidate.py`: deduplicate/group and prepare a one-class mushroom detection candidate.
- `prepare_maturity_dataset.py`: prepare mature/immature detection candidate data.
- `prepare_contamination_candidate.py`: clean/group contamination labels and prepare the candidate split.
- `validate_training_dataset.py`: task-aware read-only split, label, bounds, and duplicate/leakage checks.
- `training_utils.py`: shared training/validation helpers used by the command-line workflows.

### Training, prediction, and evaluation

- `train_classifier.py`, `evaluate_classifier_candidate.py`, `predict_classifier.py`: train/evaluate/infer with candidate image classifiers.
- `train_yolo_detector.py`: validated YOLO11 candidate training and evaluation workflow.
- `evaluate_mushroom_detector.py`, `evaluate_detector_errors.py`: detector comparison and annotation-relative error diagnostics.
- `colab_train_mushroom.py`, `colab_train_contamination.py`: Colab-oriented candidate training helpers documented in `docs/colab_training.md`.

Training creates explicit candidate artifacts. It is not started by the browser
dashboard and candidate outputs are not automatically promoted.

## 10. Remaining documentation

- `docs/DATASETS.md`: source-dataset provenance, class semantics, counts, duplicate findings, and contamination limits.
- `docs/SUBMISSION_CHECKLIST.md`: final submission/demo checks and presentation claim boundaries.
- `docs/report/MycoField_Review_2.docx`, `.pdf`, and `.html`: current editable report, PDF export, and source.
- `docs/TRAINING.md`: candidate-training safety and reproducible command examples.
- `docs/EVALUATION.md`: held-out-test and farm-validation interpretation rules.
- `docs/colab_training.md`: Colab-oriented workflow notes.
- `docs/README.md`: documentation folder summary.
- `backend/README.md`, `dashboard/README.md`, `mobile_app/flutter/README.md`, `ai_models/README.md`, `firmware/README.md`: component-specific run/status notes.
