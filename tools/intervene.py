"""Offline intervention study for one reviewed decision (Codex review 9 Dec, item 3).

  python tools/intervene.py runs/analysis/flips-fix/steps2.json --index 0 --bot runs/ishan/bot_1130e73.py \
      --out runs/analysis/flips-fix/intervene-0.json

For each candidate (the game move and Stockfish's move) the root is FORCED to that candidate, then the tool walks
Stockfish's own continuation (its principal variation at --nodes, from the steps file or recomputed). At every step:
- Stockfish's score of the position (root-unrestricted, --nodes), from OUR side;
- our search, cold tables, at --our-nodes under the game's policy clock, twice: FREE (its own choice) and FORCED to
  Stockfish's next move (root restricted to it, i.e. Stockfish's reply searched first and only). FREE above FORCED
  from the mover's side means our search prefers a different move there; equal means it sees Stockfish's move;
- our static evaluation, split into term families (tools/eval_bias.contributions, exact to the centipawn).
The first step where our FORCED score and Stockfish's score part by more than --gap is where the line's value
changes for us; the family deltas at that step say which evaluation terms carry the difference.
Diagnostic only: it never changes the bot.
"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import chess
import chess.engine

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_bias as eb          # noqa: E402
import features as F            # noqa: E402

SF = "/Users/rishik/bc/YSL-TWIZZY-IITB-CHESSBOT-EDITION/tools/bin/stockfish"


def load_bot(path):
    spec = importlib.util.spec_from_file_location("bot_intervene", path)
    bot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bot)
    return bot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("steps")
    ap.add_argument("--index", type=int, action="append", required=True)
    ap.add_argument("--bot", default="my_bot/bot.py")
    ap.add_argument("--stockfish", default=SF)
    ap.add_argument("--nodes", type=int, default=100_000)
    ap.add_argument("--our-nodes", type=int, default=29_800)
    ap.add_argument("--plies", type=int, default=6)
    ap.add_argument("--gap", type=int, default=100)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    decisions = json.load(open(args.steps))
    bot = load_bot(args.bot)
    threats = F.threat_parameters(bot)
    weights = bot.W if hasattr(bot, "W") else F.W
    engine = chess.engine.SimpleEngine.popen_uci(args.stockfish)
    engine.configure({"Threads": 1, "Hash": 64})

    orig_iterate = bot._iterate
    only = []
    got = {}

    def iterate(board, root_moves, result, max_depth):
        if only:
            keep = [m for m in root_moves if (bot._c_move(m).uci() if isinstance(m, int) else m.uci()) == only[0]]
            root_moves[:] = keep or root_moves
        try:
            return orig_iterate(board, root_moves, result, max_depth)
        finally:
            got.clear()
            got.update(result)

    bot._iterate = iterate

    def ours(board, clock, forced=None):
        only[:] = [forced] if forced else []
        bot.NODE_LIMIT = args.our_nodes
        if hasattr(bot, "POLICY_CLOCK"):
            bot.POLICY_CLOCK = clock
        bot.TT[:] = [None] * len(bot.TT)
        for side in bot.HISTORY:
            for row in side:
                row[:] = [0] * len(row)
        move = bot.get_move(board.copy(), 60.0)
        only.clear()
        return {"move": move.uci(), "score": got.get("score"), "depth": got.get("depth")}

    def sf(board, pov, root=None):
        info = engine.analyse(board, chess.engine.Limit(nodes=args.nodes), root_moves=root)
        return info["score"].pov(pov).score(mate_score=10000), [m.uci() for m in info.get("pv", [])[:args.plies]]

    def families(board, pov):
        res = eb.contributions(board, weights, F.SECTIONS, threats)
        if res is None:
            return {"drawish_scale_zero": True}
        vals, _ = res
        s = 1 if board.turn == pov else -1      # contributions are from the side to move: report OUR side
        return {k: round(float(v) * s) for k, v in zip(eb.FAMILIES, vals) if round(float(v))}

    report = []
    for idx in args.index:
        d = decisions[idx]
        root = chess.Board(d["fen"], chess960=True)
        pov = root.turn
        clock = float(d.get("clock") or 0.25)
        cands = {}
        for name, mv in (("played", d["played"]), ("best", d["best"])):
            sfs, pv = sf(root, pov, [chess.Move.from_uci(mv)])
            line = pv if pv and pv[0] == mv else [mv]
            board = root.copy()
            steps = []
            prev_fam = None
            for k, u in enumerate(line):
                board.push_uci(u)
                if board.is_game_over():
                    steps.append({"ply": k + 1, "move": u, "terminal": board.result()})
                    break
                mover_is_us = board.turn == pov
                sign = 1 if mover_is_us else -1
                s_sf, s_pv = sf(board, pov)
                nxt = line[k + 1] if k + 1 < len(line) else (s_pv[0] if s_pv else None)
                free = ours(board, clock)
                forced = ours(board, clock, nxt) if nxt else None
                fam = families(board, pov)
                row = {"ply": k + 1, "move": u, "to_move": "us" if mover_is_us else "them", "sf": s_sf, "sf_pv": s_pv,
                       "our_free": {**free, "score_us": None if free["score"] is None else sign * free["score"]},
                       "our_forced": None if forced is None else
                       {**forced, "reply": nxt, "score_us": None if forced["score"] is None else sign * forced["score"]},
                       "static_us": bot.evaluate(board) * sign, "families_us": fam}
                if prev_fam is not None and "drawish_scale_zero" not in fam and "drawish_scale_zero" not in prev_fam:
                    row["family_delta"] = {f: fam.get(f, 0) - prev_fam.get(f, 0) for f in set(fam) | set(prev_fam)
                                           if fam.get(f, 0) != prev_fam.get(f, 0)}
                prev_fam = fam
                steps.append(row)
            div = next((r["ply"] for r in steps if r.get("our_forced") and r["our_forced"]["score_us"] is not None
                        and abs(r["our_forced"]["score_us"] - r["sf"]) > args.gap), None)
            cands[name] = {"move": mv, "sf_root": sfs, "line": line, "steps": steps, "first_divergence_ply": div}
            print(f"[{idx}] {name} {mv}: SF {sfs}  line {' '.join(line)}  first divergence at ply {div}", flush=True)
            for r in steps:
                if "terminal" in r:
                    print(f"   {r['ply']} {r['move']} terminal {r['terminal']}")
                    continue
                fo = r["our_forced"] or {}
                print(f"   {r['ply']} {r['move']:6} {r['to_move']:4} SF {r['sf']:6}  ours free {r['our_free']['score_us']} "
                      f"({r['our_free']['move']} d{r['our_free']['depth']})  forced {fo.get('score_us')} ({fo.get('reply')})"
                      f"  static {r['static_us']}  delta {r.get('family_delta', {})}", flush=True)
        report.append({"index": idx, "game_id": d["game_id"], "ply": d["ply"], "fen": d["fen"], "clock": clock,
                       "class": d.get("class"), "candidates": cands})
    engine.quit()
    Path(args.out).write_text(json.dumps(report, indent=1))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    sys.exit(main())
