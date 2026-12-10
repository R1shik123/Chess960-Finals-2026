"""Emit auditable real-clock results to Actions logs without artifact storage."""
import hashlib
import json
import os
from collections import Counter, defaultdict
from pathlib import Path

import chess.pgn
from match_ci import book_families, opening, score_pgn
from timing_audit import audit


def report(folder, results, a, b, clock, book, pairs):
    families = book_families(book)
    positions = list(families)
    offset = results["first_opening"] - 1
    selected = [positions[(offset + i) % len(positions)] for i in range(pairs)]
    pgn, = folder.glob("sprt-*.pgn")
    scores = list(score_pgn(pgn, a, b, clock, families))
    actual = Counter()
    terminations = Counter()
    with pgn.open(encoding="utf-8") as handle:
        while (headers := chess.pgn.read_headers(handle)) is not None:
            actual[opening(headers["FEN"])] += 1
            terminations[headers.get("Termination", "missing")] += 1
    if actual != Counter(selected * 2) or len(scores) != pairs:
        raise ValueError("Opening slice or game count differs from dispatch")
    bins = Counter(round(2 * score) for _, score in scores)
    if [bins[k] for k in range(5)] != results["ptnml"]:
        raise ValueError("PGN and fastchess disagree on paired results")
    metrics = defaultdict(lambda: dict(moves=0, nodes=0, ms=0, depth=0))
    fallback_games = defaultdict(lambda: dict(observed=0, fallback=0))
    for path in folder.glob("docker-time-*.jsonl"):
        for line in path.read_text().splitlines():
            row = json.loads(line)
            if "fast_fallback" in row:
                tally = fallback_games[row["name"]]
                tally["observed"] += 1
                tally["fallback"] += int(row["fast_fallback"])
            if row.get("depth") is None or row.get("nodes") is None:
                continue
            dest = metrics[row["name"]]
            dest["moves"] += 1
            for field in ("nodes", "ms", "depth"):
                dest[field] += row[field]
    losses = audit(pgn)
    frozen = {(loss["round"], opening(loss["fen"])) for loss in losses
              if loss["classification"] == "quota freeze"}
    clean = list(score_pgn(pgn, a, b, clock, families, frozen)) if frozen else scores
    if len(clean) + len(frozen) != len(scores):
        raise ValueError("A quota freeze could not be matched to its color-reversed pair")
    sensitivity = dict(games=2*len(clean), points=sum(points for _, points in clean))
    return dict(results, scores=scores, timing_losses=losses, terminations=terminations,
                without_frozen_pairs=sensitivity,
                search_totals=metrics, fallback_games=fallback_games, engines=[a, b])


if __name__ == "__main__":
    env = os.environ
    files = [Path(env[key]) for key in ("ENGINE_A", "ENGINE_B")]
    names = [path.stem for path in files]
    if names[0] == names[1]:
        if env["A_OPTS"] or env["B_OPTS"]:
            names = [f"{name}[{','.join(env[opt].split()) or 'default'}]"
                     for name, opt in zip(names, ("A_OPTS", "B_OPTS"))]
        else:
            names = [names[0] + "-A", names[1] + "-B"]
    book_name = {"h": "holdout", "c": "confirm", "t": "tune"}[env["START"][0]]
    result = report(Path("runs"), json.loads(Path("results.json").read_text()), *names,
                    env["VALUE"], Path(f"tools/books/chess960_{book_name}.epd"), int(env["PAIRS"]))
    files = [path / "bot.py" if path.is_dir() else path for path in files]
    result["sha256"] = [hashlib.sha256(path.read_bytes()).hexdigest() for path in files]
    result["options"] = [env["A_OPTS"], env["B_OPTS"]]
    result["book"] = book_name
    print("CLOCK36_RESULT " + json.dumps(result, separators=(",", ":")))
