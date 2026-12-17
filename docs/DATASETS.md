# MycoField dataset inventory and task boundaries

## Current submission task

The current project focuses on **mushroom and contamination object detection**
and manually reviewing/creating annotations for the project's own data. The
ESP32-CAM, DHT22, and Supabase describe the deployed farm setup (confirmed by
the project team); the device writer/firmware is maintained outside this
repository. Historical species, disease, maturity, and growth datasets below
are research/inventory context, not all current project objectives. Growth
measurement is out of current scope.

This document records what is locally present and how each source can be used.
The machine-readable inventory and duplicate detail are generated under
`data/reports/dataset_inventory/`. They are inspection artifacts, not model
performance claims.
The current snapshot and NOT MEASURED metrics are summarized in
`data/reports/dataset_version.json`.

## Separate datasets by learning task

| Task | Appropriate labels | Current project source / status | Use |
|---|---|---|---|
| Mushroom detection | Mushroom boxes or masks | Annotated Oyster source; prepared single-class YOLO dataset | Primary project detection task; review label quality and leakage before quoting results |
| Health/disease classification | Image-level, disease-specific condition labels | Existing four-class Mendeley-derived source; a new three-label ZIP has overlapping images and different label semantics | Keep original labels; only map after biological/annotation review |
| Contamination detection | Contamination boxes | Existing Roboflow one-class contamination export | Distinct from image-level disease classification |
| Maturity/growth detection | Explicitly defined maturity boxes or stages | Historical oyster annotations may contain maturity labels | Historical/out of current scope; do not mix into current mushroom/contamination objective |
| Species/category classification | Species/category image-level labels | Bangladesh 2024 ZIP, prepared as its own dataset | Candidate classification only; not disease, contamination, or detector labels |
| Farm validation | Reviewed images from the actual MycoField farm/camera | `data/farm_validation/` templates | Held out; never copied into training |

No image-level label is converted into a fake object box. Empty YOLO labels are
valid only for reviewed negative images. Do not treat “not annotated” as
“negative”.

## Downloaded archives

The downloaded ZIPs remain in place and were inspected directly without
extraction:

- Bangladesh: `D:\download\Mushroom Image Dataset (Bangladesh, 2024).zip`.
  Its embedded README names Mendeley Data, but provides placeholder DOI/URL
  and claims 1,860 images/six species. The archive contains 850 readable
  images/five folders, so that source description conflicts with the delivered
  archive. No license is established by the local files.
- Disease: `D:\download\Mushroom Disease Dataset (Healthy, Single Infected.zip`.
  The local name lacks a closing parenthesis. Embedded metadata identifies
  761 JPEGs and gives capture/device/location/date and suspected disease
  descriptions; it does not declare a license.

Both archives passed ZIP CRC validation. Neither raw ZIP was edited.

## Bangladesh image dataset

Observed folder counts:

| Original folder label | Images |
|---|---:|
| `Button Mushroom ` | 91 |
| `Golden Oyster Mushroom ` | 66 |
| `Oyster Mushroom ` | 48 |
| `White oyster ` | 596 |
| `Yellow Oyster Mushroom ` | 49 |

All 850 images decoded as RGB JPEG; no corrupt images, bounding boxes,
segmentation masks, or environmental/cultivation metadata were found. All
folder names include trailing spaces. The embedded README lists six classes,
including Pink Oyster, but the delivered archive has five and no Pink Oyster
folder. Class labels should be treated as unverified until the contradictory
README and archive provenance are resolved.

The separate prepared dataset at
`data/prepared/bangladesh_mushroom_2024/species_classification/` contains 833
images after excluding 17 byte-identical copies. A 64-bit grayscale
average-hash graph (Hamming distance <= 4) creates 669 connected capture-like
groups, assigned as groups with seed 42 to approximately 70/15/15 splits. The
folder labels were trimmed only in the prepared copy; original names are
retained in each task manifest. The raw archive is unchanged. The 123 pairs
reported by the ZIP inspector use a separate 64-bit dHash. Per-split manifests
and the preparation report record the split.

This is only a species/category classification candidate. It has no detector,
disease, contamination, or maturity labels and is not farm validation.

## Disease ZIP label compatibility

Observed classes are `Healthy` (299), `Mixed_Infected` (315), and
`Single_Infected` (147). Embedded metadata says the last class can include
suspected Trichoderma, Aspergillus, or Rhizopus, and mixed examples may contain
healthy+mold or mold+mold. These are not equivalent by name alone to the
current MycoField health classes:

`healthy`, `mixed_infected`, `single_black_mold`, `single_green_mold`.

No automatic mapping is permitted. `Single_Infected` does not identify which
mold, and `Mixed_Infected` needs its biological definition reviewed. The
external archive has 35 extra exact duplicate copies; 43 archive entries match
images in the existing project by SHA-256, including existing split data.
Do not merge before de-duplicating against every current train/validation/test
sample. The mapping table is maintained in
`data/reports/disease_label_mapping.md`.
The review-only three-label preparation contains 683 unique images after
archive-level and project-level exact duplicates were excluded. Its grouped
train/validation/test split validates with no exact, near-duplicate, or group
leakage, but no model was trained and the source labels remain unmapped.

## Existing project sources

See `data/reports/dataset_inventory/dataset_inventory.md` and
`dataset_inventory.json` for refreshed counts, classes, configured labels,
metadata, extension counts, and duplicate evidence. Important findings from
the local validator:

