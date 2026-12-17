# Retrain YOLO detectors in Google Colab

The current checkpoints are kept as rollback copies. Colab writes each run to a
new, timestamped candidate path; it never replaces the models used by the app.
Train mushroom detection and contamination detection as separate one-class
object detectors.

## 1. Prepare and review the datasets

### Mushroom detector

Use the prepared YOLO dataset at:

```text
C:\Users\Gunachandar\Desktop\Mushroom_dataset\prepared_mushroom_yolo
```

The current dataset has very few explicit mushroom-free images. This is a
major source of room/person false positives. Add verified room/background
photos as YOLO negatives (an empty `.txt` label file for each image) before
training. The project's Supabase background helper can add cloud images that
you have verified contain no mushrooms:

```powershell
Copy-Item `
  -Path "C:\Users\Gunachandar\Desktop\Mushroom_dataset\prepared_mushroom_yolo" `
  -Destination "C:\Users\Gunachandar\Desktop\mushroom_yolo_colab" `
  -Recurse

py scripts/add_supabase_backgrounds.py `
  --dataset "C:\Users\Gunachandar\Desktop\mushroom_yolo_colab" `
  --limit 100
```

Only run that helper if every selected cloud photo is truly mushroom-free.
The helper puts these added frames in the training split only and skips image
names already present in the dataset, so adjacent cloud frames are not split
between training and evaluation. A negative image must have an empty label
file; images with mushrooms need correctly drawn mushroom boxes. Manually
curate separate, varied room/background images for validation and test.

Create a ZIP containing the *contents* of the reviewed dataset folder:

```powershell
Compress-Archive `
  -Path "C:\Users\Gunachandar\Desktop\mushroom_yolo_colab\*" `
  -DestinationPath "C:\Users\Gunachandar\Desktop\prepared_mushroom_yolo.zip" `
  -Force
```

### Contamination detector

The existing public contamination dataset is generic and does not adequately
represent the white growth in the supplied oyster grow-bag photo. Add
representative, correctly box-annotated images from this farm, including:

- Confirmed contamination examples, with boxes around only the contaminated
  regions.
- Healthy oyster mushroom/mycelium examples labelled as clear when appropriate.
- Normal substrate, bags, people, shelves, and other backgrounds labelled clear.

For a useful first farm-specific retraining, collect at least 50-100 distinct,
representative contamination-positive images and a comparable range of healthy
and clear farm scenes. The same physical photo or near-duplicate burst must
not appear in more than one split.

Use distinct source images for train, validation, and test. Do not place near
duplicate frames from the same capture sequence in different splits. Keep the
test split untouched until the final evaluation. Export a one-class YOLO
dataset named `contamination` and ZIP its contents as:

```text
mushroom_contamination_yolo.zip
```

The current dataset can be used as an initial baseline, but its test score does
not establish performance on this farm. Do not call low-confidence model output
a confirmed contamination diagnosis.

## 2. Upload datasets to Google Drive

Create this folder in Google Drive and upload the two ZIP files:

```text
MyDrive/mushroom_training/
    prepared_mushroom_yolo.zip
    mushroom_contamination_yolo.zip
```

## 3. Train in Colab

1. Open [Google Colab](https://colab.research.google.com/) and choose
   **Runtime > Change runtime type > T4 GPU** (or another available GPU).
2. Upload `scripts/colab_train_mushroom.py` to the Colab runtime and run:

   ```python
   %run /content/colab_train_mushroom.py
   ```

3. Upload `scripts/colab_train_contamination.py` and run:

   ```python
   %run /content/colab_train_contamination.py
   ```

Each script checks the ZIP paths, class mapping, split folders, image/label
pairing, and explicit negative/clear examples; trains YOLO11s at 640px with
early stopping; evaluates validation before the held-out `test` split; and
records the dataset archive hash, training configuration, UTC date, class
mapping, and metrics. Candidate names include microseconds and never replace
production weights:

```text
MyDrive/mushroom_training/runs/
MyDrive/mushroom_training/candidates/
```

The candidate folder contains versioned `.pt` checkpoints and JSON validation,
test, and optional farm-validation metrics. Existing checkpoints are not
deleted or overwritten. Farm results are kept separate and are reported as
`Insufficient farm validation data` when the farm YAML, validation images, or
annotated target class is missing.

Optionally place a separately reviewed farm dataset at
`MyDrive/mushroom_training/farm_validation/mushroom_detection/data.yaml` or
`.../contamination/data.yaml`. Do not copy training/test frames into it.

## 4. Review before activation

Review validation metrics first, then test precision, recall, mAP50, mAP50-95,
per-class results, and saved prediction plots. Also test against separate,
manually labelled farm images:

- Mushroom frames and room/person-only negatives for the mushroom detector.
- Confirmed contaminated, healthy, and clear grow-bag frames for the
  contamination detector.

Do not pick thresholds or declare success from training-set scores alone.
Choose confidence thresholds using a validation set that includes the false
positive and false negative cases that matter in this farm.

## 5. Activate a validated candidate without replacing old weights

Download the selected candidate files from Drive into:

```text
ai_models/yolov11/candidates/
```

Set these optional entries in the local `.env` to the selected checkpoint
paths. Leave any model entry unset to continue using its existing default.

```dotenv
MUSHROOM_DETECTOR_MODEL_PATH=ai_models/yolov11/candidates/mushroom_best_<run-id>.pt
MUSHROOM_BACKGROUND_DETECTOR_MODEL_PATH=ai_models/yolov11/candidates/mushroom_background_best_<run-id>.pt
CONTAMINATION_DETECTOR_MODEL_PATH=ai_models/yolov11/candidates/contamination_best_<run-id>.pt
```

The mushroom detector's optional background model path is only needed if a
separate background-aware candidate was trained. Restart the backend after
changing `.env`. Keep the old checkpoint files until the candidate has been
tested in the running dashboard and explicitly accepted.
