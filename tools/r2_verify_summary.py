"""Codex's decisive R2-1 experiment: off / triggered / random arms on the same roots (tools/replay_harness.py output).
Per arm: final returned moves that differ from off, judged by root-restricted Stockfish (100k nodes per candidate,
fresh process): improved / worsened / within 30 cp; verifier runs and nodes; completed depth lost vs off (one or more
fewer completed iterations). A switch a later iteration reversed (final move != verify_switched_to) is not counted as
a saved move. The random arm reported is the probability whose run count is closest to the triggered arm's.

  python tools/r2_verify_summary.py runs/r2roots/positions.jsonl runs/r2verify/v2_cold.jsonl [v2_warm.jsonl ...]
"""
import argparse, collections, json, chess, chess.engine
ap = argparse.ArgumentParser()
ap.add_argument("positions"); ap.add_argument("outs", nargs="+")
ap.add_argument("--stockfish", default="/Users/rishik/bc/YSL-TWIZZY-IITB-CHESSBOT-EDITION/tools/bin/stockfish")
ap.add_argument("--sf-nodes", type=int, default=100_000)
ap.add_argument("--save")
a = ap.parse_args()
pos = {p["id"]: p for p in map(json.loads, open(a.positions))}
rows = collections.defaultdict(dict)
for f in a.outs:
    for r in map(json.loads, open(f)):
        rows[r["id"]][r["arm"]] = r
cache = {}
def sf(pid, move):
    if (pid, move) not in cache:
        p = pos[pid]; b = chess.Board(p["start_fen"], chess960=True)
        for m in p["moves"]: b.push(chess.Move.from_uci(m))
        with chess.engine.SimpleEngine.popen_uci(a.stockfish) as e:
            e.configure({"Threads": 1, "Hash": 64})
            cache[(pid, move)] = e.analyse(b, chess.engine.Limit(nodes=a.sf_nodes), root_moves=[chess.Move.from_uci(move)])["score"].pov(b.turn).score(mate_score=10000)
    return cache[(pid, move)]
arms = sorted({arm for v in rows.values() for arm in v})
def depth(r): return r.get("depth") or 0
out = {}
for tables in ("cold", "warm"):
    off = f"off_{tables}"
    if not any(off in v for v in rows.values()): continue
    for arm in [x for x in arms if x.endswith("_" + tables) and x != off]:
        n = better = worse = same = runs = nodes = lost = reversed_ = 0
        for pid, v in rows.items():
            r, o = v.get(arm), v.get(off)
            if not r or not o: continue
            n += 1
            st = r.get("verify") or [0] * 9
            runs += st[4] if len(st) > 4 else 0
            nodes += st[8] if len(st) > 8 else 0
            lost += depth(r) < depth(o)
            sw = r.get("verify_switched_to")
            if sw and sw != r["move"]: reversed_ += 1
            if r["move"] != o["move"]:
                d = sf(pid, r["move"]) - sf(pid, o["move"])
                better += d >= 30; worse += d <= -30; same += abs(d) < 30
        out[arm] = dict(roots=n, improved=better, worsened=worse, within30=same, verifier_runs=runs, verifier_nodes=nodes,
                        nodes_per_move=round(nodes / max(1, n)), depth_lost=lost, switch_reversed=reversed_)
for k, v in out.items(): print(k, v)
if a.save: json.dump(out, open(a.save, "w"), indent=1)
