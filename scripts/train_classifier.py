"""Train a candidate MobileNetV3-Small image classifier with held-out evaluation."""

from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms

sys.path.insert(0, str(Path(__file__).resolve().parent))
from training_utils import candidate_run_directory, classification_metrics, dataset_sha256, reject_production_output

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.services.classifier import build_classifier


def run_epoch(
    model: nn.Module,
    loader: DataLoader,
    loss_function: nn.Module,
    device: torch.device,
    optimizer: torch.optim.Optimizer | None,
) -> tuple[float, float]:
    is_training = optimizer is not None
    model.train(is_training)
    total_loss = 0.0
    correct = 0
    total = 0
    for images, labels in loader:
        images, labels = images.to(device), labels.to(device)
        if is_training:
            optimizer.zero_grad()
        with torch.set_grad_enabled(is_training):
            predictions = model(images)
            loss = loss_function(predictions, labels)
            if is_training:
                loss.backward()
                optimizer.step()
        total_loss += loss.item() * labels.size(0)
        correct += (predictions.argmax(dim=1) == labels).sum().item()
        total += labels.size(0)
    return total_loss / total if total else 0.0, correct / total if total else 0.0


def evaluate(
    model: nn.Module,
    loader: DataLoader,
    classes: list[str],
    device: torch.device,
) -> dict:
    model.eval()
    actual: list[int] = []
    predicted: list[int] = []
    with torch.no_grad():
        for images, labels in loader:
            logits = model(images.to(device))
            actual.extend(labels.tolist())
            predicted.extend(logits.argmax(dim=1).cpu().tolist())
    return classification_metrics(actual, predicted, classes)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="Dataset containing train/val/test folders")
    parser.add_argument("--output", type=Path, help="Candidate run directory; default is a unique ai_models/*_candidates/run_* folder")
    parser.add_argument("--dataset-id", help="Human-readable dataset name/version for candidate metadata")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--learning-rate", type=float, default=0.001)
    parser.add_argument("--image-size", type=int, default=224)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--train-all", action="store_true", help="Fine-tune the pretrained backbone as well")
    parser.add_argument("--allow-production-output", action="store_true", help="Explicitly allow writing to a production-named directory")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.epochs <= 0 or args.batch_size <= 0 or args.image_size <= 0 or args.learning_rate <= 0:
        raise SystemExit("epochs, batch size, image size, and learning rate must be positive")
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False

    health_classes = {"healthy", "mixed_infected", "single_black_mold", "single_green_mold"}
    train_root = args.data / "train"
    if not train_root.is_dir():
        raise SystemExit(f"Training split is missing: {train_root}")
    expected_default = (
        Path("ai_models/disease_classifier_candidates")
        if health_classes.issubset({path.name for path in train_root.iterdir() if path.is_dir()})
        else Path("ai_models/classifier_candidates")
    )
    if args.output is None:
        args.output = candidate_run_directory(expected_default, "run")
    else:
        try:
            reject_production_output(args.output, args.allow_production_output)
        except ValueError as error:
            raise SystemExit(str(error)) from error
        args.output.mkdir(parents=True, exist_ok=True)

    validation_report = args.output / "dataset_validation.json"
    validator_command = [
            sys.executable,
            str(Path(__file__).with_name("validate_training_dataset.py")),
            "--task",
            "classification",
            "--data",
            str(args.data),
            "--report-json",
            str(validation_report),
        ]
    split_manifest = args.data / "split_manifest.csv"
    if split_manifest.is_file():
        validator_command.extend(["--metadata", str(split_manifest)])
    subprocess.run(validator_command, check=True)
    weights = models.MobileNet_V3_Small_Weights.DEFAULT
    train_transform = transforms.Compose([
        transforms.Resize((args.image_size, args.image_size)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(8),
        transforms.ToTensor(),
        transforms.Normalize(weights.transforms().mean, weights.transforms().std),
    ])
    evaluation_transform = transforms.Compose([
        transforms.Resize((args.image_size, args.image_size)),
        transforms.ToTensor(),
        transforms.Normalize(weights.transforms().mean, weights.transforms().std),
    ])
    train_dataset = datasets.ImageFolder(args.data / "train", transform=train_transform)
    validation_dataset = datasets.ImageFolder(args.data / "val", transform=evaluation_transform)
    test_path = args.data / "test"
    test_dataset = datasets.ImageFolder(test_path, transform=evaluation_transform) if test_path.is_dir() else None
    if not len(train_dataset) or not len(validation_dataset) or not test_dataset or not len(test_dataset):
        raise SystemExit("train, validation, and test splits must each contain readable images")
    if train_dataset.class_to_idx != validation_dataset.class_to_idx:
        raise SystemExit("train and val must contain the same class folders and ordering")
    if test_dataset.class_to_idx != train_dataset.class_to_idx:
        raise SystemExit("test must contain the same class folders and ordering as train")
    for split_name, dataset in (("validation", validation_dataset), ("test", test_dataset)):
        counts = {index: 0 for index in range(len(dataset.classes))}
        for _, class_index in dataset.samples:
            counts[class_index] += 1
        if not all(counts.values()):
            raise SystemExit(f"{split_name} split must contain samples from every class: {counts}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = build_classifier(len(train_dataset.classes), weights)
    if not args.train_all:
        for parameter in model.features.parameters():
            parameter.requires_grad = False
    model.to(device)
    loader_options = {
        "batch_size": args.batch_size,
        "num_workers": 0,
        "pin_memory": device.type == "cuda",
    }
    train_loader = DataLoader(train_dataset, shuffle=True, **loader_options)
    validation_loader = DataLoader(validation_dataset, shuffle=False, **loader_options)
    loss_function = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(
        (parameter for parameter in model.parameters() if parameter.requires_grad),
        lr=args.learning_rate,
    )
    best_macro_f1 = -1.0
    best_validation_metrics = {}
    history = []
    model_files = [
        path for split in ("train", "val", "test")
        for path in (args.data / split).rglob("*")
        if path.is_file()
    ]
    dataset_hash = dataset_sha256(model_files)
    run_metadata = {
        "architecture": "MobileNetV3-Small",
        "dataset": args.dataset_id or str(args.data.resolve()),
        "dataset_sha256": dataset_hash,
        "training_date_utc": datetime.now(timezone.utc).isoformat(),
        "training_mode": "full_fine_tune" if args.train_all else "classifier_head_only",
        "epochs_requested": args.epochs,
        "batch_size": args.batch_size,
        "learning_rate": args.learning_rate,
        "image_size": args.image_size,
        "seed": args.seed,
        "pretrained_weights": str(weights),
        "augmentation": ["resize_square", "random_horizontal_flip", "random_rotation_8_degrees"],
        "class_to_index": train_dataset.class_to_idx,
        "normalization_mean": list(weights.transforms().mean),
        "normalization_std": list(weights.transforms().std),
        "train_samples": len(train_dataset),
        "validation_samples": len(validation_dataset),
        "test_samples": len(test_dataset) if test_dataset else 0,
    }

    for epoch in range(args.epochs):
        train_loss, train_accuracy = run_epoch(
            model, train_loader, loss_function, device, optimizer
        )
        validation_loss, _ = run_epoch(
            model, validation_loader, loss_function, device, None
        )
        validation_metrics = evaluate(
            model, validation_loader, train_dataset.classes, device
        )
        history.append({
            "epoch": epoch + 1,
            "train_loss": train_loss,
            "train_accuracy": train_accuracy,
            "validation_loss": validation_loss,
            "validation_metrics": validation_metrics,
        })
        print(
            f"epoch {epoch + 1}/{args.epochs} train_loss={train_loss:.4f} "
            f"train_acc={train_accuracy:.3f} val_loss={validation_loss:.4f} "
            f"val_macro_f1={validation_metrics['macro_f1']:.3f}"
        )
        if validation_metrics["macro_f1"] > best_macro_f1:
            best_macro_f1 = validation_metrics["macro_f1"]
            best_validation_metrics = validation_metrics
            checkpoint = {
                "model_state": model.state_dict(),
                "classes": train_dataset.classes,
                "image_size": args.image_size,
                **run_metadata,
                "best_epoch": epoch + 1,
                "validation_metrics": best_validation_metrics,
            }
            torch.save(checkpoint, args.output / "best_model.pt")

    best_checkpoint = torch.load(args.output / "best_model.pt", map_location=device, weights_only=False)
    model.load_state_dict(best_checkpoint["model_state"])
    test_metrics = evaluate(
        model,
        DataLoader(test_dataset, shuffle=False, **loader_options),
        train_dataset.classes,
        device,
    )
    run_metadata.update({
        "best_epoch": best_checkpoint["best_epoch"],
        "best_validation_metrics": best_validation_metrics,
        "test_metrics": test_metrics,
        "epoch_history": history,
    })
    (args.output / "classes.json").write_text(
        json.dumps(train_dataset.classes, indent=2),
        encoding="utf-8",
    )
    (args.output / "metrics.json").write_text(
        json.dumps(run_metadata, indent=2),
        encoding="utf-8",
    )
    print(json.dumps({
        "candidate": str((args.output / "best_model.pt").resolve()),
        "validation": best_validation_metrics,
        "test": test_metrics,
    }, indent=2))


if __name__ == "__main__":
    main()
