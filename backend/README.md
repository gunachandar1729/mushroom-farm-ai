# FastAPI backend

The backend provides the browser dashboard, manual dataset annotator, farm
data/inference APIs, and local application persistence. Start it from the
repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

Open `/`, `/annotator`, or `/docs` on the local server.

## Main files

- `app/main.py`: creates the FastAPI application, installs routers/static files,
  and initializes SQLAlchemy tables.
- `app/api/dashboard.py`: serves the HTML, Supabase farm-data read paths,
  configured camera/image access, mushroom and contamination inference, and
  legacy prototype routes. Growth-analysis routes/screens are not in the
  current project scope and must not be presented as a current deliverable.
- `app/api/datasets.py`: local ZIP inspection/import, image upload, manual
  class/box annotation, history, split assignment, validation, and YOLO export.
- `app/api/mycofield.py`: deterministic local alerts, device/preference APIs,
  and grounded farm-assistant endpoint.
- `app/core/`: settings and SQLite/SQLAlchemy connection.
- `app/models/`: farm and dataset persistence models. Growth ORM models are
  retained legacy code and are not evidence of a current growth feature.
- `app/services/`: alert, computer-vision, classifier, assistant, growth
  prototype, and notification helpers. `cv_pipeline.py` and
  `growth_insights.py` are retained research/prototype code only.

## Farm data and repository boundary

The project setup uses an ESP32-CAM, DHT22, and Supabase for farm images/readings
and records (as confirmed by the project team). This repository contains
Supabase REST read/configuration paths used by the dashboard. It does **not**
contain the actual ESP32-CAM/DHT22 firmware or the device-side Supabase write
client; keep that deployment fact clear and show the deployed flow separately.
SQLite remains the local database for app records and dataset metadata; it is
not a replacement for the team's Supabase farm record/image store.

Dataset annotation is a separate local workflow. Dataset manager working images
and labels live under `data/dataset_manager/`, are manually created/reviewed,
and are not uploaded to Supabase Storage by this annotator. The NVIDIA box
suggestion integration has been removed. Classification labels are not
converted to boxes; a reviewed negative is an empty label file.

ZIP uploads are capped at 3 GiB and expanded archives at 6 GiB. Import requires
an explicit confirmation. YOLO export requires the annotator validation gate.
Duplicate checks cannot infer all cultivation bag/sequence identities or prove
semantic annotation correctness.

## Model scope

YOLO-based mushroom and contamination analysis routes use configured/local
checkpoints. State the actual checkpoint, class map, and test evidence used in
the presentation. Candidate runs under `ai_models/candidates/` are not
automatically production models. The documented clean contamination candidate
was not promoted and its dataset-test limitations are in
`data/reports/contamination_candidate_comparison.md`.

Growth/CV helpers and health/species classifier artifacts may remain in the
code tree, but are outside the current mushroom/contamination annotation
project scope. The legacy health classifier is not loaded or returned by live
dashboard/API image analysis; its checkpoint is retained as an offline artifact.

## Tests

Run from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

Passing tests validate code behavior, not farm performance or the external
device-to-Supabase integration. See `docs/SUBMISSION_CHECKLIST.md`.
