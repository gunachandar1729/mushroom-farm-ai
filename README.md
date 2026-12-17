# MycoField: Mushroom Farm Computer Vision and Dataset Review Platform

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.140-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![YOLO](https://img.shields.io/badge/Ultralytics-YOLO11-111827)](https://docs.ultralytics.com/)
[![PyTorch](https://img.shields.io/badge/PyTorch-CUDA-ee4c2c?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![License](https://img.shields.io/badge/license-repository%20defined-lightgrey)](#license)

MycoField is a mushroom-farm AI application for image review, manual YOLO dataset annotation, mushroom and contamination computer vision, and farm monitoring workflows. It combines a FastAPI backend, browser dashboard and annotator, Supabase-backed farm observations, SQLite application data, and Ultralytics/PyTorch training and inference tooling.

**Author:** Gunachandar D  
**Education:** M.Sc. Artificial Intelligence and Machine Learning, VIT

> **Scope and evidence:** This repository is the application, inference, annotation, and dataset-tooling portion of the project. Checked-in firmware source and device-side ESP32-CAM/DHT22/Supabase write code are not present. Candidate and legacy experiments are not presented as validated production performance.

## Problem and Solution

Mushroom farms need repeatable ways to inspect camera observations and visibly anomalous regions without relying only on ad hoc visual checks. MycoField provides a local and deployed application surface for:

- Reviewing farm observations and environmental context.
- Creating and correcting YOLO annotations through a dedicated browser workflow.
- Running configured mushroom and contamination detectors.
- Organizing dataset archives, validation, split assignment, and YOLO export.
- Running reproducible training and evaluation scripts for candidate models.

## Key Features

- FastAPI dashboard and farm observation APIs.
- Manual annotation studio with ZIP inspection, image upload, class/box review, annotation history, split assignment, validation, and YOLO export.
- Configured mushroom and contamination object-detection inference.
- Dataset inventory, preparation, validation, and leakage checks.
- Supabase read paths for deployed farm records and images.
- SQLite/SQLAlchemy persistence for application and dataset metadata.
- Deterministic local alert and notification-support workflows.
- Flutter mobile prototype kept separate from the primary web application.
- Training scripts for YOLO and MobileNetV3-Small classifier experiments.

## Technology Stack

| Area | Technologies |
| --- | --- |
| Backend | Python, FastAPI, Uvicorn, SQLAlchemy, Pydantic |
| Computer vision | Ultralytics YOLO11, PyTorch, Torchvision, OpenCV, Pillow |
| Data and configuration | NumPy, PyYAML, python-dotenv |
| Farm data | Supabase REST APIs, SQLite |
| Web | HTML, CSS, JavaScript |
| Mobile prototype | Flutter/Dart |
| Testing | pytest |

## Algorithms and Models

- **YOLO11 object detection** for mushroom and contamination region detection.
- **MobileNetV3-Small image classification** for separate species/category or health-screening experiments.
- **Primary/support mushroom detector agreement and fallback logic**: mushroom inference can require agreement; configured fallback candidates are surfaced for manual verification rather than presented as confirmed detections.
- **Manual YOLO annotation and dataset validation**: dataset preparation and validation scripts include duplicate, near-duplicate, split/group-leakage checks where sufficient metadata exists.

Model and candidate names do not imply deployment status. Read the model documentation and candidate metadata before citing an artifact.

## System Architecture

```mermaid
flowchart LR
    Device[ESP32-CAM / DHT22 deployment<br/>source not in this repository] -->|confirmed team setup| Supabase[(Supabase<br/>farm records and images)]
    Supabase -->|REST reads| API[FastAPI backend]
    Browser[Browser dashboard / annotator] -->|HTTP| API
    Mobile[Flutter prototype] -->|HTTP prototype| API
    API --> SQLite[(SQLite<br/>application and dataset metadata)]
    API --> Inference[Ultralytics YOLO /<br/>PyTorch inference]
    Inference --> API
    API --> Browser
    Scripts[Dataset and training scripts] --> Data[Dataset workspaces]
    Scripts --> Models[Candidate checkpoints and runs]
    Models --> Inference
```

## Dataset Description

The repository contains or references multiple datasets and experiments:

- Oyster/mushroom and contamination YOLO datasets and candidate run artifacts.
- A contamination Roboflow/YOLO dataset workflow.
- A mushroom maturity dataset preparation workflow.
- External and species/category dataset inventory/preparation workflows.
- Local manual annotation workspaces under `data/dataset_manager/`.
- Separate classifier experiments and model checkpoints.

Source archives and farm observations may be subject to licenses or privacy restrictions and should not be published automatically. Consult [docs/DATASETS.md](docs/DATASETS.md) and the relevant dataset README/license information before redistribution.

## Preprocessing and Dataset Methodology

- YOLO exports are inspected and paired with image/label files.
- Dataset scripts validate readable images, classes, label formats, splits, exact duplicates, and where supported, perceptual or group leakage.
- Manual annotation stores normalized YOLO boxes and reviewed empty label files for negatives.
- Classification workflows use resize, RGB conversion, tensor conversion, and ImageNet normalization for MobileNetV3-Small, as implemented by the relevant scripts.
- Dataset preparation can preserve or group related images so capture sequences are not treated as independent where a group manifest is available.

## Training and Evaluation

- YOLO training is provided through `scripts/train_yolo_detector.py` and Colab workflows.
- Candidate YOLO and classifier runs are recorded under `ai_models/`.
- Evaluation tooling includes candidate metrics and detector error analysis.
- Candidate tests and reports are not automatically promoted to production.

The contamination clean candidate is recorded as **NOT PROMOTED**: checked-in test data has overlap concerns and verified-negative/actual-farm generalization evidence is incomplete. No unbiased real-farm accuracy is claimed. See [docs/EVALUATION.md](docs/EVALUATION.md) and [data/reports/contamination_candidate_comparison.md](data/reports/contamination_candidate_comparison.md).

## Repository Structure

```text
backend/          FastAPI application, APIs, persistence models and services
dashboard/        Browser templates and static dashboard assets
scripts/          Dataset preparation, validation, training and evaluation
ai_models/        Model checkpoints, candidate runs and experiment artifacts
data/             Local/runtime datasets and project reports
docs/             Technical, dataset and evaluation documentation
diagnostics/      Diagnostic tooling and reports
firmware/         Firmware documentation/placeholder (source not currently checked in)
mobile_app/       Flutter prototype
tests/            Project test coverage (backend tests under backend/tests/)
```

## Local Setup

Python 3.13 is used by the checked-in Windows environment. A new virtual environment is recommended.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Configure local Supabase variables in `.env` if Supabase-backed farm data is required. Obtain and configure read-only credentials externally; never commit `.env` or service-role keys.

The application can start without a live Supabase configuration, but farm dashboard data will not be available until the relevant settings are configured.

## Run the Application

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

- Dashboard: `http://127.0.0.1:8000/`
- Manual annotator: `http://127.0.0.1:8000/annotator`
- OpenAPI docs: `http://127.0.0.1:8000/docs`

Run backend tests:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Screenshots

Screenshots below are existing project/report assets; they should be treated as project documentation, not evidence of unreported performance.

| Dashboard and annotation views |
| --- |
| ![Camera and environment dashboard](docs/report/grovan_figures/ui_05_camera_environment_observation.png) |
| ![Manual annotation review](docs/report/grovan_figures/ui_03_manual_annotation_review.png) |
| ![Annotation studio](docs/report/grovan_figures/ui_01_annotation_studio.png) |

Additional assets are available in [docs/report/grovan_figures](docs/report/grovan_figures).

## Limitations

- ESP32-CAM/DHT22 firmware and device-side Supabase write code are not checked in.
- Actual-farm and verified-negative mushroom/contamination performance is not established.
- The contamination candidate is not promoted and has dataset overlap limitations.
- Legacy and optional growth/classification code is not evidence of a current validated deliverable.
- Supabase availability and credentials affect live dashboard data.
- Mobile is a prototype and is secondary to the main web and AI workflow.
- Candidate datasets and checkpoints may have license, redistribution, or privacy constraints.

## Future Enhancements

- Check in and document the device firmware and secure device-to-cloud data flow.
- Add independent farm-domain validation and verified-negative test sets.
- Calibrate and validate optional health-screening and classifier outputs.
- Expand annotation quality controls and inter-reviewer workflows.
- Add deployment automation and containerized reproducible builds.
- Document model promotion criteria and add model cards.

## Documentation

- [Backend guide](backend/README.md)
- [Training workflow](scripts/README.md)
- [Datasets](docs/DATASETS.md)
- [Training and candidate guidance](docs/TRAINING.md)
- [Evaluation caveats](docs/EVALUATION.md)
- [Project file guide](docs/PROJECT_FILE_GUIDE.md)
- [Submission checklist](docs/SUBMISSION_CHECKLIST.md)

## Author

**Gunachandar D**  
M.Sc. Artificial Intelligence and Machine Learning, VIT

## License

No repository-wide license is currently declared. Review dataset and third-party model licenses before reuse or redistribution.
