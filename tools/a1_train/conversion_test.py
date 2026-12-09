"""Conversion test (A1, 9 Dec): can the bot win positions that our older versions drew at the 200-ply cap?
  build: from the archived games (runs/a1_train/pgn, see tools/orders/a1-r2.sh step 1), the position at ply 124 of every
         200-ply-cap draw where Stockfish (30k nodes) says the side to move is winning by >= 250 -> JSON list
  play:  our bot (that side, fixed nodes per move, policy clock 0.25) vs Stockfish (20k nodes) to the end or the cap;
         prints one line per game and a summary (points = wins + draws / 2)
Usage:
  python tools/a1_train/conversion_test.py build --out runs/a1_train/cap_positions.json [--limit 40]
  python tools/a1_train/conversion_test.py play --positions runs/a1_train/cap_positions.json --bot my_bot/bot.py \\
         [--opt USE_PASSER_KING=1 ...] [--nodes 12600] [--lo 0 --hi 40] [--stockfish PATH]"""
import argparse, glob, gzip, json, importlib.util, shutil, chess, chess.pgn, chess.engine
ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=("build", "play"))
ap.add_argument("--out", default="runs/a1_train/cap_positions.json"); ap.add_argument("--limit", type=int, default=40)
ap.add_argument("--positions", default="runs/a1_train/cap_positions.json"); ap.add_argument("--bot", default="my_bot/bot.py")
ap.add_argument("--opt", action="append", default=[]); ap.add_argument("--nodes", type=int, default=12600)
ap.add_argument("--lo", type=int, default=0); ap.add_argument("--hi", type=int, default=10**6)
ap.add_argument("--stockfish", default=shutil.which("stockfish") or "/usr/games/stockfish")
a = ap.parse_args()
with chess.engine.SimpleEngine.popen_uci(a.stockfish) as sf:
    sf.configure({"Threads": 1, "Hash": 16})
    if a.mode == "build":
        picked = []
        for f in sorted(glob.glob("runs/a1_train/pgn/*.pgn.gz")):
            with gzip.open(f, "rt", errors="replace") as fh:
                while len(picked) < a.limit:
                    g = chess.pgn.read_game(fh)
                    if g is None: break
                    if g.headers.get("Result") != "1/2-1/2": continue
                    moves = list(g.mainline_moves())
                    if len(moves) < 200: continue
                    b = g.board()
                    for mv in moves[:124]: b.push(mv)
                    if b.is_game_over(): continue
                    s = sf.analyse(b, chess.engine.Limit(nodes=30000))["score"].pov(b.turn).score(mate_score=3000)
                    if s >= 250: picked.append(dict(start=g.board().fen(), moves=[m.uci() for m in moves[:124]], sf=s))
            if len(picked) >= a.limit: break
        json.dump(picked, open(a.out, "w")); print(f"{len(picked)} positions -> {a.out}")
    else:
        spec = importlib.util.spec_from_file_location("bot", a.bot); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
        for o in a.opt:
            n, v = o.split("="); old = getattr(B, n)
            setattr(B, n, (v.lower() in ("1", "true")) if type(old) is bool else type(old)(float(v)))
        cases = json.load(open(a.positions))[a.lo:a.hi]; pts = 0.0; out = []
        for i, c in enumerate(cases, a.lo):
            b = chess.Board(c["start"], chess960=True)
            for u in c["moves"]: b.push(chess.Move.from_uci(u))
            us = b.turn; B.TT[:] = [None] * len(B.TT)
            while not b.is_game_over() and b.ply() < 200:
                if b.turn == us:
                    B.NODE_LIMIT = a.nodes; B.POLICY_CLOCK = 0.25; m = B.get_move(b.copy(), 600.0); B.POLICY_CLOCK = None
                else:
                    m = sf.play(b, chess.engine.Limit(nodes=20000)).move
                b.push(m)
            r = ("WIN" if b.turn != us else "LOSS") if b.is_checkmate() else ("cap draw" if b.ply() >= 200 else "draw: " + b.outcome().termination.name)
            pts += 1.0 if r == "WIN" else (0.0 if r == "LOSS" else 0.5); out.append(r)
            print(f"#{i} SF {c['sf']:+5d} -> {r} (ply {b.ply()})", flush=True)
        print(f"SUMMARY {a.bot} {' '.join(a.opt) or '(defaults)'} nodes {a.nodes}: {out.count('WIN')} W / {sum(1 for r in out if 'draw' in r)} D / {out.count('LOSS')} L, points {pts}/{len(out)}")
