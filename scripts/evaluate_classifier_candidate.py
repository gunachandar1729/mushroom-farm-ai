"""Evaluate a candidate classifier on a separate farm-validation ImageFolder.

Temperature scaling and ECE are diagnostic artifacts only; this script never
changes the checkpoint or the application's inference behavior.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import torch
import torch.nn.functional as functional
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms

sys.path.insert(0, str(Path(__file__).resolve().parent))
from training_utils import classification_metrics

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.services.classifier import build_classifier


def expected_calibration_error(probabilities: torch.Tensor, targets: torch.Tensor, bins: int = 15) -> float:
    confidence, predictions = probabilities.max(dim=1)
    correct = predictions.eq(targets)
    error = torch.zeros((), dtype=torch.float64)
    for lower in torch.linspace(0, 1, bins + 1)[:-1]:
        upper = lower + 1 / bins
        selected = (confidence > lower) & (confidence <= upper)
        if selected.any():
            error += selected.double().mean() * (confidence[selected].mean() - correct[selected].double().mean()).abs()
    return float(error)


def temperature_scale(logits: torch.Tensor, targets: torch.Tensor) -> float:
    log_temperature = torch.zeros((), requires_grad=True)
    optimizer = torch.optim.LBFGS([log_temperature], lr=0.1, max_iter=50)

    def closure() -> torch.Tensor:
        optimizer.zero_grad()
        temperature = log_temperature.exp().clamp(0.05, 20.0)
        loss = functional.cross_entropy(logits / temperature, targets)
        loss.backward()
        return loss

    optimizer.step(closure)
    return float(log_temperature.detach().exp().clamp(0.05, 20.0))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True, help="Candidate .pt checkpoint")
    parser.add_argument("--data", type=Path, required=True, help="Farm ImageFolder with one directory per checkpoint class")
    parser.add_argument("--calibration-data", type=Path, help="Separate ImageFolder used only to fit an analysis temperature")
    parser.add_argument("--output", type=Path, required=True, help="JSON report path outside the dataset")
    parser.add_argument("--min-samples-per-class", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=32)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.min_samples_per_class < 1 or args.batch_size < 1:
        raise SystemExit("minimum samples per class and batch size must be positive")
    checkpoint = torch.load(args.model, map_location="cpu", weights_only=False)
    classes = checkpoint.get("classes")
    if not isinstance(classes, list) or not classes:
        raise ValueError("Candidate checkpoint is missing its class list")
    class_to_idx = checkpoint.get("class_to_index", {name: index for index, name in enumerate(classes)})
    if class_to_idx != {name: index for index, name in enumerate(classes)}:
        raise ValueError("Checkpoint class ordering is inconsistent with class_to_index metadata")
    weights = models.MobileNet_V3_Small_Weights.DEFAULT
    preprocess = transforms.Compose([
        transforms.Resize((int(checkpoint["image_size"]), int(checkpoint["image_size"]))),
        transforms.ToTensor(),
        transforms.Normalize(
            checkpoint.get("normalization_mean", list(weights.transforms().mean)),
            checkpoint.get("normalization_std", list(weights.transforms().std)),
        ),
    ])
    dataset = datasets.ImageFolder(args.data, transform=preprocess)
    if dataset.classes != classes:
        raise ValueError(f"Farm class folders/order {dataset.classes} do not match checkpoint classes {classes}")
    counts = {label: 0 for label in classes}
    for _, target in dataset.samples:
        counts[classes[target]] += 1
    insufficient = {
        label: count
        for label, count in counts.items()
        if count < args.min_samples_per_class
    }
    report: dict[str, Any] = {
        "status": "Insufficient farm validation data" if insufficient else "evaluated",
        "model": str(args.model.resolve()),
        "farm_dataset": str(args.data.resolve()),
        "class_to_index": class_to_idx,
        "samples_per_class": counts,
        "minimum_samples_per_class": args.min_samples_per_class,
        "insufficient_classes": insufficient,
        "calibration_is_analysis_only": True,
        "production_checkpoint_modified": False,
    }
    if not insufficient:
        model = build_classifier(len(classes), weights)
        model.load_state_dict(checkpoint["model_state"])
        model.eval()
        logits_batches = []
        targets_batches = []
        loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=False, num_workers=0)
        with torch.no_grad():
            for images, targets in loader:
                logits_batches.append(model(images))
                targets_batches.append(targets)
        logits = torch.cat(logits_batches)
        targets = torch.cat(targets_batches)
        raw_probabilities = logits.softmax(dim=1)
        raw_predictions = raw_probabilities.argmax(dim=1).tolist()
        report.update({
            "sample_count": len(dataset),
            "classification_metrics": classification_metrics(targets.tolist(), raw_predictions, classes),
            "negative_log_likelihood": float(functional.cross_entropy(logits, targets)),
            "expected_calibration_error_15_bins": expected_calibration_error(raw_probabilities, targets),
        })
        report["temperature_scaling"] = {
            "status": "not computed",
            "reason": "Provide a separate --calibration-data split; evaluation data is never used to fit temperature.",
        }
        if args.calibration_data:
            calibration_dataset = datasets.ImageFolder(args.calibration_data, transform=preprocess)
            if calibration_dataset.classes != classes:
                raise ValueError(
                    f"Calibration class folders/order {calibration_dataset.classes} do not match checkpoint classes {classes}"
                )
            calibration_counts = {label: 0 for label in classes}
            for _, target in calibration_dataset.samples:
                calibration_counts[classes[target]] += 1
            calibration_insufficient = {
                label: count
                for label, count in calibration_counts.items()
                if count < args.min_samples_per_class
            }
            report["temperature_scaling"]["calibration_samples_per_class"] = calibration_counts
            if calibration_insufficient:
                report["temperature_scaling"].update({
                    "status": "Insufficient calibration data",
                    "insufficient_classes": calibration_insufficient,
                })
            else:
                calibration_loader = DataLoader(
                    calibration_dataset,
                    batch_size=args.batch_size,
                    shuffle=False,
                    num_workers=0,
                )
                calibration_logits = []
                calibration_targets = []
                with torch.no_grad():
                    for images, calibration_batch_targets in calibration_loader:
                        calibration_logits.append(model(images))
                        calibration_targets.append(calibration_batch_targets)
                calibration_logits_tensor = torch.cat(calibration_logits)
                calibration_targets_tensor = torch.cat(calibration_targets)
                temperature = temperature_scale(calibration_logits_tensor, calibration_targets_tensor)
                scaled_probabilities = (logits / temperature).softmax(dim=1)
                report["temperature_scaling"] = {
                    "status": "analysis only",
                    "calibration_dataset": str(args.calibration_data.resolve()),
                    "calibration_samples_per_class": calibration_counts,
                    "analysis_temperature": temperature,
                    "calibration_negative_log_likelihood": float(
                        functional.cross_entropy(calibration_logits_tensor / temperature, calibration_targets_tensor)
                    ),
                    "evaluation_expected_calibration_error_15_bins": expected_calibration_error(
                        scaled_probabilities,
                        targets,
                    ),
                    "applied_to_checkpoint_or_application": False,
                }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
