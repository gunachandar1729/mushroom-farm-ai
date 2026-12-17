# Dataset and model evaluation

## Current project focus

The submission focuses on mushroom and contamination object detection and
manual annotation of project data. Species classification and maturity/growth
experiments elsewhere in the repository are separate historical experiments,
not evidence for the current detector. The contamination candidate is not
promoted and has a test-overlap caveat; read
`data/reports/contamination_candidate_comparison.md` before presenting metrics.
If a clean independent, farm-representative evaluation is unavailable, state
that farm performance is **NOT MEASURED**.

## Dataset validation

Run the read-only ImageFolder or YOLO validator before training:

```powershell
.\.venv\Scripts\python.exe scripts\validate_training_dataset.py `
  --task classification `
  --data data\prepared\bangladesh_mushroom_2024\species_classification `
  --metadata data\prepared\bangladesh_mushroom_2024\species_classification\split_manifest.csv
```

For classification, review readable image counts, class imbalance, exact
duplicates, group leakage, and near-duplicate pairs across splits. For YOLO,
also review missing labels, invalid class IDs, boxes outside image boundaries,
empty labels, exact duplicate images, and duplicate/near-duplicate leakage.
Validation errors are evidence to resolve in a separate copy, not permission
to silently repair a raw dataset.

Full archive-level counts, original metadata, class distributions, dimensions,
and exact/near-duplicate details are in
`data/reports/dataset_inventory/`. These inspection statistics are not
accuracy claims.

## Candidate model results

Use validation data to select a candidate. Evaluate the held-out test set once
after selection. Report per-class precision, recall, F1, macro-F1, support,
confusion matrix, and relevant false-positive/false-negative counts. For
detectors, report precision, recall, mAP50, mAP50-95, and the evaluator's
label-level limitations.

Evaluate an accepted candidate against a separate, reviewed farm set under
`data/farm_validation/`. If it is absent or too small, report
`Insufficient farm validation data`; do not substitute external Bangladesh
images and call them farm validation.

Do not claim dataset or model improvement until baseline and candidate are
evaluated on the same untouched test and farm-validation sets. Softmax outputs
are not calibrated probabilities. Metrics not actually generated must be
reported as **NOT MEASURED**.

## Known existing split issues

The inventory's current validator reports cross-split near-duplicate pairs in
the existing health and contamination sets and out-of-bounds boxes/near
duplicates in the existing oyster set. These are not new candidate results,
and no production model was trained or evaluated as part of inventory. The
findings are retained in separate JSON validation reports.
