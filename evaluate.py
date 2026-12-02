"""Measure exact-image top-1 on the fixed evaluation set using the live API."""
import json
from seed import api, wait_job
from storage import DATA


def main():
    examples = json.loads((DATA / "evaluation.json").read_text())
    correct = 0
    for example in examples:
        post = api("/posts", {"title":example["title"], "body":example["body"]})
        wait_job(post["job_id"])
        result = api(f"/posts/{post['post_id']}/images")
        predicted = result["candidates"][0]["image"] if result["status"] == "suggested" else None
        correct += predicted == example["image"]
        print(f"{example['title']} | expected={example['image']} predicted={predicted}")
    print(f"Exact-image top-1: {correct}/{len(examples)} = {correct/len(examples):.1%}")


if __name__ == "__main__":
    main()
