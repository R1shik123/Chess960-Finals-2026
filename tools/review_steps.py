"""Codex game-review protocol, steps 2-4, on an analysis folder written by tools/analyze_games.py.

  python tools/review_steps.py runs/analysis/review-025 --pgn-glob 'runs/farm/review-sf2100-025/*/pgn-*/*.pgn' \
      --top 10 --out runs/analysis/review-025/steps.json

For each game: the FIRST consequential decision = the earliest of our moves with cp loss >= 150 (scan metric; a move
that is Stockfish's own best costs 0). The top --top games by that move's win-chance loss get:
- step 2: Stockfish, root restricted to our move and to its preferred move, --nodes each (100k), fresh process and
  hash per candidate, scores from our side, short continuations kept; "unstable" when the gap is under 50 cp;
- step 4: our release bot replayed from that position with its full history, cold tables, at 12,600 and 29,800 nodes,
  under the GAME's policy clock (POLICY_CLOCK; Codex fix 1), recording the chosen move at every completed iteration;
  Each replay records THREE things separately (Codex review 9 Dec): the RETURNED move (what get_move answered), the
  LAST COMPLETED iteration (in-window root search: depth, move, score) and the INTERRUPTED attempt (the depth the
  limit cut, and the move it adopted mid-iteration, if any - _root adopts a finished move that beats every other);
- step 2b: Stockfish also scores, root-restricted, every OTHER move our replays returned or completed with (the
  "third move"), so a replay that plays neither the game move nor Stockfish's is judged too;
- a first-pass class: DEPTH (the 29.8k replay returns Stockfish's move, 12.6k does not), BOTH-FIND (both replays
  return it: the timed game missed it - inspect timing / TT history), PERSISTENT-DISAGREEMENT (neither replay returns
  it and the last completed iteration of BOTH replays still prefers the game move: not by itself proof that the
  evaluation is wrong - see tools/intervene.py), INTERRUPT (a replay's returned move differs from its last completed
  iteration), or OTHER. Diagnostic leads only: a cold-table replay can differ from the game.
"""

import argparse
import csv
import glob
import importlib.util
import json
import sys
from pathlib import Path

import chess
import chess.engine
import chess.pgn


