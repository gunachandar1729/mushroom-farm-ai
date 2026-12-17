# Review 2 — project file navigation guide

Use this guide to find the report, understand the implementation, and locate
the evidence behind the project claims. The notes explain why each file is
useful for Review 2 and what to look for when you open it.

## Recommended reading order

1. Start with the report that matches the required Review 2 format.
2. Read the implementation overview for the current project scope and
   limitations.
3. Follow the architecture and implementation links for the dashboard,
   backend, and annotation workflow.
4. Read the dataset, training, and evaluation documents before presenting
   counts or model metrics.
5. Use the candidate reports and test files as supporting evidence.
6. Before submission, complete the checklist and verify all presentation
   details against the actual demo machine.

## Review 2 report files

- [MycoField_Review_2_Reference_Format.docx](report/MycoField_Review_2_Reference_Format.docx)
  — editable report arranged to follow the supplied review template and
  containing the supplied project screenshots. Use this when matching the
  institution's format is the priority.
- [MycoField_Review_2_Full.docx](report/MycoField_Review_2_Full.docx)
  — expanded report with the full set of sections, requirements, architecture,
  UML diagrams, project plan, implementation, testing, results, limitations,
  and references.
- [MycoField_Review_2_Submission.docx](report/MycoField_Review_2_Submission.docx)
  — concise version with the requested abstract, introduction, problem
  statement, objectives, scope, proposed system, literature survey, design and
  methodology, screenshots, sample code, and outcome.
- [MycoField_Review_2.docx](report/MycoField_Review_2.docx)
  — primary editable Review 2 report.
- [MycoField_Review_2.pdf](report/MycoField_Review_2.pdf)
  — print-ready PDF report for reading and sharing.
- [MycoField_Review_2.html](report/MycoField_Review_2.html)
  — HTML source for the report.

Check the report's cover identity fields, screenshots, paper references, exact
dataset version, and model claims before final submission. Do not assume an
older report variant contains the latest implementation changes.

## Project explanation and presentation

- [PROJECT_IMPLEMENTATION_OVERVIEW.md](PROJECT_IMPLEMENTATION_OVERVIEW.md)
  — presentation-ready explanation of implemented features, architecture,
  results, caveats, and a short speaking script.
- [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md)
  — demo preparation checklist and claims to avoid; especially useful for
  checking model metrics, hardware evidence, and final packaging.
- [PROJECT_FILE_GUIDE.md](PROJECT_FILE_GUIDE.md)
  — source-code map explaining what the main directories and backend modules
  do.
- [README.md](../README.md)
  — top-level project summary, technologies, scope, and commands for running
  the web application.

## Architecture and application source

- [main.py](../backend/app/main.py)
  — constructs the FastAPI app, registers API routes, serves static assets,
  and initializes the local database.
- [dashboard.py](../backend/app/api/dashboard.py)
  — serves the farm dashboard and Annotation Studio pages; implements cloud
  history, image prediction, saved annotated observation images, and related
  dashboard APIs. Some older growth-related routes remain in this file but are
  not current validated project scope.
- [datasets.py](../backend/app/api/datasets.py)
  — implements dataset ZIP inspection/import, manual annotations, review
  history, validation, versioned reviewed datasets, and YOLO export.
- [mycofield.py](../backend/app/api/mycofield.py)
  — contains alert, device-registration, notification-preference, and farm
  assistant APIs. API presence does not mean push notifications are being
  delivered.
- [index.html](../dashboard/templates/index.html)
  — the main web UI: dashboard, observation history, responsive farm
  navigation, image-analysis controls, and Annotation Studio interface.
- [config.py](../backend/app/core/config.py)
  — configuration names and defaults loaded from environment settings. Do not
  show or share `.env` secrets during the review.
- [database.py](../backend/app/core/database.py)
  — SQLite/SQLAlchemy connection and request-scoped database dependency.
- [datasets.py](../backend/app/models/datasets.py)
  — database entities for datasets, images, classes, boxes, and annotation
  history.

### Application areas to demonstrate

