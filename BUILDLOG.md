# Build log

## Phase 1 — design and corpus

The developer selected Python/FastAPI and supplied the dedicated GitHub repository. Codex drafted the design, selected four animal subjects, queried iNaturalist for CC0 photos, and wrote the manifest downloader. The design uses an explicit intended subject so an article that mentions multiple animals can still specify which photo the editor wants. No model has classified these photos yet.

The developer spotted tracks, droppings and remains among the first 40 downloads. Codex had checked JPEG readability and accepted the observation labels without inspecting the photos. After visual review, Codex replaced 15 images, including indirect evidence and frames with distracting or distant subjects, and checked the final 40-frame preview against the manifest.

The developer preferred inferring the intended illustration from the article. We changed the design to accept title and body by default and an optional editor brief for ambiguous articles. The footprint example exposed a second requirement: sometimes the article needs a particular visible detail as well as the right species.

## Phase 2 — single-photo trial

Codex wrote a vision request that sends pixels without the source label, filename or manifest. A local schema check accepted a sample record and rejected out-of-range confidence, a blank subject and a string in place of an attribute list. This checks validation only. The first model download lost its connection and required a retry.
