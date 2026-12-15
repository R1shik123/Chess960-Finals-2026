"""Play complete opening blocks from the frozen finals schedule on Linux."""
import argparse
import json
import os
from pathlib import Path
import platform
import sys

from series import ROOT, load, match, sha


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("duel", "stockfish"))
    parser.add_argument("shard", type=int)
    args = parser.parse_args()
    pinned = load("runner-matches-plan.json")
    for file, digest in pinned["hashes"].items():
        if sha(ROOT.parent / file) != digest:
            raise RuntimeError(f"File differs from pinned local series: {file}")
    jobs = pinned[args.stage][args.shard]
    if args.stage == "stockfish":
        from series import engine
        sf = engine()
        os.environ["STOCKFISH_PATH"] = str(sf)
        import chess.engine
        with chess.engine.SimpleEngine.popen_uci(str(sf)) as opponent:
            assert opponent.id["name"] == "Stockfish 17.1"
        digest = sha(sf)
    else:
        digest = None
    os.environ["PYTHONUNBUFFERED"] = "1"
    out = Path("runner-match-results")
    out.mkdir(exist_ok=True)
    for job in jobs:
        assert job["time"] == 1.0 and job["variant"] == "standard"
        print("Starting game", job["game"], flush=True)
        sources = {side+"_path": str(ROOT/(job[side]+".py")) for side in ("a","b")}
        result = match.play_one(dict(job, **sources))
        if result["plies"] == 0 and result["error"]:
            raise RuntimeError(result["error"])
        result["host"] = {
            "platform": platform.platform(), "run": os.environ["GITHUB_RUN_ID"],
            "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
            "revision": os.environ["GITHUB_SHA"], "python": sys.version.split()[0],
            "stockfish_sha256": digest, "stage": args.stage, "shard": args.shard,
        }
        (out / f"game-{job['game']:03}.json").write_text(json.dumps(result, indent=1))
        print("Completed", job["game"], result["reason"], flush=True)


if __name__ == "__main__":
    main()
