"""Acceptance checks against the running, seeded service."""
from collections import Counter
from urllib.error import HTTPError
from seed import api, wait_job
from scripts.inspect_image import ImageMetadata


def match(title, body):
    post = api("/posts", {"title":title, "body":body})
    wait_job(post["job_id"])
    return post["post_id"], api(f"/posts/{post['post_id']}/images")


if __name__ == "__main__":
    photos = api("/images")
    for photo in photos:
        ImageMetadata.model_validate(photo["metadata"])
    flagged = sum(p["flagged"] for p in photos)
    assert len(photos) == 40 and flagged > 0
    print("Validated photos:", len(photos), "| flagged for review:", flagged)
    before = len(api("/costs"))
    wait_job(api("/jobs", {})["job_id"])
    assert len(api("/costs")) == before
    print("Reseed: 40 completed items, 0 additional model calls")
    post, result = match("Red foxes in woodland", "A red fox on a forest floor.")
    best = result["candidates"][0]
    print("Fox article:",result["status"], best)
    assert result["status"] == "suggested" and best["image"] == "464718904"
    wolf = next(c for c in result["candidates"] if c["image"] == "6367395")
    assert not wolf["accepted"] and "Subject mismatch" in wolf["reason"]
    print("Forced wolf:",wolf["reason"])
    for decision in ("approve","reject"):
        review = api(f"/posts/{post}/images/{best['image']}/review", {"decision":decision}, "PUT")
        assert review["decision"] == decision
        assert api(f"/posts/{post}/images")["candidates"][0]["review"] == decision
    print("Review: approve and reject persisted")
    _, alternative = match("Vulpes vulpes in woodland","A Vulpes vulpes on a forest floor.")
    print("Scientific-name article:",alternative["status"],alternative["candidates"][0]["image"])
    assert alternative["status"] == "suggested" and alternative["candidates"][0]["image"] == best["image"]
    _, miss = match("A whale breaching","A humpback whale in the ocean.")
    assert miss["status"] == "no_confident_match"
    print("No suitable image:",miss["status"],"|",miss["reason"])
    try:
        api("/posts", {"title":" ", "body":"text"})
    except HTTPError as exc:
        assert exc.code == 422
        print("Blank article title: HTTP 422")
    else:
        raise AssertionError("Blank title accepted")
    calls = api("/costs")
    print("Call ledger:", dict(Counter((r["operation"],r["status"]) for r in calls)),
          "| estimated API charges USD:",sum(r["cost_usd"] for r in calls))
