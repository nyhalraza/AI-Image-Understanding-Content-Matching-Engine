"""Classify a photo using local Ollama. Only its pixels reach the model."""

import argparse
import base64
import json
import os
from pathlib import Path
from typing import Annotated
from urllib.request import Request, urlopen

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ImageMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    subject: Text
    category: Text
    attributes: list[Text]
    caption: Text
    confidence: float = Field(ge=0, le=1)


def inspect_image(path: Path) -> ImageMetadata:
    pixels = base64.b64encode(path.read_bytes()).decode("ascii")
    payload = {
        "model": os.getenv("VISION_MODEL", "moondream:1.8b"),
        "prompt": (
            "Describe what is visible in this photo. Identify the main subject, "
            "its broad category, visible attributes, and a short factual caption. "
            "If you cannot identify a species, use a broader subject. "
            "Estimate confidence in your identification from 0 to 1."
        ),
        "images": [pixels],
        "format": ImageMetadata.model_json_schema(),
        "stream": False,
        "options": {"temperature": 0},
    }
    host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    request = Request(
        host + "/api/generate",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=180) as response:
        result = json.load(response)
    return ImageMetadata.model_validate_json(result["response"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    print(inspect_image(args.image).model_dump_json(indent=2))
