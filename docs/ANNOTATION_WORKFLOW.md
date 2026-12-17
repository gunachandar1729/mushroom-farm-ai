# Human annotation and reviewed-dataset workflow

## Purpose and safety

The Annotation Studio is a local human-in-the-loop workspace for preparing and reviewing image annotations. The user selects the image category, draws or edits boxes, chooses classes, and explicitly reviews each image. It does not call NVIDIA APIs or other external annotation services, does not generate boxes, and does not start training when a dataset is created.

Source ZIPs and source image files remain unchanged. Uploaded/imported working files are stored separately under `data/dataset_manager/`. A new reviewed training dataset is written to a fresh `data/contamination_reviewed_vN/` directory; an existing version is never overwritten. Model candidates and production checkpoints are not changed by annotation or export.

## ZIP label filters and detection classes

ZIPs organized by class folders retain each folder label as the image's `classification_label` (for example `Healthy`, `Mixed_Infected`, and `Single_Infected`). The Annotation Studio's **ZIP label** filter uses those original labels; it is independent of annotation/review status. Image details also show the original ZIP label. Importing a classification ZIP does not generate object boxes or convert a folder name into a box label.

The **Class** selector is for manually drawn detection boxes. It presents **Contamination**, explicitly created custom classes, **No contamination**, and **Custom class**; ZIP folder categories such as `Healthy` and `Single_Infected` are not offered as box classes. Selecting **Contamination** creates the `contamination` YOLO class if it is not already present; **No contamination** is a negative-review action, not a bounding-box class. The user must choose a class before drawing a box. Custom classes are not merged automatically.

For a one-class contamination dataset, the reviewed export can map the source classes to `contamination`. That mapping is applied only to the new export; original annotation class names and boxes remain unchanged.

## Manual review

1. Open **Annotation Studio** and upload image files or inspect/import a ZIP.
2. Filter by the ZIP label and/or annotation review status.
3. Select an image. Draw a box manually, then select its class. Existing boxes can be edited or removed in the canvas/list.
4. Use **Save draft** to save box edits without confirming the image. **Save & Next** saves the image as confirmed only when it has at least one box, then advances through the active image queue (including the next page when needed). For a boxless image, use **Confirm no contamination**; the next-image control never silently treats an empty image as negative.
5. After reviewing the entire image and boxes, explicitly choose **Confirm annotations**, **Confirm no contamination**, **Mark uncertain**, **Reject**, or **Skip**. A confirmed positive needs at least one valid box. A confirmed negative must have no boxes; the user must clear boxes manually before confirming it.
6. Optional reviewer notes and each review-status transition are stored in annotation review history. Box edits continue to use the existing revision history.

Supported review states include `draft`, `confirmed`, `confirmed_negative`, `uncertain`, `rejected`, `skipped`, and `unknown`, as well as legacy import states used by the dataset manager. An empty label by itself remains unknown and does not establish a negative.

The actual annotation statistics endpoint counts image statuses, boxes per class, boxes over 50% of the image, and boundary-touching boxes. These warnings do not move, resize, delete, or relabel boxes.

## YOLO format and reviewed dataset versions

Manual box coordinates are stored normalized to the source image. YOLO label rows use:

```text
class_id x_center y_center width height
```

Each newly created reviewed version includes `images/`, `labels/`, `data.yaml`, `metadata.json`, and a version-specific `README.md`. Confirmed negatives receive an empty label file. Only `confirmed` and `confirmed_negative` images are eligible; draft, uncertain, rejected, skipped, unknown, and legacy unconfirmed images are excluded. The preview reports eligible counts, excluded status counts, splits, class mapping, and validation errors before the user explicitly confirms creation.

Exact duplicate files (matching SHA-256) are kept in the same split. The exporter uses deterministic group-aware 70/15/15 targets and reports the resulting split counts. Near-duplicate groups are not detected by this export, so no claim of leakage-free evaluation should be made from this split alone. Small datasets may have empty splits; this is shown as a warning and must be addressed before meaningful model evaluation.

Class mapping is performed only while creating the export. By default, source classes remain distinct; the user may explicitly map them to the one-class `contamination` target. The source labels and classes are not modified.

The existing `/api/v1/datasets/{dataset_id}/export-yolo` endpoint retains the legacy export flow for fully reviewed datasets with assigned splits. When a dataset uses the human review states, it instead exports only `confirmed` and `confirmed_negative` images, assigns exact duplicates to the same deterministic split, and records excluded statuses in the manifest. Unreviewed, draft, uncertain, rejected, skipped, and unknown images are not exported. Empty splits are noted in the ZIP and must be addressed before evaluation. The Annotation Studio's reviewed-dataset preview and create flow creates a persistent versioned dataset after explicit confirmation. Removing an unused class compacts the remaining YOLO class IDs and rewrites the active annotation labels/previews; it does not remove a class referenced by an annotation.

## API endpoints

- `GET /api/v1/datasets/{dataset_id}/images?classification_label=Healthy` lists images from a ZIP category; the response includes available category names and counts.
- `GET /api/v1/datasets/{dataset_id}/annotation-stats` returns statistics from stored annotations.
- `PUT /api/v1/datasets/images/{image_id}/annotations` saves manually submitted normalized boxes and a review status.
- `POST /api/v1/datasets/images/{image_id}/review` changes the review state without creating boxes.
- `GET /api/v1/datasets/images/{image_id}/annotation-history` returns box revisions.
- `GET /api/v1/datasets/images/{image_id}/review-history` returns status changes, reviewer, notes, and timestamps.
- `GET /api/v1/datasets/{dataset_id}/reviewed-dataset-preview` previews only confirmed positives and confirmed negatives.
- `POST /api/v1/datasets/{dataset_id}/create-reviewed-dataset` creates a version only with explicit `{"confirm": true}`. It never starts training.

## Training and model promotion

Dataset creation is separate from training. Review the generated `data.yaml`, metadata, labels, class map, and split counts before deliberately starting the existing candidate-training workflow. New training must use a unique directory under `ai_models/candidates/`; it must not overwrite production. Model promotion remains a separate, explicit decision and is not part of this workflow.
