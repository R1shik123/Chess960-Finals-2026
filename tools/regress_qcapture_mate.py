"""Check that capture pruning cannot discard the pinned-knight Rxg8# case."""

import argparse

import chess

from _common import load_bot, resolve_bot


def score(bot, board, enabled, use_see, qply, alpha, beta):
    bot.USE_QCAP_MATE, bot.USE_SEE = enabled, use_see
    bot.TT[:] = [None] * bot.TT_SIZE
    bot.HARD, bot._CAP, bot._CHK, bot.NODES = float("inf"), 1 << 62, 0, 0
    bot.PATH.clear()
    bot._c_setup(board)
    before = bot.C.key, bot.C.half, bot.C.box[:], len(bot.C.stack)
    value = bot._c_qsearch(alpha, beta, 1, qply)
    assert before == (bot.C.key, bot.C.half, bot.C.box, len(bot.C.stack)), "Core changed"
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bot", default="my_bot")
    bot = load_bot(resolve_bot(parser.parse_args().bot))
    board = chess.Board("6nk/5K1p/5n2/4B3/8/8/8/6R1 w - - 0 1", chess960=True)
    open_board = chess.Board("6nk/5K1p/5n2/8/8/8/8/6R1 w - - 0 1", chess960=True)
    for color_board, uci in ((board, "g1g8"), (board.mirror(), "g8g1")):
        color_board.chess960 = True
        assert color_board.san(chess.Move.from_uci(uci)).endswith("#")
        for use_see, alpha, beta in ((True, -bot.INF, bot.INF), (False, 1500, 1600)):
            for qply in (0, 1):
                off = score(bot, color_board, False, use_see, qply, alpha, beta)
                on = score(bot, color_board, True, use_see, qply, alpha, beta)
                assert off < bot.MATE_BOUND and on == bot.MATE - 2, (uci, qply, off, on)
    assert not open_board.san(chess.Move.from_uci("g1g8")).endswith("#")
    assert score(bot, open_board, True, True, 0, -bot.INF, bot.INF) < bot.MATE_BOUND
    print("PASS: SEE and delta cutoffs find Rxg8# for both colours and qply modes")


if __name__ == "__main__":
    main()
