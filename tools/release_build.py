"""Release build (A1 R5): my_bot/bot.py without comments and docstrings -> dist/bot.py.

  python tools/release_build.py [--src my_bot/bot.py] [--out dist/bot.py]

The code is otherwise unchanged: the script checks that the stripped file's AST equals the source's AST with
docstrings removed, and prints both sizes. The readable source stays in the repo (viva); dist/bot.py is what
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
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(rel)
    print(f"{args.src}: {len(src.encode())} bytes -> {out}: {len(rel.encode())} bytes (AST identical)")


if __name__ == "__main__":
    main()
