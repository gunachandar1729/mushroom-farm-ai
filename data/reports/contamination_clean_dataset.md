# Clean contamination candidate dataset

## Dataset and semantics

- Task: one-class YOLO object detection (`contamination`).
- Candidate positives: 742 images and 786 boxes.
- Average annotated boxes per positive image: 1.059.
- Unknown empty-label images excluded: 665.
- Additionally excluded as annotated exact copies: 159.
- Confirmed negative images: 0.
- Semantic annotation quality: NOT MEASURED.

## Grouped splits

- TRAIN: 520 images, 539 boxes.
- VAL: 111 images, 124 boxes.
- TEST: 111 images, 123 boxes.
- Group-aware split seed: 42; validation/test targets: 15%/15%.
- Test remained untouched for training/model selection and was used only for final candidate evaluation and error diagnostics.

## Quality gates

- Exact duplicate images: SHA-256; one canonical copy retained per group.
- Near-duplicate grouping: 58 foreground-crop, rotation-aware DCT pairs grouped into 711 connected groups across all source records.
- Structural validation: PASS; zero exact, detected near-duplicate, or source-group leakage and zero YOLO validation errors. See `contamination_clean_dataset_validation.json`.
- Structural box flags: 331 boxes cover >50% of the image; 32 nearly span one side; none are extremely small, exact duplicate boxes, or within-image IoU >0.5 pairs. The 32 near-full-side examples were visually reviewed and enclose the grow-bag/object; that does not confirm contamination semantics.
- Semantic correctness is not inferred from structural validity.
- Candidate training is permitted on these positive, annotated samples only. The held-out test remains unused for candidate selection.
- Roboflow metadata/remote project status: NOT VERIFIED; only bundled local export metadata was inspected.

## Candidate evaluation

- Candidate trained from `yolo11n.pt` for 10 epochs at 512 px; checkpoint is under `ai_models/candidates/contamination_clean_candidate_20260930_162242_267275/`.
- Held-out test metrics: precision 0.8867, recall 0.8270, F1 0.8558, mAP50 0.8771, mAP50-95 0.6590.
- At confidence 0.25 / match IoU 0.5: 15 predictions and 27 annotations were unmatched. These are annotation-relative, not verified false positives/negatives.
- Production baseline metrics on the clean test set: NOT MEASURED independently; 107/111 test images were in the old production training split.
- Farm and confirmed-negative metrics: NOT MEASURED. Candidate is NOT PROMOTED.

The machine-readable report records all duplicate links, exclusions, per-image structural diagnostics, split statistics, and candidate metrics.
