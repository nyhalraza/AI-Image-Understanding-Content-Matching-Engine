# AI Image Understanding & Content Matching Engine

A FastAPI backend suggests wildlife photos for articles. It ranks stored embeddings, checks the intended species and required visible details, and explains every acceptance or rejection.

## Run locally

Use Python 3.14 (tested on Windows), a virtual environment and a running Ollama installation. Initial setup downloads Python packages, ImageNet weights, an embedding model and the corpus. Local inference incurs zero API charges. From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ollama pull all-minilm
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

In a second terminal, activate the same environment and run:

```powershell
python seed.py
python verify.py
python calibrate.py
python evaluate.py
python -m unittest -v
```

The seed command fetches the manifest photos, starts the background batch, and waits. Completed classifications and embeddings are reused on subsequent runs. The CPU vision model loads its public pretrained weights on first use. Use one server process per data directory.

For an interactive demo open http://127.0.0.1:8000/docs. The server generates a local key in `.state/local.key`. Enter its contents in the endpoint's `x-api-key` header field. For multiple tenants, set the environment variable `CAPSTONE_KEYS` to comma-separated random keys before starting the server. Each key selects a separate database. Configuration names and defaults appear in [.env.example](.env.example). Set overrides as shell environment variables.

## Architecture

```text
CC0 photo pixels -> Xception classifier + scene brightness -> validated metadata
                                                          -> all-minilm image-description vector
Article title + body + optional brief -> subject/detail rules and article vector
                                       -> cosine ranking over all indexed images
                                       -> species, confidence, detail and similarity checks
                                       -> explained suggestion or no_confident_match
                                       -> editor approval or rejection
```

FastAPI queues work and returns a job ID. A background thread retries each failed item up to three attempts. The SQLite migrations live in `migrations/`. Image metadata includes normalized tags, a templated caption and the model's score. The call ledger records operation, target, job, model, status and estimated charge. A per-job call cap limits repeated work. A saved model result survives a later embedding timeout. An interrupted external call whose result was never saved can run again.

[Design history](DESIGN.md) · [40 labeled thumbnails](data/corpus-preview.jpg) · [Corpus sources and licenses](data/corpus.csv) · [Acceptance evidence](EVIDENCE.md) · [AI build log](BUILDLOG.md)

## Results and limitations

The measured exact-image top-1 score is **0/12 (0.0%)** on the fixed, visually labeled [evaluation articles](data/evaluation.json). An abstention counts as a miss. The fox demonstration and the forced-wolf rejection pass. On the more specific evaluation articles, several photos of the same species have identical descriptions and embeddings. Ties use photo ID. The default classifier can identify species and scene brightness but cannot reliably describe actions, clothing, fine coat details or footprints. The vision confidence is an uncalibrated model score. One gray wolf was labeled red fox, so a subject check can inherit a vision error.

On eight separately labeled development pairs, a cosine cutoff of 0.40 accepted three of four positives and zero of four negatives. The confidence floor is an initial engineering choice of 0.75. Title-first rules recognize the four supported subjects, their listed aliases and a small set of requested details. Ambiguous or unknown subjects are rejected. The optional editor brief overrides the inferred intent.

The original design proposed PostgreSQL and a generative Ollama vision model. The verified local configuration uses SQLite and a CPU ImageNet classifier with Ollama embeddings. The optional Moondream integration is available through `VISION_MODEL=moondream:1.8b`; its runtime output has not been verified. Rerun the image seed and create new article jobs after changing model configuration. The corpus labels are used for curation and assessment. The classifier receives pixels alone.
