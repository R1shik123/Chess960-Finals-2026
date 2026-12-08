# Ishan's Stockfish scoreboard

## Main f6065e8, 8 Dec 2026

Each match uses 200 holdout Chess960 starts with both colors, ts2 scaling from the 29,000 nodes/s reference, and half time for Stockfish. Move times are measured on the runners, whose limits scale with their speed. All completed games below had normal endings or reached the 100-move cap.

| Clock (s) | Opponent | W / D / L | Win | Score | Bot ms median / p95 / max | Opponent ms median / p95 / max | Actions |
|---:|---|---:|---:|---:|---:|---:|---|
| 0.20 | Stockfish 2100 | 160 / 53 / 187 | 40.0% | 46.6% | 137 / 207 / 230 | 71 / 108 / 109 | [48089087450](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48089087450) |
| 0.20 | Stockfish 2300 | 112 / 77 / 211 | 28.0% | 37.6% | 123 / 181 / 184 | 64 / 95 / 96 | [48089088381](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48089088381) |
| 0.25 | Stockfish 2100 | 170 / 55 / 175 | 42.5% | 49.4% | 168 / 234 / 238 | 87 / 121 / 125 | [48092579209](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48092579209) |
| 0.25 | Stockfish 2300 | 131 / 63 / 206 | 32.8% | 40.6% | 191 / 265 / 269 | 99 / 137 / 138 | [48093100326](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48093100326) |
| 0.50 | Stockfish 2100 | 211 / 34 / 155 | 52.8% | 57.0% | 342 / 531 / 552 | 174 / 270 / 271 | [48096850295](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48096850295) |
| 0.50 | Stockfish 2300 | 153 / 55 / 192 | 38.2% | 45.1% | 345 / 354 / 366 | 176 / 180 / 180 | [48102679627](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48102679627) |

All 2,400 reported games had zero time losses. The original 0.25 s Stockfish 2300 artifacts were recovered, so its row uses the same 200 starts as the other rows. Python 3.11 release checks passed on the same bot source. [Release check](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48092587642)

## Main 1130e73, 8 Dec 2026

The next scoreboard started after the arena fixes merged. All clocks use the same protocol as above.

| Clock (s) | Opponent | W / D / L | Win | Score | Bot ms median / p95 / max | Opponent ms median / p95 / max | Actions |
|---:|---|---:|---:|---:|---:|---:|---|
| 0.20 | Stockfish 2100 | 174 / 54 / 172 | 43.5% | 50.2% | 138 / 191 / 200 | 88 / 97 / 98 | [48125154376](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48125154376) |
| 0.20 | Stockfish 2300 | 121 / 50 / 229 | 30.2% | 36.5% | 141 / 213 / 233 | 71 / 108 / 111 | [48128271442](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48128271442) |
| 0.25 | Stockfish 2100 | 172 / 53 / 175 | 43.0% | 49.6% | 219 / 261 / 288 | 118 / 132 / 133 | [48132029794](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48132029794) |
| 0.25 | Stockfish 2300 | 114 / 59 / 227 | 28.5% | 35.9% | 223 / 268 / 287 | 113 / 136 / 137 | [48136288982](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48136288982) |
| 0.50 | Stockfish 2100 | 216 / 43 / 141 | 54.0% | 59.4% | 347 / 532 / 565 | 174 / 268 / 269 | [48140592594](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48140592594) |
| 0.50 | Stockfish 2300 | 172 / 45 / 183 | 43.0% | 48.6% | 343 / 536 / 547 | 173 / 270 / 271 | [48147928567](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48147928567) |

All 2,400 reported games in this matrix had zero time losses.
