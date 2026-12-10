"""Compare the bare-king search shortcut with the tournament rules implementation."""
import random

import chess
from _common import load_bot, resolve_bot


def main():
    bot = load_bot(resolve_bot("my_bot"))
    rng = random.Random(960)
    checked = 0
    fixtures = [chess.Board(fen) for fen in (
        "k7/8/1QK5/8/8/8/8/8 b - - 0 1",
        "k7/1Q6/2K5/8/8/8/8/8 b - - 0 1",
        "k7/1Q6/8/3K4/8/8/8/8 b - - 0 1",
    )]
    for _ in range(5000):
        board = chess.Board(None)
        board.turn = rng.choice(chess.COLORS)
        pieces = [chess.KING, chess.KING, chess.QUEEN]
        pieces.extend(rng.choices(range(1, 6), k=rng.randrange(5)))
        for idx, (piece, square) in enumerate(zip(pieces, rng.sample(range(64), len(pieces)))):
            board.set_piece_at(square, chess.Piece(piece, board.turn if idx == 0 else not board.turn))
        if board.is_valid():
            fixtures.append(board)
    for board in fixtures:
        expected = 1 - bot.MATE if board.is_checkmate() else bot.draw_score(1) if board.is_stalemate() else None
        bot._c_setup(board)
        assert bot._bare_king_terminal(bot.C, 1) == expected, board.fen()
        if expected is not None:
            bot._CHK = 10**12
            bot.TT[bot.C.key & bot.TT_MASK] = (bot.C.key, 10, bot.EXACT, 999, 0, bot.GEN, None)
            assert bot._c_qsearch(-10, 10, 1) == expected, board.fen()
            assert bot._c_negamax(3, -10, 10, 1, False) == expected, board.fen()
        checked += 1
    print(f"{checked} bare-king positions matched python-chess")


if __name__ == "__main__":
    main()
