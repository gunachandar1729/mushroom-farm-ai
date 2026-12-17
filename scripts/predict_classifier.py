"""Run the trained mushroom/no-mushroom classifier on one image."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch
from PIL import Image
from torchvision import models, transforms

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.services.classifier import build_classifier


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()

    checkpoint = torch.load(args.model, map_location="cpu", weights_only=False)
    weights = models.MobileNet_V3_Small_Weights.DEFAULT
    model = build_classifier(len(checkpoint["classes"]), weights)
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    preprocess = transforms.Compose([
        transforms.Resize((checkpoint["image_size"], checkpoint["image_size"])),
        transforms.ToTensor(),
        transforms.Normalize(weights.transforms().mean, weights.transforms().std),
    ])
    image = preprocess(Image.open(args.image).convert("RGB")).unsqueeze(0)
    with torch.no_grad():
        probabilities = torch.softmax(model(image), dim=1)[0]
    class_index = int(probabilities.argmax())
    print(json.dumps({"prediction": checkpoint["classes"][class_index], "confidence": round(float(probabilities[class_index]), 4)}))


if __name__ == "__main__":
    main()