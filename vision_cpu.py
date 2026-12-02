"""Produce conservative metadata from ImageNet predictions and scene colors."""
from functools import lru_cache
import timm

from PIL import Image, ImageStat
import torch
from torchvision.models import ResNet50_Weights

from scripts.inspect_image import ImageMetadata


LABELS = ResNet50_Weights.DEFAULT.meta['categories']


@lru_cache(maxsize=1)
def classifier():
    torch.set_num_threads(2)
    model = timm.create_model("legacy_xception.tf_in1k", pretrained=True).eval()
    transform = timm.data.create_transform(**timm.data.resolve_model_data_config(model), is_training=False)
    return model, transform


def classify(path):
    with Image.open(path) as source:
        photo = source.convert("RGB")
    with torch.inference_mode():
        model, transform = classifier()
        probabilities = model(transform(photo).unsqueeze(0))[0].softmax(0)
    labels = LABELS
    # Combine dog breeds and the two gray-wolf classes before selecting a subject.
    scores = {}
    for index, probability in enumerate(probabilities.tolist()):
        subject = labels[index]
        if 151 <= index <= 268:
            subject = "domestic dog"
        elif index in (269, 270):
            subject = "gray wolf"
        scores[subject] = scores.get(subject, 0.0) + probability
    subject = max(scores, key=scores.get)
    light = ImageStat.Stat(photo.convert("L")).mean[0]
    lighting = "dark scene" if light < 70 else "bright scene" if light > 155 else "mid-tone scene"
    category = "animal" if subject in {"domestic dog", "gray wolf", "red fox", "brown bear"} else "other"
    return ImageMetadata(subject=subject, category=category, attributes=[lighting],
                         caption=f"A photo classified as {subject} in a {lighting}.",
                         confidence=scores[subject])
