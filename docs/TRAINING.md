# Candidate training workflow

The current submission focus is mushroom and contamination object detection
with manually reviewed project annotations. Species classification and
maturity/growth examples below are separate historical experiments retained for
reproducibility; they are not current project objectives. Do not combine those
task labels or present their metrics as mushroom/contamination detection
results. See `docs/SUBMISSION_CHECKLIST.md` for the deadline-critical evidence
and caveats.

## Safety contract

- Train only task-compatible datasets; never combine detector, health,
  contamination, maturity, species, or farm-validation data by default.
- Training output must be a unique candidate run under a candidate directory.
- Existing production checkpoints, inference preprocessing, and thresholds
  remain unchanged. Promoting a candidate requires a separate explicit
  decision after review.
- Select checkpoints using validation metrics. Do not use the test set for
  selection.
- Record dataset hash, class ordering, split manifest, seed, transforms,
  augmentation, hyperparameters, candidate checkpoint, and metrics.
- External data never enters `data/farm_validation/`.

## Species candidate

The Bangladesh archive is an image-level five-category dataset, not a
detection or disease dataset. Its prepared copy uses connected
average-hash groups and SHA-256 duplicate removal. It may be trained using the
existing candidate-only MobileNetV3-Small trainer:

```powershell
.\.venv\Scripts\python.exe scripts\validate_training_dataset.py `
  --task classification `
  --data data\prepared\bangladesh_mushroom_2024\species_classification `
  --metadata data\prepared\bangladesh_mushroom_2024\species_classification\split_manifest.csv

.\.venv\Scripts\python.exe scripts\train_classifier.py `
  --data data\prepared\bangladesh_mushroom_2024\species_classification `
  --dataset-id Mushroom_Image_Dataset_Bangladesh_2024 `
  --seed 42
```

This is an experimental species/category model. Do not wire it into production
or interpret its outputs as disease or mushroom-presence decisions. Review
the contradictory archive README, class definitions, and model results first.

An earlier interrupted run is preserved in
`ai_models/classifier_candidates/run_20260930_124905_001794/`; do not use it.
A fresh candidate run is recorded under
`ai_models/classifier_candidates/run_20260930_133810_278001/`. Its split
metrics are candidate-only results on the supplied archive and do not establish
performance on representative farm images or justify production promotion.

## Disease/health data

The new ZIP's three original labels do not safely correspond to MycoField's
four health classes. Do not train it as a four-class candidate until each
label definition is reviewed and an explicit mapping or separate experiment
is approved. Exclude the 43 exact-overlap images before any independent
evaluation or combined training. Review existing duplicate/near-duplicate
split leakage first.

## Detection and contamination

Before any YOLO training, validate the input and review all reported box
boundary errors, duplicate images, and split leakage. Make repairs only in a
new candidate copy with a repair log; keep the existing source datasets
untouched. Require correctly labeled negative images and valid split
manifests. The production detector and contamination model are not modified by
dataset preparation.

### Basic mushroom detection candidate

The prepared one-class mushroom candidate uses only the general
`Mushroom Labelled Images` source (`classes.txt: mushroom`) and not the
separate maturity labels. It removes 39 out-of-bounds rows in the copied
annotations, groups average-hash near duplicates and timestamp bursts, and
passes split validation. The source has no empty/background images, and nearly
all Pascal VOC objects are flagged difficult, so treat all metrics as
source-dataset diagnostics until hard negatives and annotations are reviewed.

```powershell
.\.venv\Scripts\python.exe scripts\prepare_mushroom_detection_candidate.py `
  --raw-images "data\oyster_source\extracted\Annotated Oyster Mushroom Images\Raw Images" `
  --labels "data\oyster_source\extracted\Annotated Oyster Mushroom Images\Mushroom Labelled Images and Annotation Files\Mushroom Labelled Images and Annotation Files\YOLO Format" `
  --output data\prepared\oyster_detection_candidate_v1 `
  --seed 42

.\.venv\Scripts\python.exe scripts\validate_training_dataset.py `
  --task yolo `
  --data data\prepared\oyster_detection_candidate_v1\data.yaml `
  --metadata data\prepared\oyster_detection_candidate_v1\split_manifest.csv

.\.venv\Scripts\python.exe scripts\train_yolo_detector.py `
  --data data\prepared\oyster_detection_candidate_v1\data.yaml `
  --model ai_models\yolov11\runs\mushroom_detector_gpu\weights\best.pt `
  --epochs 20 --imgsz 640 --batch 4 --workers 0 --device 0 `
  --project ai_models\candidates --name oyster_detection_mushroom_candidate
