"""Mistake report: one self-contained HTML page from tools/analyze_games.py output (Codex review, 8 Dec).

  python tools/mistake_report.py runs/analysis/a2-025 [runs/analysis/a2-05 ...] --out docs/analysis/mistakes-DATE.html

Everything shown comes from the analyzer's own fields: meta.json (build SHA, Stockfish version, analysis limit, clock,
bot name) and each moves.csv row (stable game ID, opponent, clock). Older analysis folders without those fields can
pass their PGNs in read order: `--legacy DIR CLOCK PGN...` (opponents then joined by order, marked as such).

Metrics, named in every column:
- cp loss: Stockfish's score before our move minus after it, our side, capped at 1000, 0 when our move IS its best
  move (comparative regret). "cp loss >= 150" is kept for comparison with earlier reports.
- win-chance loss: lichess win-chance points (0-100) lost, 0 when our move is its best; games and moves for review
  are ranked by it. Mate transitions (no mate -> mate against us, mate for us -> none...) are counted separately.
- Tactical tags come from the bot's own SEE; a move where a SEE call failed is "unknown", never "not hanging".
"""

import argparse
import csv
import html
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path


def bucket_move(ply):
    n = (int(ply) + 1) // 2
    return "1-10" if n <= 10 else "11-20" if n <= 20 else "21-40" if n <= 40 else "41-60" if n <= 60 else "61+"


