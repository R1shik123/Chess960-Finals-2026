"""Compare the source with the exact release at both arena policies."""
import argparse
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import chess


KIT = Path(__file__).resolve().parents[2]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def positions(limit):
    books = KIT / "tools" / "books"
    fens = []
    for filename in ("chess960_ply68.epd", "conversion_audit.epd"):
        fens.extend(" ".join(line.split()[:4]) + " 0 1"
                    for line in (books / filename).read_text().splitlines() if line.strip())
    fens.extend(json.loads(line)["fen"] for line in (books / "oracle.jsonl").read_text().splitlines())
    random.Random(4).shuffle(fens)
    return fens[:limit]


def decision(module, fen, policy, nodes):
    module.TT[:] = [None] * len(module.TT)
    for side in module.HISTORY:
        for row in side:
            row[:] = [0] * len(row)
    module.POLICY_CLOCK = policy
    module.NODE_LIMIT = nodes
    move = module.get_move(chess.Board(fen, chess960=True), 600.0)
    if module.LAST_INFO.get("error") or module.LAST_INFO.get("fallback"):
        raise RuntimeError(f"search fallback at {policy} on {fen}: {module.LAST_INFO}")
    return move.uci(), module.LAST_INFO.get("score"), module.LAST_INFO.get("nodes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, default=KIT / "my_bot" / "bot.py")
    parser.add_argument("--release", type=Path, help="use the already built, gated artifact")
    parser.add_argument("--n", type=int, default=150)
    parser.add_argument("--nodes", type=int, default=3000)
    args = parser.parse_args()
    source = args.source.resolve()
    fens = positions(args.n)
    with tempfile.TemporaryDirectory(prefix="ysl-release-equiv-") as tmp:
        release = args.release or Path(tmp) / "bot.py"
        if args.release is None:
            python = shutil.which("python3.11") or sys.executable
            cmd = [python, "tools/release_build.py", "--src", str(source), "--out", str(release)]
            if allowance := os.environ.get("ALLOW_PAST_LIMIT_MS"):
                cmd.extend(["--allow-past-limit-ms", allowance])
            build = subprocess.run(cmd, cwd=KIT, capture_output=True, text=True)
            if build.returncode:
                print((build.stdout + build.stderr)[-1500:])
                return 1
        readable, compact = load(source, "src"), load(release.resolve(), "rel")
        if not all(hasattr(module, "POLICY_CLOCK") for module in (readable, compact)):
            raise SystemExit("FAIL: source and release must expose the policy clock")
        mismatches = 0
        for policy in (0.25, 0.5):
            before = mismatches
            for fen in fens:
                left = decision(readable, fen, policy, args.nodes)
                right = decision(compact, fen, policy, args.nodes)
                if left != right:
                    mismatches += 1
                    if mismatches <= 3:
                        print("MISMATCH", policy, fen, left, right)
            print(f"{policy} s policy: {len(fens)} positions, {mismatches - before} mismatches")
        print("PASS" if not mismatches else "FAIL")
        return int(bool(mismatches))


if __name__ == "__main__":
    sys.exit(main())
