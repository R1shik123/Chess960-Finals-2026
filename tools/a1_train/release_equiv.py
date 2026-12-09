"""Release equivalence (A1): the compacted release must play exactly like its readable source, beyond the 8-position
bench. Builds the release with tools/release_build.py (Python 3.11 if available) from a given source, then compares
move, score and node count at fixed nodes on N positions from the books (openings, middlegames, endgames).
Usage: python tools/a1_train/release_equiv.py [source.py] [--n 150] [--nodes 3000]   -> PASS / FAIL"""
import argparse, importlib.util, json, random, shutil, subprocess, sys, chess
from pathlib import Path
KIT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser(); ap.add_argument("source", nargs="?", default=str(KIT / "my_bot/bot.py"))
ap.add_argument("--n", type=int, default=150); ap.add_argument("--nodes", type=int, default=3000)
a = ap.parse_args()
src = Path(a.source).resolve(); work = Path("/tmp/release_equiv"); work.mkdir(exist_ok=True)
py = shutil.which("python3.11") or "/root/.local/bin/python3.11"
if not Path(py).exists(): py = sys.executable
# build the release of THIS source: release_build.py builds my_bot/bot.py -> dist/bot.py, so swap the file temporarily
orig = (KIT / "my_bot/bot.py").read_bytes(); swapped = src != (KIT / "my_bot/bot.py").resolve()
try:
    if swapped: (KIT / "my_bot/bot.py").write_bytes(src.read_bytes())
    import os
    allow = os.environ.get("ALLOW_PAST_LIMIT_MS")      # an approved time push: same release-gate allowance as a1-stack.sh
    r = subprocess.run([py, "tools/release_build.py"] + (["--allow-past-limit-ms", allow] if allow else []), cwd=KIT, capture_output=True, text=True)
    if "release build OK" not in r.stdout + r.stderr:   # one retry: check_bot timing can WARN on a busy machine
        r = subprocess.run([py, "tools/release_build.py"] + (["--allow-past-limit-ms", allow] if allow else []), cwd=KIT, capture_output=True, text=True)
    if "release build OK" not in r.stdout + r.stderr: print((r.stdout + r.stderr)[-800:]); sys.exit("FAIL: release build")
    shutil.copy(KIT / "dist/bot.py", work / "release.py"); shutil.copy(src, work / "source.py")
finally:
    if swapped: (KIT / "my_bot/bot.py").write_bytes(orig)
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
S, R = load(work / "source.py", "src"), load(work / "release.py", "rel")
fens = [" ".join(l.split()[:4]) + " 0 4" for l in open(KIT / "tools/books/chess960_ply68.epd") if l.strip()]
fens += [json.loads(l)["fen"] for l in open(KIT / "tools/books/oracle.jsonl")]
fens += [" ".join(l.split()[:4]) + " 0 1" for l in open(KIT / "tools/books/conversion_audit.epd") if l.strip()]
random.Random(4).shuffle(fens); fens = fens[:a.n]; bad = 0
for f in fens:
    out = []
    for M in (S, R):
        M.TT[:] = [None] * len(M.TT)
        for side in M.HISTORY:
            for rr in side: rr[:] = [0] * len(rr)
        M.NODE_LIMIT = a.nodes; m = M.get_move(chess.Board(f, chess960=True), 600.0)
        out.append((m.uci(), M.LAST_INFO.get("score"), M.LAST_INFO.get("nodes")))
    if out[0] != out[1]:
        bad += 1
        if bad <= 3: print("MISMATCH", f, out)
print(f"{len(fens)} positions at {a.nodes} nodes: source vs release {bad} mismatches (move, score, nodes)")
print("PASS" if not bad else "FAIL"); sys.exit(1 if bad else 0)
