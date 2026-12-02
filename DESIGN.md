# Image matching engine — Phase 1

An editor needs a relevant photo for an article and a reason to trust the suggestion. Our first library covers red foxes, gray wolves, domestic dogs and brown bears. A full editing interface is outside the scope of this project.

## Follow one request

1. An editor submits the title and body. The service infers what the illustration should show: the subject and any required visual detail. For “How red foxes avoid wolves,” the expected subject is a red fox. For “How to identify wolf tracks,” the required detail is a footprint. Keep a supporting phrase from the article with the decision. If the focus is ambiguous, return a reason and let the editor supply an optional illustration brief. An explicit brief takes precedence.
2. A background worker sends image pixels to an Ollama vision model. Pydantic checks the returned subject, category, attributes, caption and confidence. For example, a response could be `{"subject":"gray wolf","category":"animal","attributes":["gray fur"],"caption":"A gray wolf standing in snow.","confidence":0.91}`. Require nonempty text, a list of nonempty attribute strings, and a numeric confidence from 0 to 1. Reject malformed results. Flag uncertain images for review.
3. The worker uses one embedding model for image descriptions and article text. An embedding is a list of numbers representing meaning. Compare those lists with cosine similarity to rank the images. At 40 images a direct comparison with every stored vector is small enough.
4. Check the subject, any required visible detail, vision confidence and similarity. A photo of a wolf walking in snow can match a wolf article. An article about identifying tracks needs visible prints. A print alone may leave the species uncertain. Recognize aliases such as *Vulpes vulpes* for red fox. Return reasons for each failed check. If every candidate fails, return `no confident match`. Choose score cutoffs using labeled development examples, then measure performance on separate labeled posts.

## Storage and boundaries

FastAPI handles HTTP input. Python functions implement ranking and guard decisions. PostgreSQL stores the records. A separate worker claims persistent jobs so slow model calls can finish after the HTTP request returns.

| Records | What they hold |
| --- | --- |
| Images, image metadata and tags | Image ID, source, processing status, validated model output and normalized tags. Corpus labels stay outside the matching pipeline. |
| Posts and embeddings | Title, body, optional editor brief, inferred intent and its supporting phrase. Store image and post vectors with their model version. |
| Jobs and call records | Item, operation, attempts, progress, terminal failure and estimated cost per call. Check the run budget before each call. |
| Suggestions and reviews | Ranked candidate, similarity, guard decision and reasons. Record the editor's approval or rejection separately. |

Scope reads and writes to the authenticated tenant. Index tenant plus subject for lookup and job status for worker polling. Enforce unique tenant/item/operation/model version for completed work so a retry cannot duplicate results.

## API surface

Queue image processing with `POST /jobs` and inspect progress with `GET /jobs/{id}`. Add an article with `POST /posts`. Use `GET /posts/{id}/images` to read ranked decisions after processing, and `POST /suggestions/{id}/reviews` to record a review. Validate request bodies and tenant ownership at the boundary.
## Delivered implementation

The implementation uses SQLite per tenant, Xception on CPU, and all-minilm embeddings. The earlier sections record the design proposal. For exact routes, persisted fields, operational limits and measured results, see README.md and the SQL migrations. The implemented review route is PUT /posts/{post}/images/{image}/review. The subject rule is recomputed from stored article text and brief when the worker scores a post.
