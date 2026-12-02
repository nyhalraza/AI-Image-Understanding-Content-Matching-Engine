# AI Image Understanding & Content Matching Engine

This Python capstone will recommend wildlife photos for articles and explain why an unsuitable candidate was refused. Phase 1 contains the design and the image corpus. The FastAPI service is planned for later phases.

Read [the design](DESIGN.md) for the request flow and database sketch. To reproduce the corpus from the repository root, run:

```sh
python scripts/download_images.py
```

The downloader uses the Python standard library. It saves photos in `data/images/` and skips completed downloads when restarted. The fixed [manifest](data/corpus.csv) records the source observation, photo URL and attribution for ten images per subject across four subjects. Each selected photo carried the CC0 designation in iNaturalist's API. The filenames contain photo IDs. Keep the manifest's subject column for dataset inspection and evaluation only.

Each of the 40 selected photos was visually checked for a visible animal consistent with its source label. This matters because a wildlife observation can identify a species from tracks or droppings alone. The [labeled photo preview](data/corpus-preview.jpg) shows every selected frame. Use the IDs in the manifest to load the active collection, including when an older download folder contains retired photos.

## Phase 2 single-photo trial

With Ollama running locally and the corpus downloaded, run these commands in a Python virtual environment:

```sh
python -m pip install -r requirements.txt
ollama pull moondream:1.8b
python scripts/inspect_image.py data/images/593398391.jpg
```

The script sends image bytes and a generic prompt to Ollama. It validates the returned JSON before printing a result. Compare the reported subject and caption with the photo yourself. A valid JSON record can still describe the wrong species.
