"""Release build (A1 R5): my_bot/bot.py without comments and docstrings -> dist/bot.py.

  python tools/release_build.py [--src my_bot/bot.py] [--out dist/bot.py]

The code is otherwise unchanged: the script checks that the stripped file's AST equals the source's AST with
docstrings removed, and prints both sizes. One more size step (A1, 8 Dec): the W dict, kept readable in the source
(one 'name': value line per weight, which Ishan's tuning loop patches as text), is written in the release as a
names generator plus one list of numbers; the script checks that both build the identical dict (same keys, order,
values) and that the rest of the file is the stripped source unchanged. The readable source stays in the repo (viva); dist/bot.py is what
gets tested in Docker and submitted.
"""

import argparse
import ast
import io
import sys
import tokenize
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]


def docstring_nodes(tree):
    """Yield (node, docstring Expr) for the module, classes and functions that have a docstring."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                yield node, body[0]


def strip(src):
    tree = ast.parse(src)
    lines = src.split("\n")
    drop = set()
    replace = {}
    for node, doc in docstring_nodes(tree):
        first, last = doc.lineno - 1, doc.end_lineno - 1
        if len(node.body) == 1:                      # a body that is only a docstring keeps a `pass`
            indent = lines[first][:len(lines[first]) - len(lines[first].lstrip())]
            replace[first] = indent + "pass"
            drop.update(range(first + 1, last + 1))
        else:
            drop.update(range(first, last + 1))
    # comments: cut each line at its comment token (tokenize knows strings from comments)
    cuts = {}
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT:
            row, col = tok.start
            cuts[row - 1] = col
    out = []
    for i, line in enumerate(lines):
        if i in replace:
            out.append(replace[i])
            continue
        if i in drop:
            continue
        if i in cuts:
            line = line[:cuts[i]].rstrip()
            if not line.strip():
                continue
        if not line.strip():
            if out and not out[-1].strip():          # one blank line at most
                continue
            line = ""
        out.append(line)
    return "\n".join(out).rstrip("\n") + "\n"


W_NAMES = '''def _weight_names():
    names = []
    for ph in ("MG", "EG"):
        names += [f"MAT_{ph}[{s}]" for s in "PNBRQ"]
        names += [f"PST_{ph}[{s}][{sq}]" for s in "PNBRQK" for sq in chess.SQUARE_NAMES]
        names += [f"MOB_{ph}[{s}]" for s in "NBRQ"]
        names += [f"{n}_{ph}" for n in ("DOUBLED", "ISOLATED", "BISHOP_PAIR", "ROOK_OPEN", "ROOK_SEMI")]
        names += [f"PASSED_{ph}[{r}]" for r in range(1, 7)]
        if ph == "MG":
            names += ["SHELTER_PAWN_MG", "SHELTER_OPEN_MG", "CASTLE_RIGHTS_MG", "UNDEVELOPED_MG"]
    return names + ["TEMPO"]


'''


def compact_w(rel):
    """The W dict literal -> W = dict(zip(_weight_names(), (numbers))), checked to build the identical dict."""
    a = rel.find("\nW = {\n")
    if a < 0:
        return rel
    a += 1
    b = rel.index("\n}\n", a) + 3
    w = ast.literal_eval(rel[a + 4:b - 1])
    ns = {"chess": __import__("chess")}
    exec(W_NAMES, ns)
    if ns["_weight_names"]() != list(w) or not all(type(v) is int for v in w.values()):
        return rel                                    # names out of the generator's order: keep the dict
    vals = list(w.values())
    body = "\n".join("    " + ",".join(map(str, vals[i:i + 32])) + "," for i in range(0, len(vals), 32))
    new = W_NAMES + "W = dict(zip(_weight_names(), (\n" + body + "\n)))\n"
    ns2 = {"chess": ns["chess"]}
    exec(new, ns2)
    if ns2["W"] != w or list(ns2["W"]) != list(w):
        sys.exit("release build: compact W differs from the source dict")
    return rel[:a] + new + rel[b:]


def code_only(tree):
    for _, doc in docstring_nodes(tree):
        doc.value.value = ""
    return ast.dump(tree)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(KIT / "my_bot" / "bot.py"))
    ap.add_argument("--out", default=str(KIT / "dist" / "bot.py"))
    args = ap.parse_args()
    src = Path(args.src).read_text()
    rel = strip(src)
    a, b = ast.parse(src), ast.parse(rel)
    # the release keeps no docstrings: compare with docstring bodies blanked (single-docstring bodies became pass)
    for node, doc in list(docstring_nodes(a)):
        if len(node.body) == 1:
            node.body = [ast.Pass()]
        else:
            node.body = node.body[1:]
    if ast.dump(a) != ast.dump(b):
        sys.exit("release build changed the code: AST mismatch")
    rel = compact_w(rel)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(rel)
    print(f"{args.src}: {len(src.encode())} bytes -> {out}: {len(rel.encode())} bytes (AST identical; W compacted, same dict)")


if __name__ == "__main__":
    main()
