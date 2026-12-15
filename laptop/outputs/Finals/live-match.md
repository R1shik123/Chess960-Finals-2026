# Chess960 finals practice

Local snapshot 2026-12-15 13:37:19

200 of 200 standard Chess960 games recorded. The example rule test is separate. The official rule is pending.

All games use 1 s per move with 50 ms tolerance and a 200-ply limit. The same openings are played with reversed colors. Score includes half a point for a draw. Flags include errors by either player.

| Test | Games | W | D | L | Score | Flags |
|---|---:|---:|---:|---:|---:|---:|
| Pilot vs time10 | 100 | 38 | 26 | 36 | 51.0% | 0 |
| time10 vs Stockfish | 50 | 25 | 8 | 17 | 58.0% | 0 |
| time10 vs sf2300 | 16 | 12 | 2 | 2 | 81.2% | 0 |
| time10 vs sf2500 | 18 | 8 | 6 | 4 | 61.1% | 0 |
| time10 vs sf2600 | 16 | 5 | 0 | 11 | 31.2% | 0 |
| pilot vs Stockfish | 50 | 29 | 6 | 15 | 64.0% | 0 |
| pilot vs sf2300 | 16 | 10 | 1 | 5 | 65.6% | 0 |
| pilot vs sf2500 | 18 | 12 | 1 | 5 | 69.4% | 0 |
| pilot vs sf2600 | 16 | 7 | 4 | 5 | 56.2% | 0 |
| No-castling example, pilot vs time10 | 8 | 4 | 3 | 1 | 68.8% | 1 |

Pilot score minus 50%, all complete layouts (50 starts) is +1.0 percentage points. Approximate 95% interval from resampling starts is -9.0 to +10.5.

Pilot score minus 50%, excluding flagged layouts (50 starts) is +1.0 percentage points. Approximate 95% interval from resampling starts is -9.0 to +10.5.

Pilot minus time10 score vs Stockfish, all complete layouts (25 starts) is +6.0 percentage points. Approximate 95% interval from resampling starts is -8.0 to +20.0.

Pilot minus time10 score vs Stockfish, excluding flagged layouts (25 starts) is +6.0 percentage points. Approximate 95% interval from resampling starts is -8.0 to +20.0.