```

The run writes an isolated candidate checkpoint and validation/test metrics
under `ai_models/candidates/`. Compare against the same-set baseline at
`ai_models/candidates/mushroom_baseline_evaluation.json`. Farm metrics and
background false-positive categories remain unmeasured because this source has
no farm-validation/background split.

The 10-epoch experiment
`ai_models/candidates/oyster_detection_mushroom_candidate_20260930_152034_581934/`
was not selected: test mAP50/mAP50-95 were 0.750/0.415 versus the
read-only production baseline's 0.810/0.478 on the same candidate test images.
The baseline's historical dataset path is unavailable, so train/evaluation
overlap cannot be ruled out; the candidate was also initialized from that
baseline. Treat both as diagnostic results, not independent generalization
estimates. See `ai_models/candidates/mushroom_detection_comparison.json`.

### Maturity-only candidate

The maturity-labelled oyster annotations have a separate two-class preparation.
The current validator-consistent candidate contains 555 images and is clean of
exact, near-duplicate, and group leakage at the configured average-hash
threshold. The previous preparation is explicitly marked do-not-train because
its hash implementation disagreed with the validator.

```powershell
.\.venv\Scripts\python.exe scripts\prepare_maturity_dataset.py `
  --images "data\oyster_source\extracted\Annotated Oyster Mushroom Images\Raw Images" `
  --labels "data\oyster_source\extracted\Annotated Oyster Mushroom Images\Maturity Labelled Images and Annotation Files\Maturity Labelled Images and Annotation Files\YOLO Format" `
  --output data\prepared\oyster_maturity_detection_v2 `
  --manifest-dir data\manifests\oyster_maturity_detection_v2

.\.venv\Scripts\python.exe scripts\validate_training_dataset.py `
  --task yolo `
  --data data\prepared\oyster_maturity_detection_v2\data.yaml `
  --metadata data\prepared\oyster_maturity_detection_v2\split_manifest.csv
```

The output directory must be empty. This dataset has no bag/cultivation-cycle
IDs, and its average-hash grouping is conservative; a clean split validator
does not prove that separate time-series images come from independent farm
units. No maturity model has been trained.

The other user-named Roboflow projects remain unverified and are not locally
staged. The bundled metadata for the local contamination export is not
independent confirmation of its remote project/version, labels, terms/license,
or compatibility. Do not call a downloader until those details are verified.
`ROBOFLOW_API_KEY` must be read only from the environment; never print it or
pass it as a logged CLI argument.

### Contamination candidate

The local contamination export is a single-class YOLO detection dataset, not a
healthy/contaminated classifier. Its original split was not suitable for
training or evaluation: the audit found 1,342 cross-split near-duplicate pairs
under the old average-hash check. Empty labels have not been verified as
genuinely clean background images, and semantic annotation completeness has
not been reviewed. Do not train from the raw `data.yaml` or use its original
test metrics. The original per-image audit is preserved in
`data/manifests/contamination_kaggle_v1/`.

The repaired candidate is at `data/prepared/contamination_clean/`. It retains
only canonical images with class-0 boxes; all 665 empty-label images are
UNKNOWN and kept separately, not treated as negatives. The grouped split is
520/111/111 images with 539/124/123 boxes, respectively. It merges the
Roboflow-export source-name variants described in its bundled README and
additional visually conservative foreground-crop, rotation-aware DCT matches
(distance <= 4). Do not use the old generic average-hash count as evidence of
visual leakage: black backgrounds generated many low-information collisions.

To reproduce from raw data, use an empty output directory and run:

```powershell
.\.venv\Scripts\python.exe scripts\prepare_contamination_candidate.py `
  --source data\contamination_kaggle\raw\mushroom_contamination_detection.yolov8 `
  --output data\prepared\contamination_clean `
  --manifest-dir data\manifests `
  --report-dir data\reports `
  --seed 42

.\.venv\Scripts\python.exe scripts\validate_training_dataset.py `
  --task yolo `
  --data data\prepared\contamination_clean\data.yaml `
  --metadata data\prepared\contamination_clean\split_manifest.csv `
  --near-duplicate-method foreground-dct `
  --report-json data\reports\contamination_clean_dataset_validation.json
```

Run the validator with
`--near-duplicate-method foreground-dct`; the candidate `data.yaml` records
that setting and the training script applies it during its validation gate.
The frozen test set overlaps the old production model's original training
split (107 of 111 test images). Therefore, production-baseline test metrics
are NOT MEASURED as an independent comparison. Candidate training uses the
separate pretrained `yolo11n.pt` weights, not the production checkpoint.
Empty-label negatives, farm metrics, and semantic annotation accuracy remain
NOT MEASURED; any candidate scores apply only to the supplied detection
annotations and do not establish real-world contamination performance.

The candidate run `ai_models/candidates/contamination_clean_candidate_20260930_162242_267275/`
completed 10 epochs and was **not promoted**. On the held-out dataset test
split it reached precision 0.8867, recall 0.8270, F1 0.8558, mAP50 0.8771,
and mAP50-95 0.6590. A separate confidence-0.25 / IoU-0.5 diagnostic found 15
annotation-unmatched predictions and 27 unmatched labels; these are not
manually verified false positives or false negatives. The production baseline
comparison remains NOT MEASURED because its checkpoint trained on 107 of the
111 images in this test split. See
`data/reports/contamination_candidate_comparison.md`.
