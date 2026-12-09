"""T3 (improver 78cd): our own self-play from the data-branch archive, TUNING starts only.

Games: the calib runs on origin/data (our engine on both sides: c5-x2, c5-x3, c5-x4, p12-a, p12-b; 3,040 games).
Kept: YslStart in tools/books/starts_tune.txt (2,340 games). Holdout starts and Stockfish games are never read.
The files are copied once from origin/data into runs/t3/archive (git fetch origin data first)."""
import gzip
import subprocess
from pathlib import Path

import chess.pgn

KIT = Path(__file__).resolve().parents[2]
ARCHIVE = KIT / "runs" / "t3" / "archive"
RESULT = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}


def starts(name):
    return {int(x) for x in (KIT / "tools" / "books" / name).read_text().split()}


def calib_files():
    if not ARCHIVE.exists() or not list(ARCHIVE.glob("*.pgn.gz")):
        ARCHIVE.mkdir(parents=True, exist_ok=True)
        names = subprocess.run(["git", "ls-tree", "-r", "--name-only", "origin/data"], cwd=KIT, check=True,
                               capture_output=True, text=True).stdout.split()
        for name in names:
            if name.startswith("games/calib/") and name.endswith(".pgn.gz"):
                data = subprocess.run(["git", "show", f"origin/data:{name}"], cwd=KIT, check=True, capture_output=True).stdout
                (ARCHIVE / name.replace("/", "_")).write_bytes(data)
    return sorted(ARCHIVE.glob("games_calib_*.pgn.gz"))


def tuning_games():
    """Yield (key, game, white_score) for every tuning-start calib game; key = (file stem, index in file)."""
    tune, hold = starts("starts_tune.txt"), starts("starts_holdout.txt")
    assert not tune & hold
    for path in calib_files():
        with gzip.open(path, "rt", errors="replace") as fh:
            index = 0
            while True:
                game = chess.pgn.read_game(fh)
                if game is None:
                    break
                index += 1
                start = int(game.headers.get("YslStart", "-1"))
                result = RESULT.get(game.headers.get("Result"))
                if start in hold or start not in tune or result is None:
                    continue
                yield (path.name.split("_")[-1].split(".")[0], index), game, result


def unique_tuning_games():
    """tuning_games() without exact duplicates (same start FEN, same moves: identical engines replay a pair
    exactly), keeping the first; yields (key, start index, game, white score)."""
    seen = set()
    for key, game, result in tuning_games():
        ident = (game.headers.get("FEN"), tuple(m.uci() for m in game.mainline_moves()))
        if ident in seen:
            continue
        seen.add(ident)
        yield key, int(game.headers["YslStart"]), game, result
