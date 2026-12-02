"""Seed photos through the running API and wait for the batch to finish."""
import json
import os
import time
from collections import Counter
from urllib.request import Request, urlopen

from scripts.download_images import main as download_images
from storage import STATE


def api(route, body=None, method=None):
    key = os.getenv("CAPSTONE_KEYS", "").split(",")[0].strip() or (STATE / "local.key").read_text().strip()
    url = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/") + route
    payload = None if body is None else json.dumps(body).encode()
    request = Request(url, data=payload, method=method, headers={"X-API-Key":key,"Content-Type":"application/json"})
    with urlopen(request,timeout=30) as response:
        return json.load(response)


def wait_job(job):
    while True:
        status = api(f"/jobs/{job}")
        if status["finished"]:
            failures = [item for item in status["items"] if item["state"] == "failed"]
            if failures:
                raise RuntimeError(f"{len(failures)} failed items; first failure: {failures[0]}")
            return status
        time.sleep(0.5)


if __name__ == "__main__":
    download_images()
    job = api("/jobs", {}, "POST")["job_id"]
    print("Image job", job, flush=True)
    print(dict(Counter(item["state"] for item in wait_job(job)["items"])))