def num(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def load(adir, legacy_clock=None, legacy_pgns=()):
    adir = Path(adir)
    meta = json.loads((adir / "meta.json").read_text()) if (adir / "meta.json").exists() else {}
    levels = []
    for p in legacy_pgns:
        for m in re.finditer(r'\[(White|Black) "(stockfish\d+)"\]', Path(p).read_text()):
            levels.append(m.group(2))
    rows = []
    with open(adir / "moves.csv") as fh:
        for r in csv.DictReader(fh):
            if "cp_loss" not in r:                    # legacy folder: compute the named metrics here
                b, a = int(num(r["cp_before"])), int(num(r["cp_after"]))
                same = r.get("played") and r["played"] == r.get("best")
                r["cp_loss"] = 0 if same else max(0, min(1000, b - a))
                r["winchance_loss"] = 0.0 if same else num(r.get("loss"))
                r["mate_transition"] = ""
                r["see_failed"] = "False"
                g = int(r["game"]) - 1
                r["opponent"] = (levels[g] + " (joined by PGN order)") if 0 <= g < len(levels) else "?"
                r["clock"] = legacy_clock or meta.get("clock", "?")
                r["game_id"] = f"{adir.name}#{r['game']}"
            r["cp_loss"] = num(r["cp_loss"])
            r["winchance_loss"] = num(r["winchance_loss"])
            r["clock"] = str(r.get("clock") or meta.get("clock") or legacy_clock or "?")
            rows.append(r)
    return meta, rows


def table(title, groups, order=None):
    keys = order or sorted(groups)
    head = ("<tr><th></th><th>moves</th><th>mean cp loss</th><th>cp loss &ge; 150</th>"
            "<th>mean win-chance loss</th><th>win-chance loss &ge; 30 (lichess blunder)</th></tr>")
    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{len(v)}</td>"
        f"<td>{sum(r['cp_loss'] for r in v) / len(v):.1f}</td>"
        f"<td>{100 * sum(r['cp_loss'] >= 150 for r in v) / len(v):.2f}%</td>"
        f"<td>{sum(r['winchance_loss'] for r in v) / len(v):.2f}</td>"
        f"<td>{100 * sum(r['winchance_loss'] >= 30 for r in v) / len(v):.2f}%</td></tr>"
        for k in keys if (v := groups.get(k)))
    return f"<h3>{html.escape(title)}</h3><table>{head}{rows}</table>"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="*", help="analysis folders written by tools/analyze_games.py")
    ap.add_argument("--legacy", nargs="+", action="append", default=[], metavar="ARG",
                    help="DIR CLOCK PGN... for folders written before the metadata fields")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    metas, rows = [], []
    for d in args.dirs:
        m, r = load(d)
        metas.append((d, m))
        rows += r
    for spec in args.legacy:
        m, r = load(spec[0], spec[1], spec[2:])
        metas.append((spec[0], m or {"note": "legacy folder: no meta.json"}))
        rows += r
    if not rows:
        sys.exit("no rows")

    def by(key):
        g = defaultdict(list)
        for r in rows:
            g[key(r)].append(r)
        return g

    src = "".join(
        f"<li><code>{html.escape(str(d))}</code>: build {html.escape(str(m.get('build') or '?'))}, "
        f"{html.escape(str(m.get('engine', '?')))}, {html.escape(str(m.get('limit', '?')))}, clock "
        f"{html.escape(str(m.get('clock') or '?'))} s, {m.get('games', '?')} games, {m.get('moves', '?')} of our moves, "
        f"moves with a failed SEE: {m.get('moves_with_failed_see', '?')}</li>" for d, m in metas)
    parts = [f"<h1>Mistake report: {len(rows)} of our moves</h1><ul>{src}</ul>",
             "<p>cp loss = Stockfish's score before our move minus after it, our side, capped at 1000, 0 when our move "
             "is Stockfish's best (comparative regret). Win-chance loss: lichess points, 0-100. Games and moves for "
             "review are ranked by win-chance loss.</p>",
             table("a. By move number", by(lambda r: bucket_move(r["ply"])), ["1-10", "11-20", "21-40", "41-60", "61+"]),
             table("b1. By phase", by(lambda r: r.get("phase", "?"))),
             table("b2. By opponent", by(lambda r: r.get("opponent", "?"))),
             table("b3. By clock", by(lambda r: r["clock"] + " s")),
             table("c1. By piece moved", by(lambda r: r.get("piece", "?"))),
             table("c2. By move kind", by(lambda r: r.get("kind", "?")))]
    mt = Counter(r["mate_transition"] for r in rows if r.get("mate_transition") and "->" in r["mate_transition"]
                 and r["mate_transition"].split(" -> ")[0] != r["mate_transition"].split(" -> ")[1])
    parts.append("<h3>d. Mate transitions (counted apart from cp / win-chance losses)</h3><table><tr><th>before -> after"
                 "</th><th>moves</th></tr>" + "".join(f"<tr><td>{html.escape(k)}</td><td>{v}</td></tr>"
                                                       for k, v in mt.most_common()) + "</table>")
    pat = defaultdict(list)
    for r in rows:
        if r["cp_loss"] >= 150:
            if r.get("see_failed") == "True" or r.get("left_hanging") == "unknown":
                tags = ["unknown (a SEE call failed)"]
            else:
                tags = [t for t in ("left_hanging", "missed_capture", "missed_mate", "allowed_mate", "missed_fork")
                        if r.get(t) == "True"] or ["positional (none of the tactical tags)"]
            for t in tags:
                pat[t].append(r)
    parts.append(table("e. Patterns of moves with cp loss >= 150 (a move can carry several tags)", pat,
                       sorted(pat, key=lambda k: -len(pat[k]))))
    games = by(lambda r: r.get("game_id", "?"))
    ranked = sorted(games.items(), key=lambda kv: -sum(r["winchance_loss"] for r in kv[1]))[:20]
    parts.append("<h3>f. Games to review, ranked by total win-chance loss</h3><table><tr><th>game</th><th>clock</th>"
                 "<th>opponent</th><th>win-chance lost</th><th>worst move</th></tr>" + "".join(
                     f"<tr><td>{html.escape(g)}</td><td>{html.escape(v[0]['clock'])}</td>"
                     f"<td>{html.escape(str(v[0].get('opponent', '?')))}</td>"
                     f"<td>{sum(r['winchance_loss'] for r in v):.0f}</td>"
                     f"<td>ply {max(v, key=lambda r: r['winchance_loss'])['ply']}: "
                     f"{html.escape(max(v, key=lambda r: r['winchance_loss']).get('played', ''))}</td></tr>"
                     for g, v in ranked) + "</table>")
    worst = sorted(rows, key=lambda r: -r["winchance_loss"])[:25]
    parts.append("<h3>g. The 25 costliest moves (by win-chance loss)</h3><table><tr><th>game</th><th>FEN (before our "
                 "move)</th><th>ours</th><th>Stockfish</th><th>win-chance loss</th><th>cp before &rarr; after</th>"
                 "<th></th></tr>" + "".join(
                     f"<tr><td>{html.escape(r.get('game_id', '?'))} ({html.escape(r['clock'])} s)</td>"
                     f"<td><code>{html.escape(r['fen'])}</code></td><td>{html.escape(r['played'])}</td>"
                     f"<td>{html.escape(r['best'])}</td><td>{r['winchance_loss']:.0f}</td>"
                     f"<td>{r['cp_before']} &rarr; {r['cp_after']}</td><td><a href=\"https://lichess.org/analysis/"
                     f"chess960/{html.escape(r['fen'].replace(' ', '_'))}\">Lichess</a></td></tr>" for r in worst)
                 + "</table>")
    style = ("<style>body{font-family:system-ui,sans-serif;max-width:1150px;margin:2em auto;padding:0 1em}"
             "table{border-collapse:collapse;margin:.5em 0 1.5em}td,th{border:1px solid #ccc;padding:3px 8px;"
             "font-size:14px}code{font-size:12px}</style>")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Mistake report</title>{style}</head>"
                   f"<body>{''.join(parts)}</body></html>")
    print(f"wrote {out} ({len(rows)} moves)")


if __name__ == "__main__":
    sys.exit(main())