- Existing oyster YOLO split: 555 images, 8,243 annotated mushroom boxes;
  388/111/56 images across train/val/test. The validator reports
  39 out-of-bounds boxes and 3,784 cross-split near-duplicate pairs. It has
  zero empty/background images, so do not use this split for model selection.
  The prepared candidate copy below removes the invalid rows and groups
  near-duplicates before splitting.
- The basic mushroom candidate is sourced only from the nested
  `Mushroom Labelled Images` YOLO export whose `classes.txt` is `mushroom`;
  it is not sourced from maturity labels. All 8,282 YOLO boxes match their
  paired Pascal VOC box coordinates at six-decimal precision. However, 8,277
  of the source's 8,282 VOC objects are marked `difficult=1`; visual semantic
  review and farm-domain negatives are still needed.
- The candidate preparation is at
  `data/prepared/oyster_detection_candidate_v1/`: 555 unique images, 8,243
  in-bounds boxes, 388/83/84 train/val/test images, and zero empty-background
  images. It groups 8,194 near-duplicate pairs and capture bursts into 14
  split groups; the validator reports no cross-split duplicates or errors.
  This prevents measured perceptual-hash leakage but cannot establish
  independent bags/cultivation cycles because those IDs are unavailable.
- Existing contamination YOLO: 1,566 images, 958 boxes and 665 empty-label
  images across its 1,348/145/73 splits. The one-class `contamination` labels
  make this an object-detection dataset, not a healthy-vs-contaminated image
  classifier. The original split had 268 byte-identical copies and extensive
  near-duplicate leakage. Empty-label meaning is undocumented; all 665 such
  images are classified UNKNOWN and excluded, with no confirmed negatives.
  The cleaned candidate at `data/prepared/contamination_clean/` retains 742
  unique annotated images and 786 boxes in 520/111/111 train/val/test splits.
  Exact copies are excluded and source-name rotation variants plus
  foreground-crop, rotation-aware DCT matches remain in one group. The clean
  split validator reports zero exact, detected near-duplicate, and group
  leakage. Structural checks pass; semantic annotation quality remains
  NOT MEASURED. See `data/manifests/contamination_unknown.csv`,
  `data/reports/contamination_duplicate_report.md`, and
  `data/reports/contamination_clean_dataset.md`. A 10-epoch candidate was
  trained from pretrained YOLO11n weights and was NOT PROMOTED; its test
  metrics are dataset-specific, and a clean production-baseline comparison
  cannot be measured because 107/111 held-out images were in the production
  checkpoint's old training split.
- Existing four-class disease splits: 680 images (476/136/68); validator
  reports cross-split near duplicates. The downloaded disease ZIP overlaps
  these images; do not claim independence or combine blindly.
- The separate maturity candidate at
  `data/prepared/oyster_maturity_detection_v2/` has 555 images and 8,242
  recognized mature/immature boxes. It uses the validator's shared average-hash
  implementation plus timestamp-burst grouping. The validator reports no
  exact, near-duplicate, or group leakage. No bag/cultivation-cycle IDs were
  found, so this does not prove farm-independent evaluation. The earlier
  `oyster_maturity_detection/` output failed leakage validation and is marked
  do-not-train.
- Original HEIC source has 680 files. Pillow lacks an HEIC decoder in this
  environment; these are not counted as corrupt merely because they could not
  be decoded.
- The `data/mushroom_roboflow/` staging directory is empty. User-named public
  Roboflow projects have not been downloaded; their user-provided counts and
  labels are estimates until checked against an export.
- Public-page checks were attempted for the user-named Roboflow sources. Four
  pages returned HTTP 403; two returned only the Roboflow upload shell rather
  than project metadata. No image counts, labels, licenses, versions, or terms
  were independently confirmed, and no datasets were downloaded.

The two existing YOLO `data.yaml` files had stale absolute paths and now use
repo-relative `path: .`. No annotations were adjusted. Validator findings are
stored in `existing_oyster_yolo_validation.json` and
`existing_contamination_validation.json`.

## Split and duplicate policy

1. Compare SHA-256 across all candidate images and existing project images
   before combining sources.
2. Keep byte-identical images together or exclude duplicate copies from the
   candidate set; never delete raw data.
3. Where source/capture metadata is available, use source/cycle/session/bag
   groups. If absent, perceptual-hash connected components are a conservative
   proxy—not proof that images share a capture. Keep each component in a
   single split and manually review cross-label components.
4. Keep test data untouched until candidate selection from validation is
   complete.
5. Keep actual-farm validation separate. No external dataset is copied under
   `data/farm_validation/`.

## Reproduce inventory/preparation

```powershell
.\.venv\Scripts\python.exe scripts\inspect_external_dataset.py `
  --archive "D:\download\Mushroom Image Dataset (Bangladesh, 2024).zip" `
  --archive "D:\download\Mushroom Disease Dataset (Healthy, Single Infected.zip" `
  --search-root "D:\download" `
  --compare-root data `
  --report-dir data\reports\dataset_inventory

.\.venv\Scripts\python.exe scripts\prepare_external_species_dataset.py `
  --archive "D:\download\Mushroom Image Dataset (Bangladesh, 2024).zip" `
  --output data\prepared\bangladesh_mushroom_2024\species_classification `
  --manifest-dir data\manifests\species_classification `
  --task species_category_classification `
  --seed 42
```

Preparation outputs must be empty/non-existent. The scripts do not extract
over the raw archive, overwrite an existing dataset, train a detector, or
modify production models.
