# Ishan's Stockfish scoreboard

## Main f6065e8, 8 Dec 2026

Each match uses 200 holdout Chess960 starts with both colors, ts2 scaling from the 29,000 nodes/s reference, and half time for Stockfish. Move times are measured on the runners, whose limits scale with their speed. All completed games below had normal endings or reached the 100-move cap.

| Clock (s) | Opponent | W / D / L | Win | Score | Bot ms median / p95 / max | Opponent ms median / p95 / max | Actions |
|---:|---|---:|---:|---:|---:|---:|---|
| 0.20 | Stockfish 2100 | 160 / 53 / 187 | 40.0% | 46.6% | 137 / 207 / 230 | 71 / 108 / 109 | [48089087450](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48089087450) |
| 0.20 | Stockfish 2300 | 112 / 77 / 211 | 28.0% | 37.6% | 123 / 181 / 184 | 64 / 95 / 96 | [48089088381](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48089088381) |

The 0.25 s and 0.50 s rows are pending. Python 3.11 release checks passed on the same bot source. [Release check](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48092587642)
