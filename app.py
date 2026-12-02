import asyncio
import hashlib
import json
import logging
import os
import secrets
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field, StringConstraints

from storage import STATE, database, initialize, new_job
from worker import corpus_ids, run_one


def api_keys():
    configured = os.getenv("CAPSTONE_KEYS")
    if configured:
        return [key.strip() for key in configured.split(",") if key.strip()]
    STATE.mkdir(exist_ok=True)
    path = STATE / "local.key"
    if not path.exists():
        path.write_text(secrets.token_urlsafe(32))
    return [path.read_text().strip()]


def tenant_id(key):
    return hashlib.sha256(key.encode()).hexdigest()


def tenant(x_api_key: Annotated[str, Header()] = ""):
    for key in api_keys():
        if secrets.compare_digest(key.encode(), x_api_key.encode()):
            return tenant_id(key)
    raise HTTPException(401, "Invalid API key")


def work(tenants, stop):
    while not stop.is_set():
        busy = False
        for owner in tenants:
            try:
                busy = run_one(owner) or busy
            except Exception:
                logging.exception("Worker polling failed")
        if not busy:
            stop.wait(0.5)


@asynccontextmanager
async def lifespan(app):
    from threading import Event, Thread
    tenants = [tenant_id(key) for key in api_keys()]
    for owner in tenants:
        initialize(owner)
    stop = Event()
    thread = Thread(target=work, args=(tenants,stop), daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        await asyncio.to_thread(thread.join)


app = FastAPI(title="Wildlife image matcher", lifespan=lifespan)
Owner = Annotated[str, Depends(tenant)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=12000)]


class Article(BaseModel):
    title: Text
    body: Text
    brief: str = Field(default="", max_length=500)


class Review(BaseModel):
    decision: Literal["approve", "reject"]


@app.post("/jobs", status_code=202)
def queue_images(owner: Owner):
    with database(owner) as db:
        return {"job_id": new_job(db, "images", corpus_ids())}


@app.get("/jobs/{job}")
def job_status(job: int, owner: Owner):
    with database(owner) as db:
        if not db.execute("SELECT 1 FROM jobs WHERE id=?", (job,)).fetchone():
            raise HTTPException(404, "Unknown job")
        items = db.execute("SELECT target,state,attempts,error FROM items WHERE job=? ORDER BY target", (job,)).fetchall()
    return {"finished": all(row["state"] in ("done","failed") for row in items),
            "items": [dict(row) for row in items]}


@app.get("/images")
def images(owner: Owner):
    with database(owner) as db:
        rows = db.execute("SELECT id,metadata,flagged FROM images ORDER BY id")
        return [{"id":r["id"],"metadata":json.loads(r["metadata"]),"flagged":bool(r["flagged"])} for r in rows]


@app.post("/posts", status_code=202)
def add_post(article: Article, owner: Owner):
    with database(owner) as db:
        post = db.execute("INSERT INTO posts(title,body,brief) VALUES (?,?,?)",
                          (article.title,article.body,article.brief)).lastrowid
        return {"post_id":post,"job_id":new_job(db,"match",[post])}


@app.get("/posts/{post}/images")
def matches(post: int, owner: Owner):
    with database(owner) as db:
        if not db.execute("SELECT 1 FROM posts WHERE id=?", (post,)).fetchone():
            raise HTTPException(404, "Unknown post")
        item = db.execute("""SELECT state,error FROM items JOIN jobs ON jobs.id=items.job
            WHERE kind='match' AND target=? ORDER BY job DESC LIMIT 1""", (str(post),)).fetchone()
        if item["state"] != "done":
            return {"status":item["state"], "reason":item["error"]}
        rows = db.execute("""SELECT image,score,accepted,reason,decision AS review FROM suggestions
            LEFT JOIN reviews USING(post,image) WHERE post=? ORDER BY accepted DESC,score DESC,image""", (post,)).fetchall()
    return {"status":"suggested" if rows and rows[0]["accepted"] else "no_confident_match",
            "reason":rows[0]["reason"] if rows else "No indexed images available",
            "candidates":[dict(r) for r in rows]}


@app.put("/posts/{post}/images/{image}/review")
def review(post: int, image: str, action: Review, owner: Owner):
    with database(owner) as db:
        row = db.execute("SELECT accepted FROM suggestions WHERE post=? AND image=?", (post,image)).fetchone()
        if not row:
            raise HTTPException(404,"Unknown suggestion")
        if not row["accepted"] and action.decision == "approve":
            raise HTTPException(409,"Candidate failed the mismatch guard")
        db.execute("""INSERT INTO reviews VALUES (?,?,?) ON CONFLICT(post,image)
            DO UPDATE SET decision=excluded.decision""", (post,image,action.decision))
    return {"decision":action.decision}


@app.get("/costs")
def costs(owner: Owner):
    with database(owner) as db:
        return [dict(r) for r in db.execute("SELECT * FROM calls ORDER BY id")]
