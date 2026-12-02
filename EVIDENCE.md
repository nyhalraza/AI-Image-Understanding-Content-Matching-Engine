# Acceptance evidence

These excerpts come from the local 40-photo CPU run. Commands are run after seeding, from the repository root. Counts in the ledger grow when additional articles are submitted.

| Requirement | Observed evidence |
| --- | --- |
| Schema-validated vision | `python verify.py` printed `Validated photos: 40`. A separate invalid record with confidence 1.5 raised Pydantic error `less_than_equal`. |
| Uncertain classifications flagged | `flagged for review: 21` at the 0.75 confidence floor. |
| Background batch, retries and progress | Initial seed job had 40 done items. `test_embedding_retry_reuses_saved_classification ... ok` injected an embedding timeout, recorded the failed call and completed on attempt two with one vision call. |
| Per-call cost tracking and budget | `Call ledger: {('vision', 'ok'): 40, ('embedding', 'ok'): 62} ... estimated API charges USD: 0.0` after acceptance probes. Each call record includes its job and target. `MAX_CALLS_PER_JOB` defaults to 240. |
| Stored embeddings and ranked results | For the woodland fox article, the stored candidate tuples (photo ID, cosine, guard accepted) were `('464718904', 0.620, 1), ('6367395', 0.382, 0), ('737903163', 0.332, 0)` for fox, wolf and dog. |
| Scientific-name matching | `Scientific-name article: suggested 464718904`. Aliases are normalized before embedding. |
| Forced wolf rejection and explanation | `Forced wolf: Subject mismatch: expected red fox, detected gray wolf; Similarity below cutoff`. |
| No suitable candidate | Whale article returned `no_confident_match` with `Article subject unclear or outside the collection` among the reasons. |
| Persistence and indexes | SQLite reports `pending`, `image_subject`, `ranked_suggestions`, and `calls_by_job`. Metadata and tags use validated JSON, vectors use JSON arrays. The recovery test also checks that a second tenant has zero photos. |
| Validated API and review | `Blank article title: HTTP 422`. `Review: approve and reject persisted`. Inspect via GET /posts/{post}/images. |
| Idempotent repeat processing | `Reseed: 40 completed items, 0 additional model calls`. |
| Measured evaluation | `python evaluate.py` printed `Exact-image top-1: 0/12 = 0.0%`. Nine articles received a different image from their labeled target and three received no suggestion. |
| Reproducible submission | README contains the architecture, setup, seed steps, limitations and measured score. The root contains capstone.yaml, .env.example and BUILDLOG.md. |

## Cutoff experiment

```text
0.20 | relevant accepted 4/4 | wrong accepted 2/4
0.30 | relevant accepted 4/4 | wrong accepted 1/4
0.40 | relevant accepted 3/4 | wrong accepted 0/4
0.50 | relevant accepted 2/4 | wrong accepted 0/4
0.60 | relevant accepted 1/4 | wrong accepted 0/4
```

The development experiment isolates cosine similarity on eight labeled pairs. The live guard also checks subject, required details and vision confidence.
