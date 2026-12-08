"""Candidate-pair pilot (Codex plan, 9 Dec): collect positions where the bot's own choice is unsettled, price each
candidate move with Stockfish, and say whether search or static evaluation is implicated.

  python tools/candidate_pairs.py --pgn-glob 'runs/farm/buildA3-025/*/pgn-*/*.pgn' --clock 0.25 \
      --out runs/pairs/pilot-025.jsonl --max-positions 300 --workers 4

Step 1 (collect): every move the bot (--name) played, from its game history (repetitions kept), is replayed cold
  at 12,600 and 29,800 nodes under the game's policy clock. A position is KEPT when the two replays return
  different moves ("budget" pair) or the 29.8k replay's last two completed iterations disagree ("iteration" pair);
  --control 1-in-N of the remaining positions (both agree) are kept as a random control. Wins, draws and losses alike.
Step 2 (price): every distinct candidate (game move, both returned moves, both last-iteration moves) is scored by
  Stockfish with the root restricted to it, equal --nodes, fresh hash per candidate, from the mover's side. Pairs
  closer than --close cp are re-priced at 4x nodes; mate transitions are flagged, never mixed with cp.
Step 3 (implicate): for a disagreement where the 29.8k move is worse by Stockfish, our search is re-run after the
  29.8k move FORCED to Stockfish's refutation (root restricted to it) at 29.8k nodes. If that score drops below
  our own score for Stockfish's preferred candidate, the reply-first search recovers the ranking -> "search";
  otherwise -> "eval" (candidate for fitting when the position is quiet: no capture, check or promotion in the
  candidate or the refutation).
Output: one JSON line per kept position (fen, start fen + moves for the full history, game id, Chess960 start,
ply, result, candidates with Stockfish scores, our replays, class). Diagnostic only.
"""

import argparse
import glob
import importlib.util
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

import chess
import chess.engine
import chess.pgn

SF = "/Users/rishik/bc/YSL-TWIZZY-IITB-CHESSBOT-EDITION/tools/bin/stockfish"
A = None
BOT = ENG = None


def load_bot(path):
    spec = importlib.util.spec_from_file_location("bot_pairs", path)
    bot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bot)
    return bot


def init(args):
    global A, BOT, ENG, LOG, ONLY, GOT
    A = args
    BOT = load_bot(args.bot)
    ENG = chess.engine.SimpleEngine.popen_uci(args.stockfish)
    ENG.configure({"Threads": 1, "Hash": 64})
    LOG, ONLY, GOT = [], [], {}
    orig_root, orig_iter = BOT._root, BOT._iterate

    def root(*a, **kw):
        out = orig_root(*a, **kw)
        LOG.append((a[2], out[1], out[0], a[3] < out[0] < a[4]))
        return out

    def iterate(board, root_moves, result, max_depth):
        if ONLY:
            keep = [m for m in root_moves if uci(m) == ONLY[0]]
            root_moves[:] = keep or root_moves
        try:
            return orig_iter(board, root_moves, result, max_depth)
        finally:
            GOT.clear()
            GOT.update(result)

    BOT._root, BOT._iterate = root, iterate


def uci(m):
    return BOT._c_move(m).uci() if isinstance(m, int) else m.uci()


def ours(board, nodes, forced=None):
    LOG.clear()
    ONLY[:] = [forced] if forced else []
    BOT.NODE_LIMIT = nodes
    if hasattr(BOT, "POLICY_CLOCK"):
        BOT.POLICY_CLOCK = A.clock
    BOT.TT[:] = [None] * len(BOT.TT)
    for side in BOT.HISTORY:
        for row in side:
            row[:] = [0] * len(row)
    mv = BOT.get_move(board.copy(), 60.0)
    ONLY.clear()
    per = {}
    for d, m, sc, inwin in LOG:
        if m is not None and inwin:
            per[d] = (uci(m), sc)
    its = [(d, *per[d]) for d in sorted(per)]
    return {"returned": mv.uci(), "score": GOT.get("score"), "depth": GOT.get("depth"), "last2": its[-2:]}


def price(board, mv, nodes):
    info = ENG.analyse(board, chess.engine.Limit(nodes=nodes), root_moves=[chess.Move.from_uci(mv)], game=object())
    s = info["score"].pov(board.turn)
    pv = [m.uci() for m in info.get("pv", [])[:4]]
    return {"cp": s.score(mate_score=100000), "mate": s.mate(), "pv": pv}


def quiet(board, mv, reply):
    b = board.copy()
    m = chess.Move.from_uci(mv)
    if b.is_capture(m) or m.promotion or b.gives_check(m):
        return False
    b.push(m)
    if reply:
        r = chess.Move.from_uci(reply)
        if r in b.legal_moves and (b.is_capture(r) or r.promotion or b.gives_check(r)):
            return False
    return True