def load_bot(path):
    spec = importlib.util.spec_from_file_location("bot_review", path)
    bot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bot)
    return bot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("analysis")
    ap.add_argument("--pgn-glob", required=True)
    ap.add_argument("--bot", default="my_bot/bot.py")
    ap.add_argument("--stockfish", default="/Users/rishik/bc/YSL-TWIZZY-IITB-CHESSBOT-EDITION/tools/bin/stockfish")
    ap.add_argument("--nodes", type=int, default=100_000)
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    adir = Path(args.analysis)
    rows = list(csv.DictReader(open(adir / "moves.csv")))
    first = {}
    for r in rows:
        if float(r.get("cp_loss") or 0) >= 150:
            g = r["game_id"]
            if g not in first or int(r["ply"]) < int(first[g]["ply"]):
                first[g] = r
    picks = sorted(first.values(), key=lambda r: -float(r["winchance_loss"]))[:args.top]

    games = {}
    for p in sorted(glob.glob(args.pgn_glob)):
        with open(p) as fh:
            k = 0
            while (g := chess.pgn.read_game(fh)) is not None:
                k += 1
                games[f"{Path(p).parent.name}/{Path(p).name}#{k}"] = g

    bot = load_bot(args.bot)
    log = []
    orig_root = bot._root

    cut = {}

    def traced_root(*a, **kw):
        res = a[5]
        before = res.get("move")
        try:
            out = orig_root(*a, **kw)
        except BaseException:
            after = res.get("move")
            cut.update(depth=a[2], window=[a[3], a[4]],
                       adopted=None if after is None or after == before or res.get("depth") == a[2] else uci(after))
            raise
        log.append((a[2], out[1], out[0], a[3] < out[0] < a[4]))
        return out

    def uci(mv):
        return bot._c_move(mv).uci() if isinstance(mv, int) else mv.uci()

    bot._root = traced_root

    def replay(board, nodes, clock):
        log.clear()
        cut.clear()
        bot.NODE_LIMIT = nodes
        if hasattr(bot, "POLICY_CLOCK"):
            bot.POLICY_CLOCK = clock               # Codex fix 1: the game's clock selects the policy, not the 60 s limit
        bot.TT[:] = [None] * len(bot.TT)
        for side in bot.HISTORY:
            for row in side:
                row[:] = [0] * len(row)
        move = bot.get_move(board.copy(), 60.0)
        per = {}
        for d, mv, sc, inwin in log:
            if mv is not None and inwin:
                per[d] = (uci(mv), sc)
        its = [(d, mv, sc) for d, (mv, sc) in sorted(per.items())]
        return {"returned": move.uci(), "last_completed": list(its[-1]) if its else None,
                "interrupted": dict(cut) or None, "iterations": its}

    def sf_root(board, pov, move):
        with chess.engine.SimpleEngine.popen_uci(args.stockfish) as e:
            e.configure({"Threads": 1, "Hash": 64})
            info = e.analyse(board, chess.engine.Limit(nodes=args.nodes), root_moves=[move])
            return info["score"].pov(pov).score(mate_score=10000), [m.uci() for m in info.get("pv", [])[:6]]

    out = []
    for r in picks:
        g = games.get(r["game_id"])
        if g is None:
            continue
        board = g.board()
        target = int(r["ply"])
        for i, mv in enumerate(g.mainline_moves()):
            if board.ply() == target:
                break
            board.push(mv)
        ours = board.turn
        played = chess.Move.from_uci(r["played_uci"])
        best = chess.Move.from_uci(r["best_uci"]) if r.get("best_uci") else None
        sp, lp = sf_root(board, ours, played)
        sb, lb = sf_root(board, ours, best) if best else (None, [])
        clock = float(r["clock"]) if r.get("clock") not in (None, "") else 0.25
        r12 = replay(board, 12_600, clock)
        r30 = replay(board, 29_800, clock)
        m12, m30 = r12["returned"], r30["returned"]
        bu = best.uci() if best else ""
        lc = [x["last_completed"][1] if x["last_completed"] else None for x in (r12, r30)]
        third = {}
        for mv in dict.fromkeys([m12, m30] + lc):
            if mv and mv not in (played.uci(), bu):
                third[mv] = list(sf_root(board, ours, chess.Move.from_uci(mv)))
        cls = ("BOTH-FIND" if m12 == bu and m30 == bu else "DEPTH" if m30 == bu else
               "INTERRUPT" if any(x["last_completed"] and x["returned"] != x["last_completed"][1] for x in (r12, r30)) else
               "PERSISTENT-DISAGREEMENT" if lc[0] == lc[1] == played.uci() else "OTHER")
        out.append({"game_id": r["game_id"], "clock": r["clock"], "ply": target, "fen": board.fen(),
                    "opponent": r.get("opponent"), "played": played.uci(), "best": bu,
                    "scan_cp": [r["cp_before"], r["cp_after"]], "winchance_loss": float(r["winchance_loss"]),
                    "sf_root": {"played": [sp, lp], "best": [sb, lb], "unstable": sb is not None and abs(sb - sp) < 50,
                                "third": third},
                    "replay_12600": r12, "replay_29800": r30, "class": cls})
        print(f"{r['game_id']} ply {target}: played {played.uci()} ({sp}) vs {bu} ({sb}); 12.6k {m12} (done {lc[0]}),"
              f" 29.8k {m30} (done {lc[1]}, cut d{(r30['interrupted'] or {}).get('depth')}) third {third and {k: v[0] for k, v in third.items()}}"
              f" -> {cls}", flush=True)
    Path(args.out).write_text(json.dumps(out, indent=1))
    print(f"wrote {args.out}: {len(out)} decisions; classes " +
          ", ".join(f"{c} {sum(o['class'] == c for o in out)}" for c in ("DEPTH", "BOTH-FIND", "PERSISTENT-DISAGREEMENT", "INTERRUPT", "OTHER")))


if __name__ == "__main__":
    sys.exit(main())
