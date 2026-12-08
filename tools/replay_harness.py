"""Deterministic replay harness (A1, Codex step 1 / R2 lane). Replays the exact bot on recorded positions (full
history) under several ARMS and records, per arm: the returned move, LAST_INFO, the diagnostic counters, every
completed root iteration and the interrupted one. Every arm starts from the SAME table state: cold (empty TT /
history / killers) or warm (the game's previous own moves replayed once with the default settings, then snapshotted
and restored before each arm), so no arm is advantaged by another arm's search.

Positions (JSONL, one per line): {"id": ..., "start_fen": ..., "moves": [uci, ...]} (the position after the moves).
Arms (JSON list): [{"name": "r1", "clock": 0.25, "nodes": 12600, "options": {}, "tables": "cold"}, ...]. Each arm MUST
name its policy clock (0.25 or 0.5): it selects the clock-specific policy (R2_PARAMS overlay, verifier gate) while the
node cap stops the search (Codex review 9 Dec).
Usage: python tools/replay_harness.py positions.jsonl arms.json out.jsonl [--bot diag/bot.py] [--warm-moves 4]"""
import argparse, copy, importlib.util, json, chess
ap = argparse.ArgumentParser()
ap.add_argument("positions"); ap.add_argument("arms"); ap.add_argument("out")
ap.add_argument("--bot", default="diag/bot.py"); ap.add_argument("--warm-moves", type=int, default=4)
ap.add_argument("--warm-nodes", type=int, default=12600)
a = ap.parse_args()
spec = importlib.util.spec_from_file_location("rbot", a.bot); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
DEFAULTS = {}
def uci(x):
    if x is None or x == 0: return None
    if isinstance(x, int): return B._c_move(x).uci()
    return x.uci() if hasattr(x, "uci") else str(x)
def cold():
    B.TT[:] = [None] * len(B.TT)
    for side in B.HISTORY:
        for row in side: row[:] = [0] * len(row)
    for k in B.KILLERS: k[:] = [0] * len(k)
def snapshot():
    return (list(B.TT), copy.deepcopy(B.HISTORY), copy.deepcopy(B.KILLERS), B.GEN)
def restore(snap):
    B.TT[:] = snap[0]; B.HISTORY[:] = copy.deepcopy(snap[1]); B.KILLERS[:] = copy.deepcopy(snap[2]); B.GEN = snap[3]
def apply(opts):
    for k, v in opts.items():
        if k not in DEFAULTS: DEFAULTS[k] = getattr(B, k)
        setattr(B, k, v)
    if hasattr(B, "on_options_changed"): B.on_options_changed()
def reset_opts():
    for k, v in DEFAULTS.items(): setattr(B, k, v)
    if hasattr(B, "on_options_changed"): B.on_options_changed()
def run(board, nodes, clock):
    B.NODE_LIMIT = nodes
    B.DIAG_STATS[:] = [0] * len(B.DIAG_STATS); B.DIAG_ROOT.clear(); B.DIAG_NOW.clear()
    if hasattr(B, "VERIFY_STATS"): B.VERIFY_STATS[:] = [0] * len(B.VERIFY_STATS)     # R2-1 telemetry per arm
    B.POLICY_CLOCK = clock                    # Codex fix: the arm's clock selects the policy (R2 overlay, verifier); the
    m = B.get_move(board.copy(), 600.0)       # node cap stays the independent stopping condition (deterministic)
    B.POLICY_CLOCK = None
    its = [dict(depth=r["depth"], leader=uci(r["leader"]), score=r["score"], runner=uci(r["runner"]), runner_score=r["runner_score"],
                runner_bound=r["runner_bound"], reply=uci(r["reply"]), retries=r["retries"], nodes=r["nodes"],
                moves=[(uci(x[0]), x[1], x[2], x[3]) for x in r["moves"]]) for r in B.DIAG_ROOT]
    now = B.DIAG_NOW
    intr = dict(depth=now.get("depth"), searching=uci(now.get("searching")), completed=len(now.get("moves", []))) if now.get("depth") else None
    return dict(move=m.uci(), score=B.LAST_INFO.get("score"), depth=B.LAST_INFO.get("depth"), nodes=B.LAST_INFO.get("nodes"),
                stats=dict(zip(B.DIAG_NAMES, B.DIAG_STATS)), iterations=its, interrupted=intr,
                verify=list(getattr(B, "VERIFY_STATS", [])), verify_info=B.LAST_INFO.get("verify"),
                clock=clock, overlay=getattr(B, "_R2_BASE", [None])[0] is not None,
                verify_eligible=bool(getattr(B, "_VERIFY", [False])[0]),
                verify_nodes=(B.VERIFY_STATS[8] if hasattr(B, "VERIFY_STATS") and len(B.VERIFY_STATS) > 8 else 0),
                actual_nodes=B.NODES)
arms = json.load(open(a.arms)); n = 0
with open(a.out, "w") as out:
    for line in open(a.positions):
        if not line.strip(): continue
        pos = json.loads(line)
        start = chess.Board(pos["start_fen"], chess960=True)
        mv = [chess.Move.from_uci(u) for u in pos["moves"]]
        board = start.copy()
        for x in mv: board.push(x)
        warm = None
        if any(arm.get("tables") == "warm" for arm in arms):        # one shared warm prefix for every warm arm
            wclocks = {arm["clock"] for arm in arms if arm.get("tables") == "warm"}
            if len(wclocks) != 1:
                raise SystemExit("warm arms must share one clock (the shared warm prefix is played under it)")
            wclock = wclocks.pop()
            cold(); reset_opts(); prefix = start.copy(); own = 0
            for i, x in enumerate(mv):
                if prefix.turn == board.turn and i >= len(mv) - 2 * a.warm_moves:
                    run(prefix, a.warm_nodes, wclock); own += 1
                prefix.push(x)
            warm = snapshot()
        for arm in arms:
            reset_opts()
            if arm.get("tables") == "warm": restore(warm)
            else: cold()
            apply(arm.get("options", {}))
            if arm.get("clock") not in (0.25, 0.5):
                raise SystemExit(f"arm {arm.get('name')}: give an explicit policy clock, 0.25 or 0.5 (Codex)")
            res = run(board, arm["nodes"], arm["clock"])
            out.write(json.dumps(dict(id=pos.get("id"), arm=arm["name"], **res)) + "\n"); n += 1
        reset_opts()
print(f"wrote {n} arm results to {a.out}")
