"""Download the fixed Phase 1 corpus. Run from any working directory."""

import csv
from pathlib import Path
from urllib.request import urlopen


def main():
    data = Path(__file__).resolve().parents[1] / "data"
    images = data / "images"
    images.mkdir(exist_ok=True)
    with (data / "corpus.csv").open(encoding="utf-8-sig", newline="") as manifest:
        for row in csv.DictReader(manifest):
            target = images / (row["id"] + ".jpg")
            if target.exists():
                continue
            with urlopen(row["url"], timeout=45) as response:
                photo = response.read()
            if not photo.startswith(b"\xff\xd8") or not photo.endswith(b"\xff\xd9"):
                raise ValueError(f"Expected a JPEG for {target.name}")
            temporary = target.with_suffix(".part")
            temporary.write_bytes(photo)
            temporary.replace(target)
            print(f"Downloaded {target.name}")


if __name__ == "__main__":
    main()
