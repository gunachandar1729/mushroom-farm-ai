# Training workflow

## 0. Download the Roboflow contamination dataset

The contamination detector uses the Roboflow Universe project
[mushroom_contamination](https://universe.roboflow.com/istiaques-workspace/mushroom_contamination).
Use a Roboflow API key stored in an environment variable; never commit the key
or place it in a script.

The shared project URL does not include a version number. Select the version
from the Roboflow project page, then run:

```powershell
$env:ROBOFLOW_API_KEY = "YOUR_ROBOFLOW_API_KEY"
py scripts/download_roboflow_dataset.py `
	--version 1 `
	--format yolov11 `
	--output data/contamination_roboflow
```

The downloader validates the export and prints the generated `data.yaml` path.
If the project does not offer a `yolov11` export, use `--format yolov8`; the
Ultralytics trainer can read either YOLO export. The API key is read only from
`ROBOFLOW_API_KEY`; ZIP paths are checked before extraction and output folders
must be empty.

Train the contamination detector from that YAML:

```powershell
py scripts/train_yolo_detector.py `
	--data data/contamination_roboflow/data.yaml `
	--model yolo11n.pt `
	--epochs 50 `
	--name mushroom_contamination_roboflow
```

The dataset's class names are preserved from Roboflow. Review `data.yaml`
before training and confirm that the labels represent contamination rather
than general mushroom presence.

## 1. Export Supabase data

Create a local `.env` or set these variables in PowerShell. Use an anon/read-only
key with SELECT and Storage read policies. Do not use a service-role key until
the policies are verified, and never put any service-role key in firmware,
frontend code, or Git.

```powershell
$env:SUPABASE_URL = "https://YOUR_PROJECT.supabase.co"
$env:SUPABASE_READ_KEY = "YOUR_ANON_OR_READ_ONLY_KEY"
$env:SUPABASE_SENSOR_TABLE = "environment_readings"
$env:SUPABASE_PHOTO_TABLE = "mushroom_observations"
$env:SUPABASE_IMAGE_BUCKET = "mushroom-images"
$env:SUPABASE_IMAGE_PATH_COLUMN = "image_filename"
py scripts/export_supabase_dataset.py
```

The exporter writes sensor readings to `data/supabase/sensor_readings.csv`,
photo records to `data/supabase/camera_metadata.json`, and downloaded images to
`data/supabase/images/`. `images_manifest.csv` maps each source storage path
and record ID to a stable, content-independent local image name.

## 2. Validate source data and build classification splits

The first AI objective is whole-image classification, so bounding boxes are not
needed. Create this source structure using existing images and background images:

```text
data/classification_source/
	mushroom/
	no_mushroom/
```

Prepare splits without overwriting non-empty output. If several images come
from one bag, capture burst, or camera session, create a CSV with
`filename,group_id` columns and pass it to the splitter so related images stay
in one split. Use unique filenames in the group manifest; add the optional
`--group-manifest data/classification_groups.csv` argument only when that file
exists.

```powershell
py scripts/prepare_classification_dataset.py `
  --source data/classification_source `
  --output data/classification `
  --seed 42
py scripts/validate_training_dataset.py `
  --task classification `
  --data data/classification `
  --metadata data/classification/split_manifest.csv
```

The validator is read-only and reports unreadable images, class/split counts,
exact duplicates, near-duplicate leakage, and group leakage. It does not repair
or relabel source data.

## 3. Train a candidate classifier

```powershell
py scripts/train_classifier.py --data data/classification --epochs 10
```

Training requires `train`, `val`, and `test` folders. A unique candidate run
folder is written under `ai_models/classifier_candidates/` (or
`ai_models/disease_classifier_candidates/` for the four health classes). The
checkpoint is selected by validation macro-F1; the test set is evaluated only
after selecting the checkpoint. Metrics include a confusion matrix, weighted
and macro scores, and relevant false-positive/false-negative counts. Metadata
records class order, transforms, dataset hash, seed, and hyperparameters. The
default run fine-tunes only the classifier head; use `--train-all` for full
fine-tuning. Production-named model directories are blocked unless
`--allow-production-output` is explicitly supplied.

## 4. Test one image

```powershell
py scripts/predict_classifier.py --model ai_models/classifier_candidates/run_<id>/best_model.pt --image path/to/image.jpg
```

The result is JSON containing `prediction` and `confidence`. This
mushroom/no-mushroom model does not diagnose disease, identify species, or
determine mushroom health.

## 5. Train the mushroom health classifier

The Mendeley Mushroom Disease Dataset is an image-level classifier dataset,
not a bounding-box dataset. After converting the source HEIC files to JPEG and
creating `train`, `val`, and `test` folders, train the MobileNetV3 classifier:

```powershell
py scripts/train_classifier.py `
	--data data/mushroom_disease_classification `
	--epochs 20 `
	--batch-size 16 `
	--train-all
```

The checkpoint stores these classes: `healthy`, `mixed_infected`,
`single_black_mold`, and `single_green_mold`. The dashboard loads
`ai_models/disease_classifier/best_model.pt` when available and applies it to
detected mushroom crops for a health-screening result. The classifier was trained
on image-level disease labels, so crop-level inference may be out of distribution;
its score is not a calibrated probability or confirmed diagnosis. Low-confidence
results are reported as unavailable. Keep the YOLO contamination detector as the
separate region-level alert model; the classifier should not be treated as a
replacement for it, and a suspected health-screening result should be reviewed
before action is taken.

The training script uses `ImageFolder` class ordering and saves it in both the
checkpoint and `classes.json`. Inference verifies these mappings match before
loading weights. Training and inference both resize directly to the checkpoint's
square image size, convert RGB pixels to tensors, and normalize with the
ImageNet mean and standard deviation used by MobileNetV3-Small. The checked-in
disease dataset is small and imbalanced across classes; validate on representative
farm images and calibrate scores before using the health screen operationally.

Keep actual labeled farm data separate under `data/farm_validation/health/`.
Evaluate a candidate on the farm `val` class folders and write the JSON report
outside the dataset:

```powershell
py scripts/evaluate_classifier_candidate.py `
  --model ai_models/disease_classifier_candidates/run_<id>/best_model.pt `
  --data data/farm_validation/health/test `
  --calibration-data data/farm_validation/health/calibration `
  --output ai_models/disease_classifier_candidates/farm_validation_<id>.json
```

The evaluation reports `Insufficient farm validation data` unless every model
class has at least 10 reviewed samples. Temperature scaling and ECE are
diagnostic-only; the separate calibration split is never used for evaluation,
and neither the checkpoint nor application output is changed. Do not fabricate
or report metrics when farm data is missing or insufficient.

## 6. Prepare the extracted YOLO dataset

The maturity dataset stores YOLO labels separately from the raw images. This
command pairs them by filename and merges the source class IDs `0` and `1` into
one class named `mushroom`. Reviewed deployment-domain negatives may be added
with empty labels. Optional group IDs keep source bursts together:

```powershell
py scripts/prepare_yolo_mushroom_dataset.py `
	--raw-images "C:\Users\Gunachandar\Desktop\Mushroom_dataset\Raw Images" `
	--labels "C:\Users\Gunachandar\Desktop\Mushroom_dataset\labelled data\Maturity Labelled Images and Annotation Files\YOLO Format" `
	--output ai_models/datasets/mushroom_yolo
```

The negative-image and group-manifest options are optional. The script creates
`data.yaml`, `images/`, `labels/`, and `split_manifest.csv`; it refuses
non-empty output directories. Add `--negative-images data/curated_mushroom_negatives`
and/or `--group-manifest data/mushroom_capture_groups.csv` only when those
reviewed inputs exist. Validate the data before training:

```powershell
py scripts/validate_training_dataset.py `
  --task yolo `
  --data ai_models/datasets/mushroom_yolo/data.yaml `
  --metadata ai_models/datasets/mushroom_yolo/split_manifest.csv
```

## 7. Train the detector

```powershell
py scripts/train_yolo_detector.py `
	--data ai_models/datasets/mushroom_yolo/data.yaml `
	--epochs 50
```

Local YOLO runs go to unique candidate folders under
`ai_models/yolov11/candidates/`. Test metrics are computed only after the
validation-selected checkpoint is fixed. Farm results are separate; missing
farm validation images or annotated target classes are reported as
`Insufficient farm validation data`. Add `--farm-data
data/farm_validation/mushroom_detection/data.yaml` only after the independent
farm `val` dataset is populated and reviewed.

## 8. Monitor local training

Open a second VS Code PowerShell terminal while training is running:

```powershell
.\scripts\monitor_yolo_training.ps1
```

The monitor refreshes every 10 seconds and shows completed epochs, percentage,
precision, recall, mAP, GPU usage, and checkpoint status. Use `Ctrl+C` to stop
the monitor without stopping training.

## 9. Add cloud background images

Use cloud images that contain no mushrooms as negative YOLO examples:

```powershell
py scripts/add_supabase_backgrounds.py `
	--dataset "C:\Users\Gunachandar\Desktop\Mushroom_dataset\prepared_mushroom_yolo"
```

The script adds verified cloud backgrounds to the training split only, skips
images already in the dataset, and creates empty label files. Keep separate
varied backgrounds in validation and test so evaluation does not leak adjacent
camera frames. Run the validator again after adding them.

## 10. Retrain both detectors in Google Colab

Use the safe, versioned Colab workflow in [docs/colab_training.md](../docs/colab_training.md).
It includes separate scripts for mushroom and contamination detection, held-out
test evaluation, and candidate checkpoints that do not overwrite the current
models.

## 11. Inspect and prepare external datasets

Inventory user-downloaded archives without extracting or modifying them:

```powershell
.\.venv\Scripts\python.exe scripts\inspect_external_dataset.py `
  --archive "D:\download\Mushroom Image Dataset (Bangladesh, 2024).zip" `
  --archive "D:\download\Mushroom Disease Dataset (Healthy, Single Infected.zip" `
  --search-root "D:\download" `
  --compare-root data `
  --report-dir data\reports\dataset_inventory
```

The inspector checks ZIP CRCs and member images, image formats/dimensions,
folder labels, annotation sidecars, metadata/license files, exact SHA-256
duplicates, within-archive near duplicates, and byte-identical matches against
project images. It never extracts the raw ZIPs. Large/unsupported image formats
are reported as requiring a decoder rather than silently treated as corrupt.

The Bangladesh ZIP currently has image-level category labels only. To prepare
its separate species/category candidate with exact duplicates removed and
perceptual near-duplicate groups kept in one split:

```powershell
.\.venv\Scripts\python.exe scripts\prepare_external_species_dataset.py `
  --archive "D:\download\Mushroom Image Dataset (Bangladesh, 2024).zip" `
  --output data\prepared\bangladesh_mushroom_2024\species_classification `
  --manifest-dir data\manifests\species_classification `
  --task species_category_classification `
  --seed 42
```

`--task disease_health_classification` prepares a separate experiment without
changing source labels; add `--exclude-project-root data` to exclude images
already present in project data. Do not use that mode to train the four-class
health model until the external disease labels are explicitly reviewed and
approved. Preparation refuses non-empty output paths and does not modify raw
archives. See [DATASETS.md](../docs/DATASETS.md) for class limitations and
[TRAINING.md](../docs/TRAINING.md) before training any candidate.

For the local maturity-labelled oyster source, prepare a distinct two-class
candidate and validate it before training:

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

The candidate uses the same average-hash implementation as the validator.
No maturity model has been trained, and the source contains no bag/cultivation
cycle IDs; see the leakage caveat in [DATASETS.md](../docs/DATASETS.md).