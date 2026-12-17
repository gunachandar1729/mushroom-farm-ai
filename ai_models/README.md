# AI models and experiment artifacts

This folder contains trained model checkpoints, run outputs, and isolated
experiments. The current project focus is object detection for **mushrooms and
contamination**, supported by a manually reviewed dataset workflow. A folder
name or a checkpoint alone does not prove that a model is the one used in the
live deployment.

## Main subfolders

- `yolov11/runs/`: YOLO run outputs and checkpoints, including the default
  mushroom, background-support, and contamination paths referenced by
  `backend/app/api/dashboard.py`.
- `yolov11/weights/`, `yolov11/configs/`, `yolov11/candidates/`: model weights,
  run configurations, and candidate experiments.
- `candidates/`: separately recorded YOLO candidate runs. The documented clean
  contamination candidate was trained but **not promoted**.
- `classifier_candidates/`: classifier experiments, including a
  MobileNetV3-Small species/category run. That experiment is not a
  mushroom/contamination detection result and should not be used to claim
  disease-detection performance.
- `disease_classifier/`: MobileNetV3-Small classifier checkpoint and class map
  used by legacy/optional image-analysis code; outside the primary project
  scope unless specifically selected and validated for the demo.
- `disease_detection/`: task organization folder; do not infer a separately
  validated disease detector solely from its name.
- `growth_measurement/`: legacy/out-of-scope organization folder. Growth
  measurement is not a current project deliverable.
- `datasets/raw/`, `datasets/annotated/`, `datasets/processed/`: model-workflow
  dataset organization. Runtime manual annotation workspaces are under
  `data/dataset_manager/`.

Use `docs/DATASETS.md`, `docs/TRAINING.md`, `docs/EVALUATION.md`, and the
submission checklist before quoting results. Contamination candidate metrics
are limited by test overlap and the lack of verified-negative and actual-farm
validation data.
