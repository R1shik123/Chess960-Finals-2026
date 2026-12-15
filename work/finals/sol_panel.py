"""Fixed diagnostic panels made from historical games, using exact move histories."""
import io
import json
import random
from pathlib import Path

import chess.pgn
from audit import records


def load_board(game):
    pgn = chess.pgn.read_game(io.StringIO(game["pgn"]))
    board = pgn.board()
    assert not pgn.errors and board.chess960_pos() == game["position"]
    return board, list(pgn.mainline_moves())


def phase(board):
    return (board.ply() // 16, board.occupied.bit_count() // 4, board.is_check())


def build():
    games = {g["game"]: g for g in records("lap-plan-games.jsonl") if not g["error"]}
    reserved = {g["position"] for g in json.loads(Path("series2600/plan.json").read_bytes())["jobs"]}
    rng = random.Random(151215)
    cards = records("lap-cards.jsonl")
    rng.shuffle(cards)
    choices = {}
    used = set(reserved)
    for fold in ("develop", "validation"):
        for group in ("duel", "control"):
            subset = [r for r in cards if r["group"] == group]
            for k in range(6):
                mover = k % 2
                feasible = []
                for row in subset:
                    game = games[int(row["id"].split("-")[1])]
                    white = game["a_white"] if row["bot"] == game["a"] else not game["a_white"]
                    if game["position"] not in used and white == mover:
                        feasible.append((row, game))
                if not feasible:
                    raise ValueError(f"Insufficient {fold} {group} samples")
                target = [20, 40, 70][k // 2]
                row, game = min(feasible, key=lambda t: abs(t[0]["ply"] - target))
                used.add(game["position"])
                choices[(fold, game["game"], row["ply"])] = dict(
                    fold=fold, source="mistake", game=game["game"], **row)
    controls = []
    for g in games.values():
        if g["position"] in used:
            continue
        b, moves = load_board(g)
        for ply, m in enumerate(moves, 1):
            if 10 <= ply <= 145 and b.legal_moves.count() > 1:
                controls.append((phase(b), g, ply, m.uci(), b.shredder_fen(), b.turn))
            b.push(m)
    rng.shuffle(controls)
    panel = list(choices.values())
    for case in choices.values():
        target_ply, target_mat, check = phase(chess.Board(case["fen"], chess960=True))
        color = case["fen"].split()[1] == "w"
        feasible = [c for c in controls if c[1]["position"] not in used and
                    c[1]["group"] == case["group"] and c[5] == color and c[0][2] == check]
        if not feasible:
            raise ValueError("Could not find a matched comparison position")
        _, g, ply, played, fen, side = min(feasible, key=lambda c:
             2*abs(c[0][0]-target_ply) + abs(c[0][1]-target_mat))
        used.add(g["position"])
        panel.append(dict(id=f"control-{g['game']}-{ply}", paired=case["id"], fold=case["fold"],
                          source="ordinary", game=g["game"], ply=ply, fen=fen,
                          position=g["position"], move=played, group=g["group"]))
    return panel


if __name__ == "__main__":
    out = Path("sol-panel.json")
    panel = build()
    assert len({r["position"] for r in panel}) == len(panel) == 48
    if out.exists():
        assert panel == json.loads(out.read_bytes())
    else:
        out.write_text(json.dumps(panel, indent=1))
    print("48 unique starts, 12 mistakes and 12 matched ordinary positions per split")
