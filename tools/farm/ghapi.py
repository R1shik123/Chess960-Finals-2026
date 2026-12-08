"""Cheaper GitHub API use for the farm lanes (A1, 8 Dec: the 5,000 requests / hour budget is the bottleneck).

- run_status(): conditional requests (If-None-Match with the last ETag); a 304 answer does not count against the
  rate limit, so polling a run that hasn't changed is free.
- find_runs(): one workflow-runs list request finds every run of a wave by title.
- wait_budget(): below 20 % of the hourly budget, sleep until the reset (rate_limit itself is free).
- every counted request is appended to runs/api-usage.log (time, lane, kind) for the requests-per-hour report.
POLL is the interval between status polls of a running wave (A1: 2-5 minutes).
"""

import datetime as dt
import json
import os
import subprocess
import time
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
REPO = os.environ.get("FARM_REPO", "R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION")   # a teammate's fork: his runners and API budget
POLL = 180
LOG = KIT / "runs" / "api-usage.log"
LANE = os.environ.get("FARM_LANE", "?")
_etag = {}


def log(kind, n=1):
    LOG.parent.mkdir(exist_ok=True)
    with open(LOG, "a") as fh:
        fh.write(f"{int(time.time())} {LANE} {kind} {n}\n")


def gh(*args, kind="other"):
    log(kind)
    return subprocess.run(["gh", *args], capture_output=True, text=True)


def budget():
    """(remaining, limit, reset epoch); the rate_limit endpoint itself is free."""
    r = subprocess.run(["gh", "api", "rate_limit", "--jq", ".resources.core | [.remaining, .limit, .reset]"],
                       capture_output=True, text=True)
    try:
        return tuple(json.loads(r.stdout))
    except (ValueError, TypeError):
        return None


def wait_budget(frac=0.2):
    """Back off while fewer than frac of the hourly requests remain."""
    while True:
        b = budget()
        if not b or b[0] >= frac * b[1]:
            return
        pause = max(30, min(900, b[2] - time.time() + 5))
        print(f"[api] {b[0]}/{b[1]} requests left: backing off {pause:.0f} s", flush=True)
        time.sleep(pause)


def run_status(run_id):
    """The run's status ('queued', 'in_progress', 'completed'...), via a conditional request."""
    key = str(run_id)
    old = _etag.get(key)
    args = ["api", "-i", f"repos/{REPO}/actions/runs/{run_id}"]
    if old:
        args += ["-H", f"If-None-Match: {old[0]}"]
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    head, _, body = r.stdout.partition("\r\n\r\n")
    if not body:
        head, _, body = r.stdout.partition("\n\n")
    first = head.splitlines()[0] if head else ""
    if " 304" in first and old:
        return old[1]                                  # unchanged: not counted against the limit
    log("status")
    etag = next((line.split(":", 1)[1].strip() for line in head.splitlines() if line.lower().startswith("etag:")), None)
    try:
        status = json.loads(body)["status"]
    except (ValueError, KeyError):
        return None
    if etag:
        _etag[key] = (etag, status)
    return status


def find_runs(titles, t0, tries=30, wait=10):
    """Run ids for the given display titles created after t0 (one list request per try for all of them)."""
    found = {}
    for _ in range(tries):
        time.sleep(wait)
        log("list")
        r = subprocess.run(["gh", "api", f"repos/{REPO}/actions/workflows/farm-batch.yml/runs?per_page=60",
                            "--jq", "[.workflow_runs[] | {id, display_title, created_at}]"],
                           capture_output=True, text=True)
        try:
            runs = json.loads(r.stdout or "[]")
        except ValueError:
            runs = []
        for run in runs:
            created = dt.datetime.fromisoformat(run["created_at"].replace("Z", "+00:00")).timestamp()
            t = " ".join(run["display_title"].split())
            if t in titles and t not in found and created >= t0 - 30:
                found[t] = run["id"]
        if len(found) == len(set(titles)):
            break
    return found
