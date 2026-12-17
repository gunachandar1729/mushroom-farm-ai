# MycoField – AI-Powered Mushroom Farm Monitoring System

**A repository-based AI/ML and computer-vision portfolio project for mushroom-farm observation, dataset annotation, detection and monitoring workflows.**

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.140-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![YOLO](https://img.shields.io/badge/Ultralytics-YOLO11-111827)](https://docs.ultralytics.com/)
[![PyTorch](https://img.shields.io/badge/PyTorch-CUDA-ee4c2c?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Flutter](https://img.shields.io/badge/Flutter-prototype-02569B?logo=flutter&logoColor=white)](https://flutter.dev/)

**Author:** Gunachandar D  
**Education:** M.Sc. Artificial Intelligence and Machine Learning, VIT

> **Evidence boundary:** This README distinguishes checked-in application/screenshots and training records from verified, production-ready performance. The repository is primarily a software, dataset and AI evaluation project. Device firmware and device-side Supabase writes are not checked in. Physical IoT hardware is not required to review the software assets, run local annotation workflows, or inspect existing results.

## Demonstration

[![MycoField 16-second showcase preview](docs/demo/mycofield-project-preview.gif)](docs/demo/mycofield-project-showcase.mp4)

- [Download the 48-second project showcase](docs/demo/mycofield-project-showcase.mp4)
- [View the optimized GIF preview](docs/demo/mycofield-project-preview.gif)

The showcase is a project presentation assembled from existing project screenshots and model outputs. It is **not** a live hardware demonstration or claim of real-time farm operation.

## Project Overview

MycoField explores how computer vision and farm-monitoring software can support mushroom-cultivation operations. The implemented repository includes a FastAPI application, browser dashboard and annotation studio, Supabase read integrations, SQLite persistence, YOLO object-detection inference, and dataset/training tools.

The project addresses the practical need to:

- Review farm observations and environmental context.
- Inspect images for mushrooms and visible contamination.
- Create and review YOLO annotations without inventing labels.
- Organize dataset archives, duplicate checks and train/validation/test splits.
- Preserve and examine candidate-model evidence before promotion.

## Real-World Problem

Manual mushroom-farm inspection can be repetitive and inconsistent. A usable software system should make image review, anomaly review and annotated dataset management traceable. MycoField separates reviewed evidence, candidate model outputs and application workflows, with explicit caveats where farm-generalization evidence is incomplete.

## Key Features

- FastAPI dashboard and farm observation APIs.
- Manual annotation studio with ZIP inspection, upload, normalized boxes, split assignment and YOLO export.
- Mushroom and contamination object-detection routes using configured YOLO checkpoints.
- Supabase read paths for deployed farm records and images.
- SQLite/SQLAlchemy persistence for application and dataset metadata.
- Dataset inventory, preparation, validation and leakage-oriented checks.
- Optional alert, notification and assistant services.
- Flutter prototype kept separate from the primary web application.
- Training and evaluation scripts for YOLO and MobileNetV3-Small classifier experiments.

## Application Screenshots

All images below were copied from existing project assets and preserved in `docs/screenshots/`. They are **previously captured application/project results**, not newly generated or live hardware captures.

### Camera dashboard

![Previously captured camera dashboard](docs/screenshots/01_camera_dashboard_historical.png)

**Previously captured:** camera/dashboard presentation asset showing the application's farm-camera and observation interface.

### Environment monitoring

![Previously captured environment monitoring](docs/screenshots/02_environment_monitoring_historical.png)

**Previously captured:** environment/observation display associated with the project's IoT monitoring concept. This repository asset is not evidence of a live hardware connection in the current environment.

### Contamination analysis

![Previously captured contamination analysis](docs/screenshots/03_contamination_analysis_historical.png)

**Previously captured:** contamination-analysis application/result screen.

### Mushroom detection validation

![Previously captured mushroom detection validation](docs/screenshots/06_mushroom_detection_validation_historical.jpg)

**Previously captured:** validation-batch predictions from the mushroom detector GPU run.

### Contamination detection validation

![Previously captured contamination detection validation](docs/screenshots/07_contamination_detection_validation_historical.jpg)

**Previously captured:** validation-batch predictions from the contamination/Kaggle GPU run.

### Dataset annotation

| Annotation studio | Manual annotation review |
| --- | --- |
| ![Previously captured annotation studio](docs/screenshots/04_annotation_studio_historical.png) | ![Previously captured annotation review](docs/screenshots/05_annotation_review_historical.png) |

**Previously captured:** annotation workflow assets showing dataset review and manual annotation capabilities.

## System Architecture

```mermaid
flowchart LR
    Device[ESP32-CAM / DHT22 deployment concept<br/>firmware and writes not checked in] -->|team-deployed integration| Supabase[(Supabase<br/>records and images)]
    Supabase -->|REST reads| API[FastAPI backend]
    Browser[Browser dashboard / annotator] -->|HTTP| API
    Mobile[Flutter prototype] -->|HTTP prototype| API
    API --> SQLite[(SQLite<br/>application metadata)]
    API --> Inference[YOLO11 / PyTorch<br/>image analysis]
    Data[Dataset preparation and validation] --> Training[Training and evaluation scripts]
    Training --> Candidates[Candidate checkpoints and runs]
    Candidates --> Inference
    Inference --> Browser
```

## IoT Integration and Hardware Architecture

The documented deployment concept uses ESP32-CAM and DHT22 sensors with Supabase. The checked-in repository contains Supabase REST read/configuration paths and application-monitoring screens; ESP32-CAM/DHT22 firmware and the device-side Supabase write implementation are not present in this workspace.

No physical hardware is needed to inspect this repository or the existing screenshot-based showcase. Hardware-dependent features can only be demonstrated as deployed concepts until firmware and live credentials/configuration are available.

## Hardware-Independent Features

The following can be used/reviewed without physical IoT components:

- Local FastAPI application and API documentation.
- Browser dashboard UI.
- Dataset/annotation studio and local dataset-manager workflows.
- Offline model/dataset artifact review.
- YOLO and classifier training/evaluation scripts, subject to datasets and compute.
- 104 backend tests in the existing suite.
- Screenshot and report documentation.
- Historical/exported sensor CSV and camera metadata review, where checked in.

An optional offline sensor mode is **not currently implemented** by a dedicated switch. The application should not treat checked-in/exported records or fabricated values as live hardware readings.

## AI/ML Methodology

- YOLO11 for mushroom and contamination object detection.
- YOLO training/validation/test records and candidate run directories.
- MobileNetV3-Small for separate species/category image-classification experiments.
- Dataset preparation, exact/near-duplicate checks and split/group-leakage checks where metadata permits.
- Manual normalized YOLO annotations and reviewed empty label files for negatives.
- Primary/support mushroom detector logic and explicit candidate/fallback presentation in application code.

## Dataset Description

The repository includes multiple dataset families and experiments:

- Oyster/mushroom YOLO and maturity-detection datasets.
- Contamination YOLO datasets and reviewed candidate datasets.
- Species/category and disease image-classification experiments.
- Local/manual dataset-manager workspaces.
- External dataset inventory and preparation reports.

Source archives and farm observations may have license or privacy restrictions. Consult [docs/DATASETS.md](docs/DATASETS.md), dataset licenses and report caveats before redistribution.

## Verified Model Performance

Metrics below are extracted from checked-in training/evaluation records. They are **historical records**, not guarantees or fresh farm evaluations.

### Mushroom detector GPU run

Source: `ai_models/yolov11/runs/mushroom_detector_gpu/results.csv`, final logged epoch 20.

| Metric | Final logged validation value |
| --- | --- |
| Precision | 0.76007 |
| Recall | 0.70311 |
| mAP@50 | 0.77883 |
| mAP@50–95 | 0.45204 |
| Accuracy | Not available |
| F1-score | Not reported in this YOLO log |

Existing [training-result chart](docs/screenshots/09_mushroom_training_results_historical.png) and validation-batch assets are reused from this run.

### Oyster mushroom candidate

Source: `ai_models/candidates/oyster_detection_mushroom_candidate_20260930_152034_581934/results.csv`, final logged epoch 10.

| Metric | Final logged validation value |
| --- | --- |
| Precision | 0.71668 |
| Recall | 0.55574 |
| mAP@50 | 0.65045 |
| mAP@50–95 | 0.32580 |
| Accuracy | Not available |
| F1-score | Not reported in this YOLO log |

### Contamination clean candidate

Source: `ai_models/candidates/contamination_clean_candidate_20260930_162242_267275/results.csv`, final logged epoch 10.

| Metric | Final logged validation value |
| --- | --- |
| Precision | 0.78175 |
| Recall | 0.72216 |
| mAP@50 | 0.70978 |
| mAP@50–95 | 0.59528 |
| Accuracy | Not available |
| F1-score | Not reported in this YOLO log |

**This contamination candidate is NOT PROMOTED.** Existing test data has overlap concerns and lacks confirmed negatives/independent actual-farm evidence. Do not present these values as unbiased farm accuracy. See [data/reports/contamination_candidate_comparison.md](data/reports/contamination_candidate_comparison.md).

### Species/category classifier candidate

Source: `ai_models/classifier_candidates/run_20260930_133810_278001/metrics.json`.

| Split | Accuracy | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
| Historical test | 0.960 | 0.959023 | 0.960 | 0.957620 |
| Historical validation | 0.984 | 0.984356 | 0.984 | 0.983622 |

Macro F1 (test): 0.882533. mAP: not applicable to this image-classification artifact.

The external dataset and overlap/generalization caveats should be reviewed before presenting this candidate as representative of the project’s live environment.

## Technology Stack

| Area | Technologies |
| --- | --- |
| Backend | Python, FastAPI, Uvicorn, SQLAlchemy, Pydantic |
| Computer vision | Ultralytics YOLO11, PyTorch, Torchvision, OpenCV, Pillow |
| Data/configuration | NumPy, PyYAML, python-dotenv |
| Farm-data integration | Supabase REST, SQLite |
| Web | HTML, CSS, JavaScript |
| Mobile prototype | Flutter/Dart |
| Testing | pytest |

## Repository Structure

```text
backend/          FastAPI application, APIs, persistence and services
dashboard/        Browser templates and static assets
scripts/          Dataset, preparation, training and evaluation tools
ai_models/        Checkpoints, candidate runs and experiment artifacts
data/             Dataset workspaces and reports
docs/screenshots/ Selected existing application/project screenshots
docs/demo/        Screenshot-based project showcase and GIF preview
docs/             Technical and report documentation
diagnostics/      Contamination and model diagnostic assets
mobile_app/       Flutter prototype
```

## Installation

Python 3.13 is used in the checked-in Windows environment.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Configure Supabase variables only if live/deployed farm data is available. Never commit `.env`, service-role keys or credentials.

## Usage

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

- Dashboard: `http://127.0.0.1:8000/`
- Manual annotator: `http://127.0.0.1:8000/annotator`
- API docs: `http://127.0.0.1:8000/docs`

Run backend tests:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Hardware Requirements

- **Optional live IoT deployment:** ESP32-CAM, DHT22 and Supabase configuration.
- **Repository/software review:** A standard Python environment; no physical hardware is required.
- **YOLO training:** Dataset, Python environment and suitable CPU/GPU resources.
- The repository does not include ESP32-CAM/DHT22 firmware or live sensor credentials.

## Limitations

- Device firmware and device-side Supabase writes are not checked in.
- No independent actual-farm mushroom/contamination generalization claim is established.
- Contamination candidate overlap and negative-example caveats remain.
- Optional/legacy growth and health features are not validated current deliverables.
- Supabase availability and credentials affect live dashboard data.
- Mobile application is a prototype.
- Historical/exported records must not be represented as live hardware readings.

## Future Improvements

- Add/check in secure documented firmware and device-to-cloud integration.
- Add independent farm-domain and verified-negative datasets.
- Publish formal model cards and candidate promotion criteria.
- Add a clearly labelled offline historical-data demo mode.
- Calibrate optional health/classifier outputs.
- Add deployment/container automation and end-to-end CI.
- Validate README assets and media links in automated documentation checks.

## Documentation

- [Backend guide](backend/README.md)
- [Training workflow](scripts/README.md)
- [Datasets](docs/DATASETS.md)
- [Training guidance](docs/TRAINING.md)
- [Evaluation caveats](docs/EVALUATION.md)
- [Project file index](docs/PROJECT_ALL_FILES_INDEX.html)
- [Submission checklist](docs/SUBMISSION_CHECKLIST.md)

## Author

**Gunachandar D**  
M.Sc. Artificial Intelligence and Machine Learning, VIT

## License

No repository-wide license is currently declared. Review third-party datasets, model weights and other artifacts before reuse or redistribution.
