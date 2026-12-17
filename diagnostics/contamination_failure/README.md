# Contamination-screening failure diagnostic

## Executive result

**The supplied image is not detected by the production contamination detector at its unchanged 0.50 confidence threshold.** The production checkpoint emits no boxes at thresholds 0.20 and above. At 0.10, it emits two boxes with confidences **0.152264** and **0.120285**; both survive the application's scene-object and mushroom-overlap filters. This establishes low model confidence as the immediate reason the combined endpoint reports no contamination region. It does not establish why the model is uncertain.

The preliminary training-label audit found a material unresolved target-definition risk: sampled boxes variously enclose grow bags/substrate and fungal or mushroom-like growth. All 24 reviewed sample decisions remain `UNCERTAIN`; image appearance alone cannot establish whether a growth is a contaminant or whether the intended target is the whole bag. The clean candidate dataset also has **zero confirmed-negative images**. These are important dataset risks, but their contribution to this particular image's low score has not been proven.

**Do not lower the production threshold or promote the candidate checkpoint based on this diagnostic.** The candidate's test metrics are relative to unverified labels, not confirmed biological ground truth.

## Scope and safeguards

- Reproduces the dashboard upload route with the supplied WebP image, then performs diagnostic-only threshold sweeps and candidate/production comparisons.
- Does not change application behavior, production settings, checkpoints, training labels, or source annotations.
- The input copy is `supplied_test_image.webp` (474 × 355 RGB when passed into the API; SHA-256 is recorded in `diagnostic_results.json`).
- Production and candidate checkpoint hashes were identical before and after the run.
- The candidate remains unpromoted.

## Request path and observed response

The dashboard sends the uploaded image as `image/webp` to `POST /api/v1/predict` ([backend route](../../backend/app/api/dashboard.py), [dashboard client](../../dashboard/templates/index.html)). The route decodes the image and runs mushroom detection, health screening, and contamination detection. Mushroom detection uses its own tiled/support-model path; contamination detection runs on the full image at `imgsz=640`, with the configured **0.50** confidence threshold and Ultralytics NMS.

The contamination result then passes application filters:

1. Reject a contamination box when a detected scene-object box covers at least 50% of it (person overlaps have separate rules).
2. Reject a contamination box with IoU ≥ 0.3 against an accepted mushroom detection.

On the supplied image, the combined endpoint returned:

| Component | Result |
|---|---|
| Mushroom detector | 2 detections, confidence 0.4153 and 0.4068 |
| Contamination detector | `not_detected`, count 0, threshold 0.50 |
| Separate health screen | `suspected_contamination` |

The health-screen result is from a separate component; it is not a contamination-detector box or biological confirmation. Similarly, the contamination response's `clear` prediction means only that no detection passed the current detector threshold and filters. It must not be interpreted as proof that the image or grow area is contamination-free.

## Confidence-threshold sweep

These are model outputs after Ultralytics NMS, followed by the application's existing filters. Threshold changes below were diagnostic only.

| Checkpoint | Confidence | Raw boxes | Final boxes | Notes |
|---|---:|---:|---:|---|
| Production | 0.50 | 0 | 0 | Current production behavior |
| Production | 0.40 / 0.30 / 0.20 | 0 | 0 | No boxes at any of these thresholds |
| Production | 0.10 / 0.05 | 2 | 2 | Scores 0.152264 and 0.120285; both pass the application filters |
| Candidate | 0.50 / 0.40 / 0.30 | 0 | 0 | No boxes at any of these thresholds |
| Candidate | 0.20 / 0.10 | 1 | 1 | Score 0.225665 |
| Candidate | 0.05 | 2 | 2 | Scores 0.225665 and 0.054732 |

Because the production boxes survive post-processing at low confidence, the application filters are **not** the immediate cause of the miss. Lowering the confidence threshold would change the miss into low-confidence detections, but this sweep does not show that those boxes are accurate enough for deployment.

## Dataset and annotation evidence

Dataset counts were read from the source and prepared dataset manifests and labels:

| Dataset | Images | Boxes | Confirmed negatives |
|---|---:|---:|---:|
| Clean candidate train | 520 | 539 | 0 |
| Clean candidate validation | 111 | 124 | 0 |
| Clean candidate test | 111 | 123 | 0 |
| **Clean candidate total** | **742** | **786** | **0** |

- The clean candidate annotations use class ID 0, `contamination`. Both loaded contamination checkpoints also map class ID 0 to `contamination`; a class-ID mapping mismatch was not found.
- **331/786 (42.1%)** candidate boxes cover more than half the image. The median annotated box area is 46.6% of an image.
- The original source contains 665 empty-label images (565 train, 67 validation, 33 test). They are unverified, so they remain **unknown**, not confirmed negatives. The clean candidate contains no empty-label images and no confirmed negatives.
- A deterministic, one-box-per-image sample of 24 clean-candidate training examples was visually reviewed. All 24 labels remain `UNCERTAIN`. The observed boxes include whole grow bags, bag/substrate objects, and fungal or mushroom-like bodies. Visual inspection cannot identify the species or determine whether the intended class is the visible organism, a contaminated bag, or a localized contamination region.
- The audit is preliminary and intentionally did not change any source label. Its row-level observations are in [`data/review/contamination_semantic_audit.csv`](../../data/review/contamination_semantic_audit.csv), and the sample is visualized in [`semantic_audit_sample_contact_sheet.jpg`](semantic_audit_sample_contact_sheet.jpg).

