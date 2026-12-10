#!/usr/bin/env python3
"""Match Docker arena time forfeits to turn diagnostics from the same PGN shard."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

import chess.pgn


def timing_rows(folder):
    rows = defaultdict(list)
    for path in folder.glob("docker-time-*.jsonl"):
        with path.open() as fh:
            for line in fh:
                row = json.loads(line)
                if {"fen", "moves", "name", "ms", "throttled_usec"} <= row.keys():
                    key = row["fen"], row["moves"], row["name"]
                    rows[key].append((path.name, row))
    return rows


def forfeits(path):
    with path.open(encoding="utf-8") as fh:
        while (game := chess.pgn.read_game(fh)) is not None:
            if game.headers.get("Termination", "").lower() == "time forfeit":
                yield game


def audit(path):
    rows = timing_rows(path.parent)
    details = []
    for game in forfeits(path):
        headers = game.headers
        last = game.end()
        color = {"0-1": "White", "1-0": "Black"}.get(headers["Result"])
        loser = headers[color] if color else None
        moves = sum(1 for _ in game.mainline()) - 1
        referee = re.search(r"\b([0-9]+\.[0-9]+)s(?:[, }]|$)", last.comment)
        referee_ms = 1000 * float(referee[1]) if referee else None
        candidates = rows.get((headers.get("FEN"), moves, loser), ())
        if referee_ms is not None:
            candidates = [entry for entry in candidates if abs(entry[1]["ms"] - referee_ms) <= 5]
        detail = {"pgn": str(path), "round": headers["Round"], "fen": headers.get("FEN"),
                  "loser": loser, "ply": moves + 1,
                  "move": last.san() if last.move else None, "referee_ms": referee_ms}
        if len(candidates) == 1 and referee_ms is not None:
            source, row = candidates[0]
            environment = row["throttled_usec"] >= 50_000
            detail.update({"classification": "quota freeze" if environment else "non-quota time loss",
                           "diagnostics": source, "throttled_usec": row["throttled_usec"],
                           "bot_ms": row["ms"], "gap_ms": row.get("gap_ms"), "post_ms": row.get("post_ms")})
        else:
            detail["classification"] = "unclassified"
        details.append(detail)
    return details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("match", type=Path, help="a run directory containing pgn-*/ shards")
    args = parser.parse_args()
    pgns = sorted(args.match.glob("pgn-*/*.pgn"))
    if not pgns:
        parser.error(f"no PGN shards found under {args.match}")
    losses = [loss for pgn in pgns for loss in audit(pgn)]
    env = sum(loss["classification"] == "quota freeze" for loss in losses)
    print(json.dumps({"pgns": len(pgns), "time_forfeits": len(losses), "quota_freezes": env,
                      "requires_review": len(losses) - env, "losses": losses}, indent=2))
    return len(losses) != env


if __name__ == "__main__":
    raise SystemExit(main())
