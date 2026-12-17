# MycoField project status and submission scope

The current MSc project scope is **mushroom detection, contamination detection,
and manually creating/reviewing our own object-detection dataset**, supported
by farm image/sensor records from the ESP32-CAM, DHT22, and Supabase setup.
This status replaces the original scaffold plan.

| Area | Current status | Presentation boundary |
|---|---|---|
| ESP32-CAM and DHT22 farm setup | Used in the project setup, per project team | Explain/show the actual capture and reading flow. Firmware source/device write client is not checked in here. |
| Supabase records and image storage | Used in the deployed/project setup, per project team | Show the actual table/bucket and data flow from the configured project; never show keys. This repository contains dashboard REST reads, not the device-side write path. |
| Mushroom and contamination detection | Trained models and backend inference routes/checkpoints are present | State exact model/checkpoint and classes used in the live demo. Do not imply an experimental candidate is deployed. |
| Our own manual annotation | Implemented web workspace | Draw/review boxes, use the negative empty-label option correctly, maintain class names, validate and export YOLO data. |
| Dataset preparation/validation | Implemented scripts and reports | Show provenance, duplicate/leakage checks, split definitions, class mapping, and invalid-label decisions. |
| Web dashboard | Implemented prototype | Displays farm records and provides image-analysis/dataset workflows. Supabase and model availability depend on environment configuration. |
| Flutter client | Prototype code present | Secondary deliverable; test on the intended phone or omit it from the live demo. Its generated widget test is stale. |
| Growth measurement | **Out of current scope** | Do not claim it as a current feature, accuracy result, or presentation objective. Legacy prototype code/screens remain in the repository. |
| Firebase push notifications | Not implemented in this repository | Do not claim push delivery. |
| Reproducible firmware source and wiring documentation | Not in this repository | Provide your actual wiring/code from the deployed device separately if required for submission. |
| Final report, slides, and evidence package | Must be prepared/verified for submission | Use `docs/SUBMISSION_CHECKLIST.md`; do not claim empty placeholder folders are completed deliverables. |

## Key evaluation boundary

The contamination candidate documented under `data/reports/` was trained but
not promoted. Its test data overlaps the older production checkpoint's training
data; there are no confirmed negative images or farm-validation metrics.
Therefore, do not use its score as unbiased farm accuracy. Describe only the
metrics actually measured, their dataset, and these limitations. Do not use the
unrelated species-classification candidate score as a mushroom/contamination
detection result.

## Tomorrow's priority

1. Freeze the exact model/checkpoint, label names, dataset version, and live
   demo path; make no last-minute model promotion.
2. Validate the demo end-to-end on the presentation laptop and prepare a
   recorded/screenshot fallback.
3. Complete the report/slides with the dataset counts, annotation examples,
   correct measured metrics, privacy/data flow, and explicit limitations.
4. Keep secrets, unverified scores, and unimplemented features out of slides.

See the root `README.md`, `docs/PROJECT_FILE_GUIDE.md`, and
`docs/SUBMISSION_CHECKLIST.md`.
