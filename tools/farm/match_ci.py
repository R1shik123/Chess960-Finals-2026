#!/usr/bin/env python3
"""Compute an Elo interval over opening families from verified paired match PGNs."""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import random
import re
from statistics import quantiles

import chess
import chess.pgn


def opening(fen):
    return chess.Board(fen, chess960=True).epd(shredder=True)


def book_families(path):
    families = {}
    for line in path.read_text().splitlines():
        if line.strip():
            fen = " ".join(line.split()[:4])
            position = opening(fen)
            start = re.search(r"holdout start (\d+)", line)
            families[position] = start[1] if start else position
    return families


def score_pgn(path, a, b, clock, families, exclude_pairs=()):
    pairs = defaultdict(dict)
    white_score = {"1-0": 1, "1/2-1/2": 0.5, "0-1": 0}
    with path.open(encoding="utf-8") as fh:
        while (game := chess.pgn.read_headers(fh)) is not None:
            if {game["White"], game["Black"]} != {a, b}:
                raise ValueError(f"{path}: unexpected engine names")
            tc = game.get("TimeControl", "").removesuffix("/move")
            if tc != clock:
                raise ValueError(f"{path}: clock {tc!r} differs from {clock!r}")
            position = opening(game["FEN"])
            if position not in families:
                raise ValueError(f"{path}: position absent from book: {position}")
            key = (game["Round"], position)
            a_white = game["White"] == a
            if a_white in pairs[key] or game["Result"] not in white_score:
                raise ValueError(f"{path}: duplicate color or unfinished result in round {key[0]}")
            score = white_score[game["Result"]]
            pairs[key][a_white] = score if a_white else 1 - score
    for (round_no, position), scores in pairs.items():
        if len(scores) != 2:
            raise ValueError(f"{path}: missing reversed-color game in round {round_no}")
        if (round_no, position) not in exclude_pairs:
            yield families[position], sum(scores.values())


def elo(score):
    p = min(max(score, 1e-6), 1 - 1e-6)
    return 400 * math.log10(p / (1 - p))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", required=True, type=Path)
    parser.add_argument("--clock", required=True, choices=("0.25", "0.5"))
    parser.add_argument("--a", required=True, help="exact candidate PGN engine name")
    parser.add_argument("--b", required=True, help="exact baseline PGN engine name")
    parser.add_argument("pgns", nargs="+", type=Path)
    args = parser.parse_args()
    if args.a == args.b:
        parser.error("supply two distinct PGN engine names")

    families = book_families(args.book)
    groups = defaultdict(list)
    ptnml = Counter()
    try:
        for pgn in dict.fromkeys(path.resolve() for path in args.pgns):
            for family, score in score_pgn(pgn, args.a, args.b, args.clock, families):
                groups[family].append(score)
                ptnml[round(2 * score)] += 1
    except (KeyError, ValueError) as exc:
        parser.error(str(exc))
    clusters = [(sum(scores), 2 * len(scores)) for scores in groups.values()]
    if len(clusters) < 2:
        parser.error("the PGNs must cover two or more opening families")

    points, games = map(sum, zip(*clusters))
    rng = random.Random(1337)
    draws = []
    for _ in range(4000):
        sample = rng.choices(clusters, k=len(clusters))
        sample_points, sample_games = map(sum, zip(*sample))
        draws.append(elo(sample_points / sample_games))
    cuts = quantiles(draws, n=200, method="inclusive")
    print(json.dumps({"games": games, "opening_families": len(clusters),
                      "ptnml": [ptnml[i] for i in range(5)], "elo": round(elo(points / games), 2),
                      "opening_cluster_ci95": [round(cuts[4], 2), round(cuts[194], 2)]}, indent=2))


if __name__ == "__main__":
    main()
