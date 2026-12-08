"""A1 mistake report: one self-contained HTML page from tools/analyze_games.py output over the gauntlet games.

  python tools/mistake_report.py --clock 0.25 runs/analysis/a1-025 <pgn files in the order analyze_games read them> \
      [--clock 0.5 runs/analysis/a1-05 <pgns> ...] --gauntlet docs/night/gauntlet-765d918.md --out docs/analysis/mistakes-DATE.html

Centipawn loss = Stockfish's score before our move minus after it (our side), capped at 1000, and 0 when our move IS
Stockfish's best move (comparative regret, Codex); a blunder is a loss >= 150 cp. Opponent levels come from the PGN headers, matched to analyze_games' game numbers by file order.
"""

import argparse
import csv
import html
import re
import sys
from collections import defaultdict
from pathlib import Path


def game_levels(pgns):
    levels = []
    for p in pgns:
        for m in re.finditer(r'\[(White|Black) "(stockfish\d+)"\]', Path(p).read_text()):
            levels.append(m.group(2).replace("stockfish", "SF"))
    return levels


def bucket_move(ply):
    n = (ply + 1) // 2
    return "1-10" if n <= 10 else "11-20" if n <= 20 else "21-40" if n <= 40 else "41-60" if n <= 60 else "61+"


def table(title, groups, order=None):
    keys = order or sorted(groups)
    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{len(groups[k])}</td>"
        f"<td>{sum(groups[k]) / max(1, len(groups[k])):.1f}</td>"
        f"<td>{100 * sum(x >= 150 for x in groups[k]) / max(1, len(groups[k])):.2f}%</td></tr>"
        for k in keys if k in groups)
    return (f"<h3>{html.escape(title)}</h3><table><tr><th></th><th>moves</th><th>avg cp loss</th>"
            f"<th>blunders (&ge;150 cp)</th></tr>{rows}</table>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clock", nargs="+", action="append", required=True, metavar="ARG",
                    help="SECONDS ANALYSIS_DIR PGN... (repeatable)")
    ap.add_argument("--gauntlet")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    rows = []
    for spec in args.clock:
        clock, adir, pgns = spec[0], Path(spec[1]), spec[2:]
        levels = game_levels(pgns)
        with open(adir / "moves.csv") as fh:
            for r in csv.DictReader(fh):
                g = int(r["game"]) - 1
                r["level"] = levels[g] if 0 <= g < len(levels) else "?"
                r["clock"] = clock
                b, a = int(float(r["cp_before"])), int(float(r["cp_after"]))
                # comparative regret (Codex): our move = the teacher's best move costs nothing, whatever the eval drop
                r["cpl"] = 0 if r.get("played") and r["played"] == r.get("best") else max(0, min(1000, b - a))
                rows.append(r)
    by = lambda key: (lambda d: [d[key(r)].append(r["cpl"]) for r in rows] and d)(defaultdict(list))
    parts = [f"<h1>Mistake report: {len(rows)} of our moves, Stockfish depth 14</h1>",
             "<p>Games: the Stockfish gauntlet of main 765d918 against SF1800 / 2100 / 2400 (holdout starts). "
             "cp loss = Stockfish's evaluation before our move minus after it, from our side, capped at 1000.</p>",
             table("a. By move number", by(lambda r: bucket_move(int(r["ply"]))),
                   ["1-10", "11-20", "21-40", "41-60", "61+"]),
             table("b1. By phase", by(lambda r: r["phase"])),
             table("b2. By opponent", by(lambda r: r["level"])),
             table("b3. By clock", by(lambda r: r["clock"] + " s")),
             table("c1. By piece moved", by(lambda r: r["piece"])),
             table("c2. By move kind", by(lambda r: r["kind"]))]
    pat = defaultdict(list)
    for r in rows:
        if r["cpl"] >= 150:
            tags = [t for t in ("left_hanging", "missed_capture", "missed_mate", "allowed_mate", "missed_fork")
                    if r.get(t) == "True"] or ["positional (none of the tactical tags)"]
            for t in tags:
                pat[t].append(r["cpl"])
    parts.append(table("e. Blunder patterns (tags from analyze_games; a blunder can carry several)", pat,
                       sorted(pat, key=lambda k: -len(pat[k]))))
    worst = sorted(rows, key=lambda r: -r["cpl"])[:25]
    items = "".join(
        f"<tr><td>{r['clock']} s / {r['level']}</td><td><code>{html.escape(r['fen'])}</code></td>"
        f"<td>{html.escape(r['played'])}</td><td>{html.escape(r['best'])}</td><td>{r['cp_before']} &rarr; "
        f"{r['cp_after']}</td><td><a href=\"https://lichess.org/analysis/chess960/{html.escape(r['fen'].replace(' ', '_'))}\">"
        f"Lichess</a></td></tr>" for r in worst)
    parts.append("<h3>d. The 25 worst moves</h3><table><tr><th>game</th><th>FEN (before our move)</th><th>ours</th>"
                 f"<th>Stockfish</th><th>eval before &rarr; after</th><th></th></tr>{items}</table>")
    if args.gauntlet and Path(args.gauntlet).exists():
        conv = [l for l in Path(args.gauntlet).read_text().splitlines() if l.startswith("|") or l.startswith("#")]
        parts.append("<h3>e2. 200-ply / 50-move conversion by level (from the gauntlet report)</h3><pre>"
                     + html.escape("\n".join(conv)) + "</pre>")
    style = ("<style>body{font-family:system-ui,sans-serif;max-width:1100px;margin:2em auto;padding:0 1em}"
             "table{border-collapse:collapse;margin:.5em 0 1.5em}td,th{border:1px solid #ccc;padding:3px 8px;"
             "font-size:14px}code{font-size:12px}</style>")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Mistake report</title>{style}</head>"
                   f"<body>{''.join(parts)}</body></html>")
    print(f"wrote {out} ({len(rows)} moves)")


if __name__ == "__main__":
    sys.exit(main())
