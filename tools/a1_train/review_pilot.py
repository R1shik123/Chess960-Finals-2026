"""Codex game-review protocol, pilot on A1's 3 fresh losses (current main vs SF2300 at 0.25 s):
step 3: first consequential decision per game (earliest of our moves losing >= 150 cp, Stockfish 0.1 s, before -> after);
step 2: root-restricted comparison, played vs Stockfish's move, 100k nodes each, fresh Stockfish process per candidate;
step 4: our exact release bot replayed from the same position with history at 12,600 and 29,800 nodes, recording
        the chosen move at every completed iteration."""
import chess, chess.pgn, chess.engine, importlib.util
spec = importlib.util.spec_from_file_location("bot", "./my_bot/bot.py"); bot = importlib.util.module_from_spec(spec); spec.loader.exec_module(bot)
SF = "/usr/games/stockfish"
def sf_eval(b, pov, limit, root=None):
    with chess.engine.SimpleEngine.popen_uci(SF) as e:
        e.configure({"Threads": 1, "Hash": 64})
        info = e.analyse(b, limit, root_moves=root)
        return info["score"].pov(pov).score(mate_score=10000), [m.uci() for m in info.get("pv", [])[:6]]
log = []
orig_root = bot._root
def traced_root(*a, **k):
    out = orig_root(*a, **k)
    depth = a[2] if len(a) > 2 else k.get("depth")
    log.append((depth, out[1], out[0])); return out
bot._root = traced_root
def replay(b, nodes):
    log.clear(); bot.NODE_LIMIT = nodes
    bot.TT[:] = [None] * len(bot.TT)                       # cold table for every replay (reproducible)
    for side in bot.HISTORY:
        for row in side: row[:] = [0] * len(row)
    m = bot.get_move(b.copy(), 60.0)
    per_depth = {}
    for d, mv, sc in log:
        if mv is not None: per_depth[d] = (mv, sc)
    return m, [(d, (mv.uci() if hasattr(mv, "uci") else bot._c_move(mv).uci()), sc) for d, (mv, sc) in sorted(per_depth.items())]
games = []
with open("docs/analysis/a1_pilot_losses.pgn") as fh:
    while (g := chess.pgn.read_game(fh)) is not None: games.append(g)
with chess.engine.SimpleEngine.popen_uci(SF) as quick:
    quick.configure({"Threads": 1, "Hash": 64})
    for gi, g in enumerate(games, 1):
        ours = g.headers["White"].startswith("YSL"); b = g.board(); first = None
        for node in g.mainline():
            if b.turn == ours and first is None:
                i0 = quick.analyse(b, chess.engine.Limit(time=0.1)); s0 = i0["score"].pov(ours).score(mate_score=10000)
                bm = i0.get("pv", [None])[0]
                b2 = b.copy(); b2.push(node.move)
                s1 = quick.analyse(b2, chess.engine.Limit(time=0.1))["score"].pov(ours).score(mate_score=10000)
                if s0 - s1 >= 150 and bm is not None and bm != node.move:
                    first = (b.copy(), node.move, bm, s0, s1, node.comment)
            b.push(node.move)
        if first is None: print(f"GAME {gi}: no single decision >= 150 cp"); continue
        pos, played, best, s0, s1, cmt = first
        print(f"GAME {gi} (ours {'White' if ours else 'Black'}): first consequential decision at ply {pos.ply()+1}: played {played.uci()}, Stockfish {best.uci()} ({s0:+d} -> {s1:+d} cp). In-game: {cmt}")
        for mv in (played, best):
            sc, pv = sf_eval(pos, ours, chess.engine.Limit(nodes=100000), root=[mv])
            print(f"   SF 100k nodes, root = {mv.uci():6}: {sc:+6d} cp   line {' '.join(pv)}")
        for nodes in (12600, 29800):
            m, it = replay(pos, nodes)
            print(f"   our bot at {nodes:>6} nodes -> {m.uci()} ; per completed iteration: " + ", ".join(f"d{d} {u} {s:+d}" for d, u, s in it))
