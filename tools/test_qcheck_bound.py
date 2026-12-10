"""A capture-only upper bound must not conceal a quiet mate at quiescence entry."""
import sys

import chess
from _common import load_bot, resolve_bot


def check(engine, board, core):
    engine._build_rep(board)
    engine._c_setup(board)
    engine._CHK = 10**12
    alpha = engine.evaluate(board) + 50
    beta = alpha + 100

    def search(qply):
        if core:
            return engine._c_qsearch(alpha, beta, 1, qply)
        return engine.qsearch(board, alpha, beta, 1, qply)

    engine.TT[:] = [None] * engine.TT_SIZE
    expected = search(0)
    assert expected == engine.MATE - 2
    engine.TT[:] = [None] * engine.TT_SIZE
    assert search(1) <= alpha
    assert search(0) == expected, (board.fen(), core)


if __name__ == "__main__":
    bot = load_bot(resolve_bot(sys.argv[1] if len(sys.argv) > 1 else "my_bot"))
    position = chess.Board("7k/5K2/8/8/8/8/Q7/8 w - - 0 1")
    for board in (position, position.mirror()):
        assert board.is_valid()
        for core in (False, True):
            check(bot, board, core)
    print("Quiet mate survives a prior capture-only search for both colors and board implementations")
