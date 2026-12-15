"""Build and test isolated interrupted search policies using historical games."""
import argparse
import importlib
import io
import json
from pathlib import Path
from collections import defaultdict

import chess.engine
import chess.pgn
from audit import records
from series import engine
from sol_panel import load_board


def create_builds():
    original = Path("one.py").read_text()
    anchor = "\t\t\tif alpha<score<beta:break"
    call = "score,move=_root(board,root_moves,depth,alpha,beta,result,scores)"
    assert original.count(call) == original.count(anchor) == 1
    complete = original.replace(call, call.replace(",result,", ",trial,"))
    complete = complete.replace("\t\tfails=0\n\t\twhile True:", "\t\tfails=0;trial={}\n\t\twhile True:", 1)
    verified = complete.replace(
        "\t\t\tscore,move=_root(",
        "\t\t\tscores.clear();trial={'prior':result.get('move')}\n\t\t\ttry:score,move=_root(")
    verified = verified.replace(anchor, """\t\t\texcept OutOfTime:
				choice=trial.get('verified')
				if choice is not None:
					result['move'],result['score'],result['partial_depth']=choice[0],choice[1],depth
					ROOT_SCORES.clear()
				raise
""" + anchor)
    begin = verified.index("def _root(")
    end = verified.index("def _panic(", begin)
    body = verified[begin:end].replace("\tbest=-INF;best_move=None", """	prior=result.get('prior');prior_searched=False
	best=-INF;best_move=None""")
    body = body.replace("\t\tscores[m]=s", """		if m==prior:prior_searched=True
		scores[m]=s""")
    body = body.replace("\t\tif s>alpha:\n", """		if alpha<s<beta and prior_searched and m!=prior:result['verified']=(m,s)
		if s>alpha:
""")
    verified = verified[:begin] + body + verified[end:]
    verified = verified.replace("for key in('depth','nodes','score'):", "for key in('depth','nodes','score','partial_depth'):")
    assert "alpha<s<beta and prior_searched" in verified
    for name, source in (("root_complete", complete), ("root_verified2", verified)):
        path = Path(name + ".py")
        if path.exists() and path.read_text() != source:
            raise RuntimeError(f"Unexpected modified copy {path}")
        path.write_text(source)


def load_module(name):
    module = importlib.reload(importlib.import_module(name))
    module.POLICY_CLOCK = 1.0
    return module


def search(module, board, cap, trace=False):
    module.NODE_LIMIT = cap
    wrapper = module._root
    table = []
    def wrap(b, moves, depth, alpha, beta, result, scores):
        prior = result.get("move")
        n = module.NODES
        try:
            v, m = wrapper(b, moves, depth, alpha, beta, result, scores)
        except module.OutOfTime:
            table.append((depth, "interrupted", len(scores), n, prior, result.get("move")))
            raise
        table.append((depth, "exact" if alpha < v < beta else "lower" if v >= beta else "upper",
                      len(scores), n, prior, m))
        return v,m
    if trace:
        module._root = wrap
    try:
        unchanged = board.shredder_fen(), tuple(board.move_stack)
        m = module.get_move(board, 10)
        assert unchanged == (board.shredder_fen(), tuple(board.move_stack))
        assert m in board.legal_moves and "error" not in module.LAST_INFO
        return dict(move=m.uci(), depth=module.LAST_INFO.get("depth"), nodes=module.NODES,
                    trace=[v[:4]+tuple(str(m) for m in v[4:]) for v in table])
    finally:
        module._root = wrapper


def replay(g, ply, name, cap, warm=False):
    board, moves = load_board(g)
    module = load_module(name)
    for m in moves[:ply-1]:
        if warm and board.turn == ((ply - 1) % 2 == 0):
            search(module, board, 4500)
        board.push(m)
    return search(module, board, cap, trace=not warm), board


def evaluate(sf, board, move=None, nodes=90000):
    q = sf.analyse(board, chess.engine.Limit(nodes=nodes), game=object(),
                   root_moves=[chess.Move.from_uci(move)] if move else None)
    val = q["score"].pov(board.turn)
    return dict(cp=val.score(mate_score=10000), mate=val.mate(),
                line=board.variation_san(q["pv"][:6]), move=q["pv"][0].uci())


def run(fold, warm):
    create_builds()
    panel = json.loads(Path("sol-panel.json").read_bytes())
    games = {g["game"]: g for g in records("lap-plan-games.jsonl")}
    out = Path(f"sol-root-{fold}-v2{'-warm' if warm else ''}.jsonl")
    done = {r["id"] for r in records(out)}
    names = ("one", "root_complete", "root_verified2", "one_ridge")
    with chess.engine.SimpleEngine.popen_uci(str(engine())) as sf, out.open("a") as log:
        sf.configure({"Threads": 1, "Hash": 16})
        for target in (r for r in panel if r["fold"] == fold and r["id"] not in done):
            g = games[target["game"]]
            result = {}
            grade = {}
            for cap in ([36000] if warm else [18000, 36000, 72000]):
                row = {}
                for name in names:
                    row[name], b = replay(g, target["ply"], name, cap, warm)
                    assert b.shredder_fen() == target["fen"]
                result[cap] = row
                for m in {r["move"] for r in row.values()}:
                    if m not in grade:
                        grade[m] = evaluate(sf, b, m)
            best = evaluate(sf, b, nodes=180000)
            quiet = not (b.is_capture(chess.Move.from_uci(best["move"])) or
                         b.gives_check(chess.Move.from_uci(best["move"])) or
                         chess.Move.from_uci(best["move"]).promotion)
            if target["move"] not in grade:
                grade[target["move"]] = evaluate(sf, b, target["move"], nodes=180000)
            print(json.dumps(dict(target, runs=result, grade=grade, best=best, quiet=quiet)), file=log, flush=True)
            print(target["id"], result[36000]["one"]["move"], best["move"], flush=True)


def report():
    for file in sorted(Path(".").glob("sol-root-*.jsonl")):
        rows = records(file)
        d = defaultdict(list)
        for r in rows:
            for cap, runs in r["runs"].items():
                base = runs["one"]["move"]
                for key in (k for k in runs if k != "one"):
                    other = runs[key]["move"]
                    if other != base:
                        clip = lambda u: max(-400, min(400, r["grade"][u]["cp"]))
                        d[cap, key].append(clip(other)-clip(base))
        print(file, len(rows), "quiet by type",
              {s: (sum(r["quiet"] for r in rows if r["source"]==s), sum(r["source"]==s for r in rows))
               for s in ("mistake", "ordinary")})
        for key, delta in d.items():
            print(key, "changes", len(delta), "better", sum(v>0 for v in delta),
                  "worse", sum(v<0 for v in delta), "sum cp", sum(delta))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["build", "develop", "validation", "report"])
    p.add_argument("--warm", action="store_true")
    a = p.parse_args()
    if a.action == "report":
        report()
    elif a.action == "build":
        create_builds()
    else:
        run(a.action, a.warm)
