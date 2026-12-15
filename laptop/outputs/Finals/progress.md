# Chess960 finals practice

Local snapshot 2026-12-15 15:33:28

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


## Pilot strength ladder

Each rung needs 68 outright wins from 120 games. Strength settings are practice labels. The score includes draws.

sf2600 after 117 games, 39 W / 30 D / 48 L. Wins 33.3%, score 46.2%. Opponent errors contributing wins 0.

## Timing by player across standard games

pilot across 267 games. Median game maximum 0.987 s, highest 1.009 s, own timeouts 0. Measurements cover returned moves only.

time10 across 150 games. Median game maximum 1.015 s, highest 1.026 s, own timeouts 0. Measurements cover returned moves only.

## Offline diagnostics

317 games reviewed. 497 Pilot choices lost at least 60 capped centipawns on recheck. The screen selects up to three suspect moves per player per game.

- ladder-pilot-112 ply 18, d6f5 vs c6e5, estimated loss 156 cp. Line after played move 9...Nf5 10. Bxc6 dxc6 11. g4 O-O-O 12. gxf5

- ladder-pilot-112 ply 10, f7f6 vs f7f5, estimated loss 127 cp. Line after played move 5...f6 6. O-O-O

- ladder-pilot-114 ply 24, d6f5 vs g6e5, estimated loss 274 cp. Line after played move 12...Nf5 13. Ne4 Ne3 14. Qe2 Ne5 15. Nxe5

- ladder-pilot-114 ply 48, e7d6 vs d8d1, estimated loss 145 cp. Line after played move 24...Bd6 25. Rb2+ Bb4 26. Ne5 Ra6 27. Rc2

- ladder-pilot-114 ply 62, d1d2 vs d1c1, estimated loss 386 cp. Line after played move 31...Rd2 32. Rxd2 Bxd2 33. Kb3 h5 34. Kc4

- ladder-pilot-115 ply 97, a2b2 vs e3e5, estimated loss 172 cp. Line after played move 49. Kb2 Kc5 50. Rf2 Qd7 51. Kc1 Qa7

- ladder-pilot-115 ply 19, e2e4 vs b3b4, estimated loss 75 cp. Line after played move 10. e4

- ladder-pilot-115 ply 55, f4g5 vs f4f5, estimated loss 130 cp. Line after played move 28. fxg5 Qg4 29. Kd1 Qxg5 30. Ke1 Qf6

- ladder-pilot-116 ply 10, e6f4 vs g7g6, estimated loss 165 cp. Line after played move 5...Nf4

- ladder-pilot-117 ply 199, e4e5 vs e6e7, estimated loss 750 cp. Line after played move 100. e5 c2 101. Rd7+ Kc8 102. Ra7 Rd8+

- ladder-pilot-117 ply 197, e5e6 vs d6c6, estimated loss 409 cp. Line after played move 99. e6 Rc8 100. e7 c2 101. Rc6 Rxc6

- ladder-pilot-117 ply 193, e6d5 vs e6f7, estimated loss 195 cp. Line after played move 97. Kd5

Reference move matches in 497 selected positions, cold start. This diagnostic cannot measure Elo.

- Pilot 36k matched 70

- No LMR 36k matched 78

- No futility, reverse futility or null move 36k matched 82

- Pilot 80k matched 81

- Calibrated 36k matched 78

- Anchor 36k matched 71
