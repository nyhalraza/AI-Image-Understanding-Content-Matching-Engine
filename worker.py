import csv
import json
import logging
import math
import os
from urllib.request import Request, urlopen

from scripts.inspect_image import inspect_image
from storage import DATA, database

VISION = os.getenv("VISION_MODEL", "xception-imagenet")
EMBED = os.getenv("EMBED_MODEL", "all-minilm")
MIN_CONFIDENCE = float(os.getenv("MIN_CONFIDENCE", "0.75"))


def corpus_ids():
    with (DATA / "corpus.csv").open(encoding="utf-8-sig", newline="") as source:
        return [row["id"] for row in csv.DictReader(source)]


def embedding(text):
    host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    body = json.dumps({"model": EMBED, "input": text}).encode()
    request = Request(host + "/api/embed", data=body, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=180) as response:
        vector = json.load(response)["embeddings"][0]
    if not vector or not all(math.isfinite(x) for x in vector) or not any(vector):
        raise ValueError("Invalid embedding")
    return json.dumps(vector)


def tracked_call(tenant, job, target, operation, model, function):
    with database(tenant) as db:
        count = db.execute("SELECT count(*) FROM calls WHERE job=?", (job,)).fetchone()[0]
        if count >= int(os.getenv("MAX_CALLS_PER_JOB", "240")):
            raise ValueError("Job call budget exhausted")
        call = db.execute("INSERT INTO calls(job,target,operation,model) VALUES (?,?,?,?)",
                          (job, target, operation, model)).lastrowid
    try:
        result = function()
    except Exception:
        with database(tenant) as db:
            db.execute("UPDATE calls SET status='failed' WHERE id=?", (call,))
        raise
    with database(tenant) as db:
        db.execute("UPDATE calls SET status='ok' WHERE id=?", (call,))
    return result


def process_image(tenant, job, target):
    with database(tenant) as db:
        image = db.execute("SELECT * FROM images WHERE id=?", (target,)).fetchone()
    if image is None or image["vision_model"] != VISION:
        path = DATA / "images" / (target + ".jpg")
        if VISION == "xception-imagenet":
            from vision_cpu import classify
        else:
            classify = inspect_image
        metadata = tracked_call(tenant, job, target, "vision", VISION, lambda: classify(path))
        with database(tenant) as db:
            db.execute("""INSERT INTO images(id,metadata,vision_model,flagged) VALUES (?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET metadata=excluded.metadata,vision_model=excluded.vision_model,
                flagged=excluded.flagged,vector=NULL,embedding_model=NULL""",
                (target, metadata.model_dump_json(), VISION, metadata.confidence < MIN_CONFIDENCE))
    elif image["embedding_model"] == EMBED and image["vector"]:
        return
    with database(tenant) as db:
        meta = json.loads(db.execute("SELECT metadata FROM images WHERE id=?", (target,)).fetchone()[0])
    description = " ".join([meta["subject"], meta["caption"], *meta["attributes"]])
    vector = tracked_call(tenant, job, target, "embedding", EMBED, lambda: embedding(description))
    with database(tenant) as db:
        db.execute("UPDATE images SET vector=?,embedding_model=? WHERE id=?", (vector, EMBED, target))


def run_one(tenant):
    with database(tenant) as db:
        item = db.execute("""SELECT items.*,jobs.kind FROM items JOIN jobs ON jobs.id=items.job
            WHERE state='queued' ORDER BY job, items.rowid LIMIT 1""").fetchone()
        if item is None:
            return False
        job, target = item["job"], item["target"]
        db.execute("UPDATE items SET state='running',attempts=attempts+1 WHERE job=? AND target=?", (job,target))
    try:
        if item["kind"] == "images":
            process_image(tenant, job, target)
        else:
            from matching import process_post
            process_post(tenant, job, target)
        state, error = "done", None
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"[:400]
        state = "failed" if item["attempts"] + 1 >= 3 else "queued"
        if state == "failed":
            logging.error("Job %s item %s failed: %s", job, target, error)
    with database(tenant) as db:
        db.execute("UPDATE items SET state=?,error=? WHERE job=? AND target=?", (state,error,job,target))
    return True
