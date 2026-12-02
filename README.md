# AI Image Understanding & Content Matching Engine

This Python capstone will recommend wildlife photos for articles and explain why an unsuitable candidate was refused. Phase 1 contains the design and the image corpus. The FastAPI service is planned for later phases.

Read [the design](DESIGN.md) for the request flow and database sketch. To reproduce the corpus from the repository root, run:

```sh
python scripts/download_images.py
```

The downloader uses the Python standard library. It saves photos in `data/images/` and skips completed downloads when restarted. The fixed [manifest](data/corpus.csv) records the source observation, photo URL and attribution for ten images per subject across four subjects. Each selected photo carried the CC0 designation in iNaturalist's API. The filenames contain photo IDs. Keep the manifest's subject column for dataset inspection and evaluation only.

Source observations provide starting labels. A photo may contain multiple animals or show indirect evidence such as tracks. Inspect the actual pixels before choosing evaluation examples.
