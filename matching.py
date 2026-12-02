"""Small, explainable guard for the four subjects in this collection."""
import json
import math
import os
import re

from storage import database
from worker import EMBED, MIN_CONFIDENCE, embedding, tracked_call

ALIASES = {
    "red fox": ("red foxes", "red fox", "foxes", "fox", "vulpes vulpes"),
    "gray wolf": ("gray wolf", "grey wolf", "wolf", "wolves", "canis lupus"),
    "domestic dog": ("dog", "dogs", "puppy", "puppies", "husky", "canis familiaris"),
    "brown bear": ("brown bear", "brown bears", "grizzly", "grizzlies", "ursus arctos"),
}
DETAILS = {"footprint": ("footprint", "footprints", "paw print", "paw prints", "tracks"),
           "winter coat": ("winter coat", "winter fur", "winter pelage")}
MIN_SIMILARITY = float(os.getenv("MIN_SIMILARITY", "0.40"))


def mentions(text, aliases):
    return {name for name, words in aliases.items()
            if any(re.search(r"\b" + re.escape(word) + r"\b", text.lower()) for word in words)}


def intent(title, body, brief):
    focus = brief or title
    # For "how foxes avoid wolves", the phrase before "avoid" sets the focus.
    primary = re.split(r"\b(?:avoid|avoids|evade|evades)\b", focus, maxsplit=1, flags=re.I)[0]
    subjects = mentions(primary, ALIASES)
    if not subjects and not brief:
        subjects = mentions(body, ALIASES)
    details = mentions(brief or (title + " " + body), DETAILS)
    return subjects, details


def cosine(left, right):
    if len(left) != len(right) or not left or not all(map(math.isfinite, left + right)):
        raise ValueError("Incompatible embeddings")
    denominator = math.hypot(*left) * math.hypot(*right)
    if denominator == 0:
        raise ValueError("Empty embedding direction")
    return sum(a * b for a, b in zip(left, right)) / denominator


def guard(subjects, details, metadata, similarity, cutoff):
    reasons = []
    detected = {name for name, words in ALIASES.items() if metadata["subject"].lower() in words}
    if metadata["subject"].lower() in {"fox", "foxes"}:
        detected = set()
    if len(subjects) != 1:
        reasons.append("Article subject unclear or outside the collection")
    elif subjects != detected:
        reasons.append(f"Subject mismatch: expected {next(iter(subjects))}, detected {metadata['subject']}")
    visible = " ".join([metadata["caption"], *metadata["attributes"]])
    for missing in sorted(details - mentions(visible, DETAILS)):
        reasons.append(f"Required detail unconfirmed: {missing}")
    if metadata["confidence"] < MIN_CONFIDENCE:
        reasons.append("Low vision confidence")
    if similarity < cutoff:
        reasons.append("Similarity below cutoff")
    return reasons


def process_post(tenant, job, target):
    with database(tenant) as db:
        post = db.execute("SELECT * FROM posts WHERE id=?", (target,)).fetchone()
    if post["embedding_model"] == EMBED and post["vector"]:
        vector = json.loads(post["vector"])
    else:
        text = " ".join([post["brief"], post["title"], post["body"]]).strip()
        for name, scientific in (("red fox", "Vulpes vulpes"), ("gray wolf", "Canis lupus"),
                                 ("domestic dog", "Canis familiaris"), ("brown bear", "Ursus arctos")):
            text = re.sub(r"\b" + scientific + r"\b", name, text, flags=re.I)
        saved = tracked_call(tenant, job, target, "embedding", EMBED, lambda: embedding(text))
        with database(tenant) as db:
            db.execute("UPDATE posts SET vector=?,embedding_model=? WHERE id=?", (saved, EMBED, target))
        vector = json.loads(saved)
    subjects, details = intent(post["title"], post["body"], post["brief"])
    with database(tenant) as db:
        images = db.execute("SELECT * FROM images WHERE embedding_model=?", (EMBED,)).fetchall()
        for image in images:
            score = cosine(vector, json.loads(image["vector"]))
            reasons = guard(subjects, details, json.loads(image["metadata"]), score, MIN_SIMILARITY)
            db.execute("""INSERT INTO suggestions VALUES (?,?,?,?,?)
                ON CONFLICT(post,image) DO UPDATE SET score=excluded.score,
                accepted=excluded.accepted,reason=excluded.reason""",
                (target, image["id"], score, not reasons, "; ".join(reasons) or "Subject and score checks passed"))
