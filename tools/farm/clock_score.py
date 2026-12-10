"""Score the frozen run IDs of one two-color experiment at a single actual clock."""
import argparse
from collections import Counter, defaultdict
import json
import random
from math import ceil, log
from statistics import quantiles, stdev
import subprocess

from match_ci import elo

REPO = "R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION"


def github(*args):
    return subprocess.check_output(["gh", *args, "-R", REPO], encoding="utf-8")


def collect(run_id):
    meta = json.loads(github("run", "view", run_id, "--json", "conclusion,jobs,displayTitle"))
    if meta["conclusion"] != "success":
        raise ValueError(f"Run {run_id} is unfinished or failed")
    expected = {job["name"] for job in meta["jobs"] if job["name"].startswith("shard (")}
    rows = []
    for line in github("run", "view", run_id, "--log").splitlines():
        if " CLOCK36_RESULT {" in line:
            rows.append(json.loads(line.split(" CLOCK36_RESULT ", 1)[1]))
    if not rows or expected != {f"shard ({r['shard']})" for r in rows} or len(rows) != len(expected):
        raise ValueError(f"Incomplete or duplicate shards in {run_id}")
    if any(not meta["displayTitle"].endswith(" " + r["dispatch_key"]) for r in rows):
        raise ValueError(f"Dispatch key mismatch in {run_id}")
    return rows


def pairs_for_precision(data, score, half_width=20):
    """Pilot estimate for a fixed 95% interval under one color pair per independent family."""
    if len(data) < 2 or not 0 < score < 1 or any(games != 2 for _, games in data):
        return None
    spread = stdev(points / 2 for points, _ in data)
    if spread == 0:
        return None
    elo_slope = 400 / (log(10) * score * (1 - score))
    return ceil((1.96 * spread * elo_slope / half_width) ** 2)


def summarize(rows, clock):
    reference = rows[0]
    groups = defaultdict(list)
    faults = []
    terms = Counter()
    search = defaultdict(Counter)
    fallbacks = defaultdict(Counter)
    peak_bytes = 0
    wins = draws = losses = 0
    for row in rows:
        for field in ("sha256", "engines", "book", "options"):
            if row.get(field) != reference.get(field):
                raise ValueError(f"Cannot combine different {field}")
        if row["mode"] != "docker" or row["actual_clock"] != clock or row["protocol_value"] != clock:
            raise ValueError("Actual arena protocol mismatch")
        n, w, l, d = row["games"]
        if n != w+l+d or n != 2*len(row["scores"]) or sum(s for _, s in row["scores"]) != w+d/2:
            raise ValueError("PGN points differ from fastchess score")
        for family, score in row["scores"]:
            groups[family].append(score)
        wins += w
        losses += l
        draws += d
        faults.extend(row["timing_losses"])
        terms.update(row["terminations"])
        peak_bytes = max(peak_bytes, row.get("mem_peak") or 0)
        for engine, samples in row.get("search_totals", {}).items():
            search[engine].update(samples)
        for engine, counts in row.get("fallback_games", {}).items():
            fallbacks[engine].update(counts)
    data = [(sum(scores), 2*len(scores)) for scores in groups.values()]
    if len(data) < 2:
        raise ValueError("Too few opening families")
    rng = random.Random(960)
    estimates = []
    for _ in range(4000):
        pts, games = map(sum, zip(*rng.choices(data, k=len(data))))
        estimates.append(elo(pts/games))
    bounds = quantiles(estimates, n=40, method="inclusive")
    score = (wins+draws/2)/(wins+losses+draws)
    sensitivity = None
    if all("without_frozen_pairs" in r for r in rows):
        kept = sum(r["without_frozen_pairs"]["games"] for r in rows)
        points = sum(r["without_frozen_pairs"]["points"] for r in rows)
        if kept:
            sensitivity = dict(games=kept, elo=round(elo(points/kept), 2))
    telemetry = {engine: dict(measured_moves=v["moves"],
                              mean_depth=round(v["depth"]/v["moves"], 2),
                              nodes_per_second=round(1000*v["nodes"]/v["ms"]))
                 for engine, v in search.items() if v["moves"] and v["ms"]}
    return dict(clock=clock, wdl=[wins, draws, losses], elo=round(elo(score), 2),
                cluster_ci95=[round(bounds[0], 2), round(bounds[-1], 2)], families=len(data),
                sha256=reference["sha256"], terminations=terms, timing_losses=faults,
                peak_bytes=peak_bytes or None, search=telemetry, fallback_games=fallbacks,
                without_frozen_pairs=sensitivity,
                estimated_total_pairs_for_20_elo_half_width=pairs_for_precision(data, score))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clock", choices=["0.25", "0.5"], required=True)
    parser.add_argument("runs", nargs="+")
    args = parser.parse_args()
    if len(args.runs) != len(set(args.runs)):
        parser.error("Duplicate run IDs")
    print(json.dumps(summarize([r for run in args.runs for r in collect(run)], args.clock), indent=2))
