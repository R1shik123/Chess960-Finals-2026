# Chess960 finals practice

Local snapshot 2026-12-15 12:08:43

158 of 200 standard Chess960 games recorded. The example rule test is separate. The official rule is pending.

All games use 1 s per move with 50 ms tolerance and a 200-ply limit. The same openings are played with reversed colors. Score includes half a point for a draw. Flags include errors by either player.

| Test | Games | W | D | L | Score | Flags |
|---|---:|---:|---:|---:|---:|---:|
| Pilot vs time10 | 79 | 30 | 21 | 28 | 51.3% | 0 |
| time10 vs Stockfish | 40 | 22 | 5 | 13 | 61.2% | 0 |
| time10 vs sf2300 | 13 | 11 | 0 | 2 | 84.6% | 0 |
| time10 vs sf2500 | 14 | 7 | 5 | 2 | 67.9% | 0 |
| time10 vs sf2600 | 13 | 4 | 0 | 9 | 30.8% | 0 |
| pilot vs Stockfish | 39 | 25 | 3 | 11 | 67.9% | 0 |
| pilot vs sf2300 | 14 | 9 | 1 | 4 | 67.9% | 0 |
| pilot vs sf2500 | 13 | 10 | 0 | 3 | 76.9% | 0 |
| pilot vs sf2600 | 12 | 6 | 2 | 4 | 58.3% | 0 |
| No-castling example, pilot vs time10 | 8 | 4 | 3 | 1 | 68.8% | 1 |

Pilot score minus 50%, all complete layouts (38 starts) is -0.7 percentage points. Approximate 95% interval from resampling starts is -11.8 to +9.9.

Pilot score minus 50%, excluding flagged layouts (38 starts) is -0.7 percentage points. Approximate 95% interval from resampling starts is -11.8 to +9.9.

Pilot minus time10 score vs Stockfish, all complete layouts (18 starts) is +8.3 percentage points. Approximate 95% interval from resampling starts is -11.1 to +26.4.

Pilot minus time10 score vs Stockfish, excluding flagged layouts (18 starts) is +8.3 percentage points. Approximate 95% interval from resampling starts is -11.1 to +26.4.
