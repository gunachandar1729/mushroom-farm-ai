"""Shared model construction for the image classifier and API inference."""

from torch import nn
from torchvision import models


def build_classifier(class_count: int, weights: models.MobileNet_V3_Small_Weights) -> nn.Module:
    model = models.mobilenet_v3_small(weights=weights)
    model.classifier[3] = nn.Linear(model.classifier[3].in_features, class_count)
    return model
