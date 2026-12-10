"""Review a systematic sample of one player's moves with an offline Chess960 UCI engine."""
import argparse
import json
from pathlib import Path

import chess
import chess.engine
import chess.pgn


def compare(engine, board, move, nodes):
    def search(root_moves=None):
        return engine.analyse(board, chess.engine.Limit(nodes=nodes), root_moves=root_moves, game=object())

    best = search()
    played = best if move == best["pv"][0] else search([move])
    def value(info):
        return info["score"].pov(board.turn).score(mate_score=10000)
    return dict(best=best["pv"][0].uci(), best_cp=value(best), played_cp=value(played),
                loss_cp=max(0, value(best) - value(played)),
                pv=board.variation_san(best["pv"][:6]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True)
    parser.add_argument("--player", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--games-per-file", type=int, default=2)
    parser.add_argument("pgn", nargs="+", type=Path)
    args = parser.parse_args()
    with chess.engine.SimpleEngine.popen_uci(args.engine) as engine, args.out.open("w", encoding="utf8") as out:
        engine.configure({"Threads": 1, "Hash": 16})
        for path in args.pgn:
            with path.open(encoding="utf8") as handle:
                for index in range(args.games_per_file):
                    game = chess.pgn.read_game(handle)
                    if game is None:
                        break
                    players = [game.headers["Black"], game.headers["White"]]
                    if players.count(args.player) != 1 or game.errors:
                        raise ValueError(f"Ambiguous player or invalid PGN in {path}")
                    board = game.board()
                    for ply, move in enumerate(game.mainline_moves()):
                        if board.turn == players.index(args.player) and ply % 10 in (4, 5):
                            record = dict(file=path.name, shard=path.parent.name, game=index, ply=ply,
                                          clock=game.headers["TimeControl"], result=game.headers["Result"],
                                          player=args.player, white=board.turn, fen=board.fen(shredder=True),
                                          played=move.uci(), engine=engine.id["name"], nodes=10000)
                            record.update(compare(engine, board, move, 10000))
                            if record["loss_cp"] >= 100 and abs(record["best_cp"]) <= 500:
                                record["recheck"] = compare(engine, board, move, 80000)
                            print(json.dumps(record), file=out, flush=True)
                        board.push(move)


if __name__ == "__main__":
    main()
