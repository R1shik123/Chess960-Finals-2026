"""Summarize completed farm matches from the exact games in their artifacts."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
from math import ceil
from pathlib import Path
import re
from statistics import mean, median, stdev

import chess.pgn

from _common import KIT

MOVE_TIME = re.compile(r"(?:^|\s)(\d+(?:\.\d+)?)s(?=[,\s]|$)")


@dataclass
class Match:
    wdl: tuple
    times: tuple
    openings: dict

    @property
    def games(self):
        return sum(self.wdl)

    @property
    def score(self):
        wins, draws, _ = self.wdl
        return (wins + draws / 2) / self.games


def read_match(directory, hero, expected_games):
    wdl = [0, 0, 0]
    times = ([], [])
    openings = defaultdict(lambda: ([], []))
    for path in sorted(directory.glob("*/pgn-*/**/*.pgn")):
        with path.open(encoding="utf-8-sig") as pgn:
            while game := chess.pgn.read_game(pgn):
                termination = game.headers.get('Termination', '').lower()
                capped_draw = (termination == 'adjudication' and game.headers['Result'] == '1/2-1/2'
                               and game.headers.get('PlyCount') == '200')
                if game.errors or (termination != 'normal' and not capped_draw):
                    raise ValueError(f"Invalid or abnormal game in {path}")
                players = (game.headers["White"], game.headers["Black"])
                if players.count(hero) != 1:
                    raise ValueError(f"Expected exactly one {hero!r} in {path}: {players}")
                color = players.index(hero)
                result = game.headers["Result"]
                if result == "1/2-1/2":
                    outcome = 1
                else:
                    winner = {"1-0": 0, "0-1": 1}[result]
                    outcome = 0 if winner == color else 2
                wdl[outcome] += 1
                board = game.board()
                openings[board.fen(shredder=True)][color].append(1 - outcome / 2)
                player = 0 if board.turn else 1
                for node in game.mainline():
                    match = MOVE_TIME.search(node.comment)
                    if match:
                        times[int(player != color)].append(float(match[1]) * 1000)
                    player ^= 1
    if sum(wdl) != expected_games or not all(times):
        raise ValueError(f"Expected {expected_games} games with move times in {directory}, found {sum(wdl)}")
    return Match(tuple(wdl), times, dict(openings))


def paired_difference(candidate, baseline):
    if candidate.openings.keys() != baseline.openings.keys():
        raise ValueError("Candidate and baseline used different opening positions")
    differences = []
    for fen, scores in candidate.openings.items():
        reference = baseline.openings[fen]
        if len(scores[0]) != len(scores[1]) or list(map(len, scores)) != list(map(len, reference)):
            raise ValueError("Candidate and baseline lack matching color pairs")
        differences.append(mean(scores[0] + scores[1]) - mean(reference[0] + reference[1]))
    return mean(differences), stdev(differences) / len(differences) ** 0.5


def farm_match(name, hero, games):
    state = json.loads((KIT / "runs" / f"farm-{name}.json").read_text(encoding="utf-8"))
    if state["actions"].get("running") or any(w["timeouts"] for w in state["workers"].values()):
        raise ValueError(f"{name} has unfinished games or time losses")
    match = read_match(KIT / "runs" / "farm" / name, hero, games)
    w, loss, draw = state["wdl"]
    if match.wdl != (w, draw, loss):
        raise ValueError(f"{name} PGN results disagree with the farm totals")
    return match


def move_times(values):
    values.sort()
    return f"{median(values):.0f} / {values[ceil(len(values) * 0.95) - 1]:.0f} / {values[-1]:.0f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--hero", default="my_bot")
    parser.add_argument("--games", type=int, default=400)
    args = parser.parse_args()
    print("| Run | W / D / L | Win | Score | Bot ms (median / p95 / max) | Opponent ms |")
    print("|---|---:|---:|---:|---:|---:|")
    for name in args.names:
        match = farm_match(name, args.hero, args.games)
        counts = " / ".join(map(str, match.wdl))
        print(f"| {name} | {counts} | {match.wdl[0] / match.games:.1%} | {match.score:.1%} "
              f"| {move_times(match.times[0])} | {move_times(match.times[1])} |")


if __name__ == "__main__":
    main()