- `/` — farm monitoring dashboard.
- `/annotator` — annotation and dataset workspace.
- `/docs` — interactive API documentation.

The dashboard is responsive for mobile browser widths. The separate Flutter
client is secondary and should not be described as verified unless its build
and tests are checked independently.

## Annotation and dataset workflow

- [ANNOTATION_WORKFLOW.md](ANNOTATION_WORKFLOW.md)
  — explains manual box creation, explicit review states, confirmed negatives,
  duplicate-aware splits, validation, and reviewed YOLO export.
- [DATASETS.md](DATASETS.md)
  — dataset sources and task boundaries. Read this before quoting dataset
  totals: mushroom detection, contamination detection, and image-level
  classification are separate tasks.
- [dataset_inventory.md](../data/reports/dataset_inventory/dataset_inventory.md)
  — detailed local dataset inventory and data-quality findings, when present.
- [contamination_clean_dataset.md](../data/reports/contamination_clean_dataset.md)
  — cleaned contamination dataset composition and caveats.
- [contamination_duplicate_report.md](../data/reports/contamination_duplicate_report.md)
  — duplicate and near-duplicate review for contamination source data.
- [contamination_unknown.csv](../data/manifests/contamination_unknown.csv)
  — images with empty labels recorded as unknown rather than verified clean
  negatives.

Original source labels and manually reviewed object boxes are not
interchangeable. A source ZIP folder name is an image-level category, not an
automatically created YOLO bounding box. An empty label alone does not prove
that an image is a valid negative.

## Training and model evaluation

- [TRAINING.md](TRAINING.md)
  — safe candidate-only training workflows and dataset-specific commands.
- [EVALUATION.md](EVALUATION.md)
  — how to interpret held-out results and why dataset metrics are not the same
  as verified farm accuracy.
- [train_yolo_detector.py](../scripts/train_yolo_detector.py)
  — general YOLO candidate-training entry point.
- [prepare_mushroom_detection_candidate.py](../scripts/prepare_mushroom_detection_candidate.py)
  — prepares and splits the one-class mushroom detection candidate data.
- [prepare_contamination_candidate.py](../scripts/prepare_contamination_candidate.py)
  — prepares the cleaned contamination detection data.
- [validate_training_dataset.py](../scripts/validate_training_dataset.py)
  — checks YOLO dataset structure, labels, splits, and duplicate/leakage
  conditions before training.
- [evaluate_mushroom_detector.py](../scripts/evaluate_mushroom_detector.py)
  — evaluates mushroom-detector predictions against dataset annotations.
- [evaluate_detector_errors.py](../scripts/evaluate_detector_errors.py)
  — produces annotation-relative detector error diagnostics.
- [colab_train_mushroom.py](../scripts/colab_train_mushroom.py)
  — Colab-oriented mushroom candidate-training helper.
- [colab_train_contamination.py](../scripts/colab_train_contamination.py)
  — Colab-oriented contamination candidate-training helper.

### Model evidence and caveats

- [contamination_candidate_comparison.md](../data/reports/contamination_candidate_comparison.md)
  — records the contamination candidate's configuration, dataset metrics, and
  why it was not promoted.
- [contamination_candidate_comparison.json](../data/reports/contamination_candidate_comparison.json)
  — machine-readable candidate comparison and metric details.
- [mushroom_detection_comparison.json](../ai_models/candidates/mushroom_detection_comparison.json)
  — comparison of the mushroom candidate against the recorded baseline on a
  common test set.
- [mushroom_detector_gpu/args.yaml](../ai_models/yolov11/runs/mushroom_detector_gpu/args.yaml)
  — saved configuration from the recorded baseline mushroom detector run,
  including training dataset path and hyperparameters.
- [mushroom_contamination_kaggle_gpu/args.yaml](../ai_models/yolov11/runs/mushroom_contamination_kaggle_gpu/args.yaml)
  — saved configuration from the older raw contamination run; the cleaned
  candidate is a separate experiment.

