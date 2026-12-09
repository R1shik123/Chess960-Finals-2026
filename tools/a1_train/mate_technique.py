"""Basic mating technique test (A1, 9 Dec): our bot (white, fixed nodes) vs Stockfish's best defence from lone-king
endings, including KRK starting with the halfmove clock at 60. Every game must end in mate before the 50-move rule.
Usage: python tools/a1_train/mate_technique.py [bot.py] [nodes] [stockfish path]  (set USE_MOPUP2 in the bot as needed)"""
import sys, importlib.util, chess, chess.engine
args = [a for a in sys.argv[1:] if a != "--on"]
path = args[0] if args else "my_bot/bot.py"; nodes = int(args[1]) if len(args) > 1 else 12600
sfpath = args[2] if len(args) > 2 else "stockfish"
spec = importlib.util.spec_from_file_location("bot", path); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
if "--on" in sys.argv: B.USE_MOPUP2 = True
STARTS = ["8/8/8/2R4K/4k3/8/8/8 w - - 0 1", "K7/8/8/8/8/5k2/2R5/8 w - - 0 1", "8/8/3k4/8/8/2K5/8/6R1 w - - 0 1",
          "8/5R2/8/3k4/8/8/6K1/8 w - - 0 1", "8/8/8/4k3/8/1R6/8/K7 w - - 0 1", "8/8/2k5/8/8/8/8/R5K1 w - - 0 1",
          "8/8/8/2R4K/4k3/8/8/8 w - - 60 40", "8/1Q6/8/8/5k2/3K4/8/8 w - - 0 1", "3Q4/8/2k5/8/8/8/8/7K w - - 0 1",
          "8/8/8/3k4/8/8/8/KR5R w - - 0 1", "8/8/8/4k3/8/8/2BB4/4K3 w - - 0 1", "8/8/8/4k3/8/8/2BN4/4K3 w - - 0 1",
          "8/8/8/3k4/8/8/8/1NB1K3 w - - 0 1"]
bad = [f for f in STARTS if not chess.Board(f, chess960=True).is_valid()]
if bad: sys.exit(f"FAIL: illegal start position(s): {bad}")       # caught by B1: an illegal KBNK start
fails = 0
with chess.engine.SimpleEngine.popen_uci(sfpath) as sf:
    for fen in STARTS:
        b = chess.Board(fen, chess960=True); plies = 0; B.TT[:] = [None] * len(B.TT)
        while not b.is_game_over(claim_draw=True) and plies < 120:
            if b.turn == chess.WHITE:
                B.NODE_LIMIT = nodes; m = B.get_move(b.copy(), 600.0)
            else:
                m = sf.play(b, chess.engine.Limit(nodes=20000)).move
            b.push(m); plies += 1
        ok = b.is_checkmate(); fails += not ok
        print(f"{fen:<38} {'MATE' if ok else 'FAILED'} in {plies} plies", flush=True)
print("PASS" if not fails else f"FAIL ({fails} not mated)"); sys.exit(1 if fails else 0)
