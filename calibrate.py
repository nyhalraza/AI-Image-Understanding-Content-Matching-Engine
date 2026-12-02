"""Compare cutoffs on four development articles and their labeled candidate pairs."""
from seed import api, wait_job

CASES = [
    ("Red foxes in woodland", "A red fox on a forest floor.", "464718904", "6367395"),
    ("Gray wolf on open ground", "A gray wolf walking across a clearing.", "6367395", "464718904"),
    ("A small domestic dog outdoors", "A pale puppy sits on bare ground.", "630424048", "555653865"),
    ("Brown bears walking", "A brown bear walks on a grassy slope.", "665386712", "737903163"),
]


if __name__ == "__main__":
    pairs = []
    for title, body, positive, negative in CASES:
        post = api("/posts", {"title":title, "body":body})
        wait_job(post["job_id"])
        scores = {row["image"]:row["score"] for row in api(f"/posts/{post['post_id']}/images")["candidates"]}
        pairs.extend([(scores[positive], True), (scores[negative], False)])
    for cutoff in (0.20, 0.30, 0.40, 0.50, 0.60):
        hits = sum(score >= cutoff and relevant for score,relevant in pairs)
        wrong = sum(score >= cutoff and not relevant for score,relevant in pairs)
        print(f"{cutoff:.2f} | relevant accepted {hits}/4 | wrong accepted {wrong}/4")