def work(item):
    gid, start, idx, result, fen0, moves, ply, played = item
    board = chess.Board(fen0, chess960=True)
    for u in moves:
        board.push_uci(u)
    r12 = ours(board, 12_600)
    r30 = ours(board, 29_800)
    l2 = [x[1] for x in r30["last2"]]
    kind = ("budget" if r12["returned"] != r30["returned"] else
            "iteration" if len(l2) == 2 and l2[0] != l2[1] else None)
    rng = random.Random(f"{gid}:{ply}")
    if kind is None:
        if rng.randrange(A.control) != 0:
            return None
        kind = "control"
    cands = list(dict.fromkeys([played, r12["returned"], r30["returned"], *l2]))
    priced = {m: price(board, m, A.nodes) for m in cands}
    finite = [m for m in cands if priced[m]["mate"] is None]
    if len(finite) >= 2:
        hi = sorted(priced[m]["cp"] for m in finite)
        if hi[-1] - hi[-2] < A.close:
            for m in finite:
                priced[m] = {**price(board, m, A.nodes * 4), "repriced": True}
    best = max(cands, key=lambda m: priced[m]["cp"])
    ours_mv = r30["returned"]
    row = {"game_id": gid, "start": start, "ply": ply, "game_result": result, "clock": A.clock, "fen": board.fen(),
           "start_fen": fen0, "moves": moves, "kind": kind, "played": played, "r12": r12, "r30": r30,
           "candidates": priced, "sf_best": best, "loss_cp": priced[best]["cp"] - priced[ours_mv]["cp"],
           "mate_transition": any(priced[m]["mate"] is not None for m in cands) and
           not all(priced[m]["mate"] is not None for m in cands)}
    if kind != "control" and best != ours_mv and row["loss_cp"] >= A.min_loss:
        refute = (priced[ours_mv]["pv"][1:2] or [None])[0]
        b2 = board.copy()
        b2.push_uci(ours_mv)
        if refute and not b2.is_game_over():
            forced = ours(b2, 29_800, refute)
            b3 = board.copy()
            b3.push_uci(best)
            other = ours(b3, 29_800) if not b3.is_game_over() else None
            f_us = None if forced["score"] is None else -forced["score"]
            o_us = None if other is None or other["score"] is None else -other["score"]
            row["implicate"] = {"refutation": refute, "ours_forced": f_us, "ours_other": o_us,
                                "class": "search" if f_us is not None and o_us is not None and f_us < o_us else "eval",
                                "quiet": quiet(board, ours_mv, refute) and quiet(board, best, None)}
    return row


def items(args):
    out = []
    for p in sorted(glob.glob(args.pgn_glob)):
        with open(p) as fh:
            k = 0
            while (g := chess.pgn.read_game(fh)) is not None:
                k += 1
                side = chess.WHITE if g.headers.get("White") == args.name else chess.BLACK \
                    if g.headers.get("Black") == args.name else None
                if side is None:
                    continue
                fen0 = g.headers.get("FEN", chess.STARTING_FEN)
                gid = f"{Path(p).parent.name}/{Path(p).name}#{k}"
                board = chess.Board(fen0, chess960=True)
                moves = []
                for mv in g.mainline_moves():
                    if board.turn == side and board.ply() >= args.skip:
                        out.append((gid, fen0, k, g.headers.get("Result"), fen0, list(moves), board.ply(), mv.uci()))
                    moves.append(mv.uci())
                    board.push(mv)
    random.Random(args.seed).shuffle(out)
    return out[:args.max_positions]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pgn-glob", required=True)
    ap.add_argument("--clock", type=float, required=True)
    ap.add_argument("--bot", default="my_bot/bot.py")
    ap.add_argument("--name", default="my_bot")
    ap.add_argument("--stockfish", default=SF)
    ap.add_argument("--nodes", type=int, default=100_000)
    ap.add_argument("--close", type=int, default=30)
    ap.add_argument("--min-loss", type=int, default=50)
    ap.add_argument("--control", type=int, default=10)
    ap.add_argument("--skip", type=int, default=8)
    ap.add_argument("--max-positions", type=int, default=300)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    todo = items(args)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    kept = 0
    with Pool(args.workers, initializer=init, initargs=(args,)) as pool, open(args.out, "w") as fh:
        for i, row in enumerate(pool.imap_unordered(work, todo), 1):
            if row:
                kept += 1
                fh.write(json.dumps(row) + "\n")
                fh.flush()
            if i % 25 == 0:
                print(f"{i}/{len(todo)} scanned, {kept} kept", flush=True)
    print(f"wrote {args.out}: {kept} of {len(todo)} positions")


if __name__ == "__main__":
    sys.exit(main())
