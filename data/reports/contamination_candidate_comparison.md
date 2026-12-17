# Contamination candidate comparison

- Decision: **CANDIDATE TRAINED; NOT PROMOTED**.
- Dataset validator: PASS; exact/near-duplicate/group leakage and structural errors are all zero.
- Dataset: 742 labeled images, 786 boxes; 665 empty-label images UNKNOWN/excluded; 0 confirmed negatives.

## Candidate run

- Checkpoint: `D:\mushroom-farm-ai\ai_models\candidates\contamination_clean_candidate_20260930_162242_267275\weights\best.pt`
- Initialized from `yolo11n.pt`; trained 10 epochs at 512 px, batch 1, seed 42.
- Validation: precision 0.7817, recall 0.7221, F1 0.7507, mAP50 0.7099, mAP50-95 0.5959.
- Held-out test: precision 0.8867, recall 0.8270, F1 0.8558, mAP50 0.8771, mAP50-95 0.6590.
- These are dataset-split metrics against unreviewed source annotations; they are not farm/production accuracy.

## Error and comparison limits

- Test diagnostic at confidence 0.25 and IoU 0.5: 15 annotation-unmatched predictions and 27 unmatched annotations across 111 images.
- Unmatched predictions/misses are annotation-relative, not manually verified false positives/negatives.
- Production-baseline independent metrics: **NOT MEASURED**. 107/111 candidate test images came from the production checkpoint's old training split.
- Verified-negative false-positive categories: **NOT MEASURED** (no confirmed negative images).
- Semantic annotation quality and farm metrics: **NOT MEASURED**.
- Promotion: **NOT APPROVED**. The candidate was not wired into production; production checkpoints and thresholds remain unchanged.

See `contamination_clean_dataset.json`, `contamination_clean_dataset_validation.json`, and the candidate run metadata for complete provenance.