The contamination candidate is marked **not promoted**. Its test metrics are
against supplied dataset annotations; independent farm accuracy and verified
negative performance are not established. Confirm the actual deployed
checkpoint on the presentation machine before calling any model “the
production model.”

## Test evidence

- [test_health.py](../backend/tests/test_health.py)
  — health, cloud dashboard history, image filtering, and sensor/history API
  behavior.
- [test_live_camera_detection.py](../backend/tests/test_live_camera_detection.py)
  — mushroom detection, camera frame handling, and persistence/serving of
  annotated cloud observation images.
- [test_datasets_api.py](../backend/tests/test_datasets_api.py)
  — dataset import, manual annotation, review states, history, validation, and
  YOLO export.
- [test_training_workflow.py](../backend/tests/test_training_workflow.py)
  — candidate training workflow safeguards and input validation.
- [test_mushroom_detection_candidate.py](../backend/tests/test_mushroom_detection_candidate.py)
  — mushroom dataset preparation and candidate checks.
- [test_contamination_candidate.py](../backend/tests/test_contamination_candidate.py)
  — contamination candidate preparation and validation checks.
- [test_upload_analysis.py](../backend/tests/test_upload_analysis.py)
  — still-image mushroom and contamination analysis response behavior.

The project checklist records a prior full backend run of 94 passed with one
Pydantic deprecation warning. Re-run the tests on the presentation version if
you need to quote a current test result.

## Dataset/model artifacts and where to find them

- [prepared mushroom candidate data](../data/prepared/oyster_detection_candidate_v1/)
  — cleaned, one-class mushroom detection dataset and split metadata.
- [cleaned contamination data](../data/prepared/contamination_clean/)
  — candidate one-class contamination dataset and split metadata.
- [mushroom candidate runs](../ai_models/candidates/)
  — isolated candidate model outputs and comparison artifacts.
- [YOLO training runs](../ai_models/yolov11/runs/)
  — saved baseline and experimental run configurations/checkpoints.
- [dataset reports](../data/reports/)
  — dataset inventories, duplicate checks, candidate comparisons, and related
  reports.
- [dataset manifests](../data/manifests/)
  — image-level audit, split, and unknown-label manifests.
- [source datasets](../data/)
  — local source and prepared datasets. These may be large and should be
  treated as data artifacts, not edited casually.

## Hardware and integration notes

- [firmware directory](../firmware/)
  — hardware notes. The ESP32-CAM/DHT22 device firmware and device-side
  Supabase writer are maintained outside this repository.
- [`.env.example`](../.env.example)
  — template of supported configuration variable names; use locally and never
  paste real credentials into a report or screenshot.
- The deployed flow is described as ESP32-CAM/DHT22 → Supabase → FastAPI and
  dashboard. Verify live hardware and cloud access during the actual demo.
- The live camera proxy has had intermittent connectivity; prepare an image
  or screen recording as a backup.
- Notification-registration APIs exist, but FCM delivery is documented as
  disabled.

## Short Review 2 navigation walkthrough

1. Open [MycoField_Review_2_Reference_Format.docx](report/MycoField_Review_2_Reference_Format.docx)
   and check it against the required submission format.
2. Keep [PROJECT_IMPLEMENTATION_OVERVIEW.md](PROJECT_IMPLEMENTATION_OVERVIEW.md)
   open as the short explanation of what is implemented.
3. Use [index.html](../dashboard/templates/index.html) and
   [dashboard.py](../backend/app/api/dashboard.py) to explain the running web
   application and inference APIs.
4. Use [ANNOTATION_WORKFLOW.md](ANNOTATION_WORKFLOW.md) and
   [datasets.py](../backend/app/api/datasets.py) to explain manual annotation
   and YOLO export.
5. Use [DATASETS.md](DATASETS.md) and [TRAINING.md](TRAINING.md) to explain
   which labels and datasets were used for each task.
6. If showing metrics, put
   [contamination_candidate_comparison.md](../data/reports/contamination_candidate_comparison.md)
   beside them and explain that the candidate was not promoted.
7. Finish with [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) and verify
   the exact model, data counts, hardware path, and demo results.
