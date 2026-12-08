"""Codex Round 2 root records: from tools/replay_harness.py output with arms r1_/r2_ cold / warm, report how often
the 29.8k-node arm changes the 12.6k move, whether that change is better or worse by a root-restricted Stockfish
comparison (fresh process per candidate, equal nodes), and how often the runner-up's root score is exact.

  python tools/r2_root_summary.py runs/r2roots/positions.jsonl runs/r2roots/out.jsonl [--sf-nodes 100000]
"""
import argparse, json, collections, chess, chess.engine
ap = argparse.ArgumentParser()
ap.add_argument("positions"); ap.add_argument("out")
ap.add_argument("--stockfish", default="/Users/rishik/bc/YSL-TWIZZY-IITB-CHESSBOT-EDITION/tools/bin/stockfish")
ap.add_argument("--sf-nodes", type=int, default=100_000)
ap.add_argument("--save", default=None)
a = ap.parse_args()
pos = {p["id"]: p for p in map(json.loads, open(a.positions))}
res = collections.defaultdict(dict)
for r in map(json.loads, open(a.out)):
    res[r["id"]][r["arm"]] = r
def board_of(p):
    b = chess.Board(p["start_fen"], chess960=True)
    for m in p["moves"]: b.push(chess.Move.from_uci(m))
    return b
def sf(b, move):
    with chess.engine.SimpleEngine.popen_uci(a.stockfish) as e:
        e.configure({"Threads": 1, "Hash": 64})
        return e.analyse(b, chess.engine.Limit(nodes=a.sf_nodes), root_moves=[chess.Move.from_uci(move)])["score"].pov(b.turn).score(mate_score=10000)
report, rows = [], []
for tables in ("cold", "warm"):
    n = changed = better = worse = same = 0
    by_phase = collections.Counter(); ch_phase = collections.Counter()
    for pid, arms in res.items():
        r1, r2 = arms.get(f"r1_{tables}"), arms.get(f"r2_{tables}")
        if not r1 or not r2: continue
        n += 1; ph = pos[pid]["phase"]; by_phase[ph] += 1
        if r1["move"] != r2["move"]:
            changed += 1; ch_phase[ph] += 1
            b = board_of(pos[pid]); s1, s2 = sf(b, r1["move"]), sf(b, r2["move"])
            d = s2 - s1
            better += d >= 30; worse += d <= -30; same += abs(d) < 30
            rows.append({"id": pid, "tables": tables, "r1": r1["move"], "r2": r2["move"], "sf_r1": s1, "sf_r2": s2})
    report.append(f"{tables}: {n} roots; r2 changes the move on {changed} ({100*changed/max(1,n):.1f}%): better by >= 30 cp "
                  f"{better}, worse {worse}, within 30 cp {same} (Stockfish root-restricted, {a.sf_nodes} nodes each); "
                  f"by phase " + ", ".join(f"{k} {ch_phase[k]}/{by_phase[k]}" for k in by_phase))
# runner-up exactness at the last completed iteration
for arm in ("r1_cold", "r2_cold", "r1_warm", "r2_warm"):
    tot = ex = 0
    for arms in res.values():
        r = arms.get(arm)
        if r and r.get("iterations"):
            it = r["iterations"][-1]; tot += 1; ex += it.get("runner_bound") == "exact"
    report.append(f"{arm}: last completed iteration's runner-up score exact in {ex}/{tot} ({100*ex/max(1,tot):.0f}%)")
print("\n".join(report))
if a.save: json.dump({"report": report, "changes": rows}, open(a.save, "w"), indent=1)