### Label-relative test-set comparison

The runner evaluated the 111-image clean-candidate test split at confidence 0.25 and image size 512, matching predictions to existing boxes at IoU 0.5. These are simple annotation-relative counts, **not mAP and not verified contamination accuracy**.

| Checkpoint | Predictions | TP / FP / FN | Precision | Recall | Predicted boxes covering >50% of image |
|---|---:|---:|---:|---:|---:|
| Production | 2 | 1 / 1 / 122 | 0.500 | 0.008 | 0 / 2 |
| Candidate (not promoted) | 111 | 96 / 15 / 27 | 0.865 | 0.780 | 53 / 111 (47.7%) |

The candidate's label-relative scores look stronger on this particular test split, but they depend on the questionable box semantics above. Its large-box rate is consistent with the dataset's broad annotations; it does not prove that the candidate localizes contamination. These numbers are not a basis to promote it.

## Root-cause assessment

| Finding | Assessment | Evidence and limit |
|---|---|---|
| No production detection at the deployed operating point | **Confirmed immediate mechanism; high confidence** | No production boxes at 0.50; two low-confidence boxes appear at 0.10 and survive filters. This explains the endpoint response, not the model's low confidence. |
| Application post-processing suppresses the supplied image's boxes | **Not supported; high confidence** | The boxes survive both application filters when the model emits them at low thresholds. |
| Class-ID mapping error | **Not found; high confidence** | Source YAML and both checkpoints map class 0 to `contamination`. |
| Ambiguous target definition / annotation semantics | **Material risk; causal role unproven** | Broad boxes are common, and the 24-example visual audit found bag/substrate and fungal-body targets, all still uncertain. Resolve whether the task is bag-level screening or localized contamination detection. |
| Lack of verified negatives | **Confirmed dataset gap; effect unquantified** | The clean candidate has no confirmed negatives. Empty source labels have unknown meaning. |
| Domain shift or insufficient model capacity/training | **Unresolved** | The supplied field-style image differs from many staged dark-background dataset images, but one example and this diagnostic do not isolate the cause. |

**Most defensible conclusion:** the deployed threshold is too high for the production model's response to this image; the deeper reason remains unknown. Ambiguous targets and missing confirmed negatives are leading dataset concerns to resolve before retraining or threshold changes.

## Files and reproducibility

- `run_diagnostics.py` — diagnostic runner. It avoids overwriting an existing semantic-audit CSV so preliminary reviewer decisions are preserved.
- `diagnostic_results.json` — full API response, thresholds, raw and filtered boxes, model hashes, dataset inventory, label-relative test results, sampled predictions, and assessment.
- `supplied_test_image.webp` — unchanged copy of the submitted image.
- `mushroom_output.jpg`, `contamination_raw_output.jpg`, `contamination_final_output.jpg`, `combined_output.jpg` — main output visualizations.
- `production_raw_threshold_0.05.jpg`, `production_raw_threshold_0.50.jpg`, `production_final_threshold_0.50.jpg`, `candidate_raw_threshold_0.05.jpg`, `candidate_raw_threshold_0.50.jpg`, `candidate_final_threshold_0.50.jpg` — confidence-sweep views.
- `train_examples/`, `val_examples/`, `test_examples/` — sampled ground-truth and production/candidate overlays.
- `supplied_image_nearest_training_examples.jpg` — rough grayscale-hash neighbors only; not an embedding or proof of domain similarity.

Run from the repository root:

```powershell
python diagnostics\contamination_failure\run_diagnostics.py
```

The run requires the project's existing backend and model dependencies and an available configured inference device.

## Recommended next steps

1. **Agree on the target before changing labels.** Decide whether a positive means a contaminated grow bag (bag-level) or the visible contamination organism/region (localized detection). Define examples for normal mushrooms and expected substrate growth.
2. Have a mushroom-domain reviewer inspect the 24 uncertain examples with source context. Then audit the full annotation set using the agreed rubric; do not use uncertain examples as clean negatives.
3. Collect and confirm representative clean images, including normal mushrooms, healthy bags/substrate, and confusing hard negatives. Add empty labels only for verified negative images.
4. Collect independent ESP32-CAM/farm-condition positive and negative examples. Split by grow bag or capture session to avoid near-duplicate leakage.
5. Retrain only after label and negative-set review. Select an operating threshold on validation data, then report precision, recall, false negatives, and localization quality on an independent, semantically verified test set.
6. Re-run the same supplied-image case and test set. Keep the candidate unpromoted unless it meets a pre-agreed operating target on verified data.

## Settings and artifacts that must not change as part of this diagnosis

- Keep the production threshold at 0.50 until an approved validation demonstrates a safer operating point.
- Do not replace or retrain the production checkpoint, promote the candidate, or relabel source data based on this single image or the preliminary audit.
- Do not describe a no-detection result as biological proof of a clean image.
