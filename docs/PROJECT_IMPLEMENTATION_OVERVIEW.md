# MycoField — project implementation overview

This document summarizes the project features, workflows, artifacts, and known
limitations that can be presented as implemented. It is intended as a
presentation reference; verify the live model, dataset version, sensor values,
and deployment behavior on the presentation system before quoting them.

## Project summary

**MycoField** is a mushroom-farm monitoring and computer-vision project focused
on mushroom and visible-contamination detection, together with a human-reviewed
workflow for creating and validating object-detection datasets.

The deployed farm setup uses an ESP32-CAM and DHT22, with farm images and
readings stored in Supabase. The repository contains the web application,
backend, inference and dataset-management workflows, and model-training tools.
The ESP32-CAM/DHT22 firmware and device-side Supabase writer are maintained
outside this repository.

## Implemented application

### Farm dashboard

The browser dashboard provides:

- A farm overview with cloud snapshot and environmental-reading areas.
- An ESP32-CAM live-monitor interface with a configurable stream URL.
- Cloud-image screening for visible contamination.
- Manual image analysis for mushroom and contamination screening.
- Observation history with image previews, filtering, pagination, timestamps,
  and a full-image viewing action. Mushroom-positive cloud observations are
  saved as annotated JPEGs under `data/annotated_observations/` and shown in
  the history thumbnail and image viewer.
- Cloud history refresh includes image-linked observations only, reads the
  latest 1,000 observation and sensor records, and reuses successful
  mushroom-filter results during the current page session.
- Responsive farm navigation that stays visible while scrolling on desktop
  and remains accessible as a sticky navigation bar on narrow screens.
- A concise observation result display; individual detection coordinates and
  per-box text details are not shown in the history list.
- A farm-assistant interface.

The cloud-snapshot image display was adjusted to preserve the full image rather
than cropping it. Live-camera proxy connectivity has not been consistently
verified; the presentation should include a saved sample image or recording as
a fallback.

### Annotation Studio and dataset manager

The local workspace supports:

- Inspecting ZIP archives before import and explicitly confirming import.
- Uploading images, browsing imported datasets, and preserving original
  archives separately from working copies.
- Filtering by original ZIP classification label and annotation-review state.
- Manually drawing, editing, and removing normalized bounding boxes.
- Choosing detection classes and adding custom classes.
- Saving drafts and explicitly confirming annotations, confirmed negatives,
  uncertainty, rejection, or skip states.
- Keeping annotation revision history and review-status history.
- Dataset statistics and validation warnings.
- Previewing reviewed data and explicitly creating a versioned dataset.
- Exporting reviewed annotations to YOLO format.

ZIP folder categories are retained as source classification labels; they do
not automatically become object-detection boxes. An empty label is not
automatically a verified negative. Only explicitly reviewed positives and
confirmed negatives are eligible for the reviewed-dataset workflow. Dataset
creation/export does not start training or promote a model.

### Backend and data storage

- FastAPI serves the dashboard, annotation workspace, APIs, and OpenAPI
  documentation.
- SQLAlchemy and local SQLite store local application and dataset-manager
  metadata.
- Configured Supabase REST read paths provide farm image and sensor records in
  the deployed setup.
- Prediction endpoints support still-image and URL/frame inference for
  mushroom and contamination workflows.
- Dataset APIs support inspection/import, image and class operations,
  annotation/review history, validation, previews, and YOLO export.
- Health, alert, device-registration, notification-preference, and farm-agent
  endpoints are present. Their presence does not mean push-notification
  delivery is enabled.

### Computer vision, datasets, and training

- The project uses Ultralytics YOLO11, PyTorch, OpenCV, and Pillow for
  object-detection workflows and image handling.
- Command-line tools support dataset inspection, preparation, validation,
  candidate training, and evaluation.
- Training and model promotion are separate explicit operations.
- Candidate outputs use separate candidate locations rather than silently
  replacing production checkpoints.
- Dataset validation includes label/split checks and duplicate/leakage
  diagnostics.
- Reviewed dataset exports use YOLO structure and metadata; confirmed-negative
  images are represented by empty label files.

The currently deployed checkpoint must be confirmed on the demo machine. A
checkpoint or candidate run in the repository is not proof that it is the
model currently serving the farm.

## System architecture

```text
ESP32-CAM + DHT22
       │
       ▼
Supabase farm images and records
       │
       ▼
FastAPI backend ───────► Browser farm dashboard
       │
       ├───────────────► Local mushroom/contamination inference
       │
       └───────────────► Local SQLite dataset metadata

Source images / ZIPs
       │
       ▼
Local dataset manager → Manual review → Validation → YOLO export
                                                      │
                                                      ▼
                                           Separate candidate training
```

The device-to-Supabase writer is part of the project deployment but its
firmware/source is not checked into this repository. Annotation working files
are managed locally and are not silently written into Supabase Storage.

## Technology stack

| Area | Technologies |
| --- | --- |
| Backend and APIs | Python, FastAPI, Uvicorn |
| Persistence | SQLAlchemy, SQLite; Supabase REST reads for farm data |
| Web user interface | HTML, CSS, JavaScript |
| Computer vision | Ultralytics YOLO11, PyTorch, OpenCV, Pillow |
| Farm setup | ESP32-CAM, DHT22 |
| Mobile client | Flutter prototype; secondary to the validated web workflow |

