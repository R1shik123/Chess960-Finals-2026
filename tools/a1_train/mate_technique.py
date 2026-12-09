"""Basic mating technique test (A1, 9 Dec): our bot (white, fixed nodes) vs Stockfish's best defence from lone-king
endings, including KRK starting with the halfmove clock at 60. Every game must end in mate before the 50-move rule.
Usage: python tools/a1_train/mate_technique.py [bot.py] [nodes] [stockfish path] [--policy 0.25] [--on]"""
import argparse
import importlib.util

import chess
import chess.engine

STARTS = ["8/8/8/2R4K/4k3/8/8/8 w - - 0 1", "K7/8/8/8/8/5k2/2R5/8 w - - 0 1", "8/8/3k4/8/8/2K5/8/6R1 w - - 0 1",
          "8/5R2/8/3k4/8/8/6K1/8 w - - 0 1", "8/8/8/4k3/8/1R6/8/K7 w - - 0 1", "8/8/2k5/8/8/8/8/R5K1 w - - 0 1",
          "8/8/8/2R4K/4k3/8/8/8 w - - 60 40", "8/1Q6/8/8/5k2/3K4/8/8 w - - 0 1", "3Q4/8/2k5/8/8/8/8/7K w - - 0 1",
          "8/8/8/3k4/8/8/8/KR5R w - - 0 1", "8/8/8/4k3/8/8/2BB4/4K3 w - - 0 1", "8/8/8/4k3/8/8/2BN4/4K3 w - - 0 1",
          "8/8/8/3k4/8/8/8/1NB1K3 w - - 0 1"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bot", nargs="?", default="my_bot/bot.py")
    parser.add_argument("nodes", nargs="?", type=int, default=12600)
    parser.add_argument("stockfish", nargs="?", default="stockfish")
    parser.add_argument("--on", action="store_true", help="enable USE_MOPUP2")
    parser.add_argument("--policy", type=float, choices=(0.25, 0.5), default=0.25)
    args = parser.parse_args()

    bad = [fen for fen in STARTS if not chess.Board(fen, chess960=True).is_valid()]
    if bad:
        raise SystemExit(f"FAIL: illegal start position(s): {bad}")

    print(f"Mate conversion at {args.policy:g} s policy, {args.nodes:,} nodes per move", flush=True)
    fails = 0
    with chess.engine.SimpleEngine.popen_uci(args.stockfish) as sf:
        sf.configure({"Threads": 1, "Hash": 16})
        for fen in STARTS:
            # Arena starts each game with fresh engine state and reuses it within the game.
            spec = importlib.util.spec_from_file_location("bot", args.bot)
            bot = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(bot)
            bot.NODE_LIMIT = args.nodes
            bot.POLICY_CLOCK = args.policy
            if args.on:
                bot.USE_MOPUP2 = True
            game = object()
            board = chess.Board(fen, chess960=True)
            plies = 0
            while not board.is_game_over(claim_draw=True) and plies < 120:
                if board.turn == chess.WHITE:
                    move = bot.get_move(board.copy(), 600.0)
                else:
                    move = sf.play(board, chess.engine.Limit(nodes=20000), game=game).move
                board.push(move)
                plies += 1
            mate = board.is_checkmate()
            fails += not mate
            print(f"{fen:<38} {'MATE' if mate else 'FAILED'} in {plies} plies", flush=True)
    print("PASS" if not fails else f"FAIL ({fails} not mated)")
    return bool(fails)


if __name__ == "__main__":
    raise SystemExit(main())
