"""Quiet-SEE audit (Codex plan, 9 Dec): which quiet moves WOULD a SEE filter discard, and what were they worth?

  python tools/see_audit.py --pgn-glob 'runs/farm/buildA3-025/*/pgn-*/*.pgn' --clock 0.25 --positions 300 \
      --margins 0,50,100 --out runs/see_audit-025.json

Builds an audit copy of the bot (text patch of _c_negamax; my_bot/bot.py is untouched). In that copy, every quiet
move at depth 1-2 in a non-PV node, not in check, after the first move searched (the pruning-eligible set) gets its
Core SEE computed (timed); a move whose SEE < -margin x depth for the smallest --margins value is FLAGGED and then
SEARCHED NORMALLY, so the search itself is unchanged. For each flagged move it records: depth, SEE, subtree nodes,
whether it raised alpha, caused a beta cutoff, was the FIRST move of its node to beat the node's original alpha
(a candidate "only defence"), whether it gives check, and whether any attacker of the destination square is pinned
(Core SEE uses geometric attackers). Positions: our moves from the given games, full history, cold tables, the
policy clock of --clock, --nodes per search. Diagnostic only.
"""

import argparse
import glob
import json
import random
import sys
import time
import types
from pathlib import Path

import chess
import chess.pgn

PATCHES = [
    ("    searched = 0\n    quiets = []\n",
     "    searched = 0\n    quiets = []\n    _up = 0\n"),
    ("            quiet = not promo and not capture\n",
     "            quiet = not promo and not capture\n"
     "            _sa = None\n"
     "            if prune_ok and searched and depth <= 2 and quiet and flag != 1:\n"
     "                SA_N[0] += 1\n"
     "                _t0 = time.perf_counter()\n"
     "                _sv = _c_see(c, m)\n"
     "                SA_N[1] += time.perf_counter() - _t0\n"
     "                _sa = [depth, _sv, NODES, alpha, beta, _up, a0]\n"),
    ("            c.unmake()\n            searched += 1\n",
     "            c.unmake()\n            searched += 1\n"
     "            if _sa is not None and _sa[1] >= -SA_MARGIN * _sa[0]:\n"
     "                SA_N[2] += 1\n"
     "                SA_N[3] += s > _sa[3]\n"
     "            elif _sa is not None:\n"
     "                _occ = c.occ[0] | c.occ[1]\n"
     "                _att = c.attackers(0, t, _occ) | c.attackers(1, t, _occ)\n"
     "                _pin = (c.pins(side, ks) | c.pins(o, eks)) & _att\n"
     "                SA_REC.append((_sa[0], _sa[1], NODES - _sa[2], s > _sa[3], s >= _sa[4], s > _sa[6] and _sa[5] == 0,"
     " bool(checks), bool(_pin),"
     " bool(1 < box[f] & 7 < 6 and m != first and m != killers[0] and m != killers[1]"
     " and _PA[side][t] & c.bb[o][1] & ~c.pins(o, eks))))\n"
     "            if s > a0:\n"
     "                _up += 1\n"),
]


def build(src):
    i = src.index("def _c_negamax(")
    j = src.index("\ndef ", i + 10)
    body = src[i:j]
    for old, new in PATCHES:
        assert body.count(old) == 1, old
        body = body.replace(old, new)
    return src[:i] + body + src[j:] + "\nSA_N = [0, 0.0, 0, 0]\nSA_REC = []\nSA_MARGIN = 0\n"


def positions(args):
    out = []
    for p in sorted(glob.glob(args.pgn_glob)):
        with open(p) as fh:
            while (g := chess.pgn.read_game(fh)) is not None:
                side = chess.WHITE if g.headers.get("White") == args.name else chess.BLACK
                board = chess.Board(g.headers.get("FEN", chess.STARTING_FEN), chess960=True)
                for mv in g.mainline_moves():
                    if board.turn == side and board.ply() >= 8:
                        out.append(board.copy())
                    board.push(mv)
    random.Random(1).shuffle(out)
    return out[:args.positions]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pgn-glob", required=True)
    ap.add_argument("--clock", type=float, required=True)
    ap.add_argument("--bot", default="my_bot/bot.py")
    ap.add_argument("--name", default="my_bot")
    ap.add_argument("--positions", type=int, default=300)
    ap.add_argument("--nodes", type=int, default=29_800)
    ap.add_argument("--margins", default="0,50,100")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    margins = sorted(int(x) for x in args.margins.split(","))
    bot = types.ModuleType("bot_see_audit")
    exec(compile(build(Path(args.bot).read_text()), "bot_see_audit", "exec"), bot.__dict__)
    bot.SA_MARGIN = margins[0]
    total_nodes = 0
    t_search = 0.0
    for b in positions(args):
        bot.NODE_LIMIT = args.nodes
        if hasattr(bot, "POLICY_CLOCK"):
            bot.POLICY_CLOCK = args.clock
        bot.TT[:] = [None] * len(bot.TT)
        for side in bot.HISTORY:
            for row in side:
                row[:] = [0] * len(row)
        t0 = time.perf_counter()
        bot.get_move(b, 60.0)
        t_search += time.perf_counter() - t0
        total_nodes += bot.LAST_INFO.get("nodes", 0) or 0
    rec = bot.SA_REC
    res = {"positions": args.positions, "nodes_per_search": args.nodes, "clock": args.clock,
           "total_nodes": total_nodes, "search_seconds": round(t_search, 1),
           "eligible_quiets": bot.SA_N[0], "see_seconds": round(bot.SA_N[1], 2),
           "unflagged_raised_alpha_rate": round(bot.SA_N[3] / max(1, bot.SA_N[2]), 4), "by_margin": {}}
    for mg in margins:
        f = [r for r in rec if r[1] < -mg * r[0]]
        n = len(f) or 1
        res["by_margin"][mg] = {
            "flagged": len(f), "flagged_share_of_eligible": round(len(f) / max(1, bot.SA_N[0]), 4),
            "subtree_nodes": sum(r[2] for r in f), "node_share": round(sum(r[2] for r in f) / max(1, total_nodes), 4),
            "raised_alpha": sum(r[3] for r in f), "cutoff": sum(r[4] for r in f),
            "first_to_beat_a0": sum(r[5] for r in f), "gives_check": sum(r[6] for r in f),
            "pinned_attacker": sum(r[7] for r in f),
            "pawn_rule": {"flagged": sum(r[8] and not r[6] for r in f), "nodes": sum(r[2] for r in f if r[8] and not r[6]),
                          "raised_alpha": sum(r[3] for r in f if r[8] and not r[6]),
                          "cutoff": sum(r[4] for r in f if r[8] and not r[6])},
            "raised_alpha_rate": round(sum(r[3] for r in f) / n, 4),
            "raised_alpha_rate_pinned": round(sum(r[3] for r in f if r[7]) / max(1, sum(r[7] for r in f)), 4),
            "raised_alpha_rate_check": round(sum(r[3] for r in f if r[6]) / max(1, sum(r[6] for r in f)), 4),
            "by_depth": {d: {"flagged": sum(r[0] == d for r in f), "raised_alpha": sum(r[3] for r in f if r[0] == d)}
                         for d in (1, 2)}}
    Path(args.out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    sys.exit(main())