The responsive browser dashboard has been checked at desktop and narrow
mobile viewport sizes. Flutter widget testing is not verified, so describe
mobile use as the responsive web interface unless the Flutter build has been
independently tested for the presentation.

## Models, data, and results

The repository contains model checkpoints and candidate experiments for
task-specific detection. Mushroom boxes and contamination boxes are distinct
tasks/datasets; classification-folder labels are not detection annotations.
Verify the exact checkpoint, class names, confidence threshold, image size,
and dataset version used for the demonstration.

The documented clean contamination candidate contains **742 labelled images
and 786 boxes**. Its **665 empty-label images are marked unknown**, with **zero
confirmed negatives**. The candidate was trained for 10 epochs and is marked
**not promoted**.

Its report lists dataset-test precision **0.8867**, recall **0.8270**, F1
**0.8558**, mAP50 **0.8771**, and mAP50-95 **0.6590**. These are
annotation-relative dataset results, not verified farm accuracy. The report
records overlap between 107 of 111 test images and the older production
checkpoint's training split. Independent production-baseline performance,
verified-negative performance, and actual-farm generalization are not
measured. If shown in a presentation, keep this caveat beside the metrics.

Project artifacts contain differing dataset counts for different versions.
Use counts from the report that matches the exact dataset shown in the demo;
do not combine counts across versions.

## Documentation and deliverables

- [Project README](../README.md) — scope, setup, and run instructions.
- [Project file guide](PROJECT_FILE_GUIDE.md) — implementation and source map.
- [Annotation workflow](ANNOTATION_WORKFLOW.md) — review states, dataset
  validation, and export behavior.
- [Dataset inventory](DATASETS.md) — dataset provenance and data-quality
  cautions.
- [Training guide](TRAINING.md) — candidate-training workflow.
- [Evaluation guide](EVALUATION.md) — evaluation rules and interpretation.
- [Submission checklist](SUBMISSION_CHECKLIST.md) — presentation/demo checks
  and claims to avoid.
- [Contamination candidate comparison](../data/reports/contamination_candidate_comparison.md)
  — candidate metrics and evaluation limitations.
- Review-2 reports are available under `report/`, including the concise
  submission, reference-format, and expanded full-report DOCX versions. Check
  the cover details, screenshots, dataset facts, and bibliography before
  submission.

## Completed project report content

The Review-2 report work includes the requested academic sections: abstract,
introduction, problem statement, objectives, scope, proposed system, literature
survey based on 15 papers from the supplied survey, design and methodology,
screenshots, sample code, and project outcome. The expanded report also
contains requirements, architecture and UML diagrams, project plan,
implementation, testing, results, limitations, summary, and references.
Bibliographic details and project identity fields should be checked before
final submission.

## Testing and verification

The project documentation records a backend test run of **94 passed, 1
warning**. The warning is documented as a Pydantic v2 deprecation. Flutter
testing is not verified. For a presentation, re-run the backend tests and
perform an end-to-end demo check on the machine being used.

Recommended smoke-test sequence:

1. Start the FastAPI application and open `/`, `/annotator`, and `/docs`.
2. Confirm the configured farm records and sensor readings are available.
3. Check the live-camera stream; use a saved sample if connectivity fails.
4. Run inference on a known image and record the exact model/checkpoint.
5. Review a dataset image and manually add or correct a box.
6. Confirm review state, dataset validation, and YOLO export behavior.

## Out of current scope or not verified

- **Growth measurement:** legacy prototype code and dashboard screens remain,
  but growth measurement is not a validated current deliverable.
- **Species classification:** experiments are separate from the main
  mushroom/contamination detector.
- **Production promotion:** the documented contamination candidate was not
  promoted; do not claim it is the deployed model without verification.
- **Farm accuracy:** independent, verified farm-level evaluation is not
  established by the candidate metrics.
- **Firmware source:** ESP32-CAM/DHT22 firmware and device-side Supabase write
  code are not included here.
- **Push notifications:** notification registration/configuration endpoints
  exist, but FCM delivery is documented as disabled.
- **Flutter verification:** the Flutter app exists, but its widget test is
  documented as referring to an obsolete app class.
- **Camera proxy reliability:** the live stream has shown intermittent
  dashboard-proxy failures; test the actual presentation network and prepare a
  fallback.
- **Final slide deck:** documentation identifies the presentation folder as
  reserved; do not claim a final slide deck is complete unless it has been
  separately produced and checked.

## Suggested short explanation

> “MycoField combines mushroom-farm image monitoring with mushroom and visible
> contamination detection. The farm dashboard presents images and
> environmental readings, while the Annotation Studio provides a manual,
> reviewable workflow for creating object-detection labels. Reviewed data can
> be validated and exported in YOLO format for a separate candidate-training
> process. We keep unreviewed images distinct from confirmed negatives and do
> not describe candidate dataset metrics as verified farm accuracy. Independent
> farm validation and a complete presentation-device check remain important
> next steps.”
