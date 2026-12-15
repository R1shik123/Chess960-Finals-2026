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


## Pilot strength ladder

Each rung needs 68 outright wins from 120 games. Strength settings are practice labels. The score includes draws.

sf2600 after 17 games, 4 W / 4 D / 9 L. Wins 23.5%, score 35.3%. Opponent errors contributing wins 0.

## Timing by player across standard games

pilot across 135 games. Median game maximum 0.988 s, highest 0.998 s, own timeouts 0. Measurements cover returned moves only.

time10 across 119 games. Median game maximum 1.015 s, highest 1.026 s, own timeouts 0. Measurements cover returned moves only.

## Offline diagnostics

170 games reviewed. 265 Pilot choices lost at least 60 capped centipawns on recheck. The screen selects up to three suspect moves per player per game.

- first200-146 ply 52, d8d5 vs f4h3, estimated loss 106 cp. Line after played move 26...Qd5 27. Qxd5

- first200-146 ply 42, c8f5 vs h4g2, estimated loss 94 cp. Line after played move 21...Bxf5 22. exf5

- first200-146 ply 78, h6h5 vs e4c5, estimated loss 92 cp. Line after played move 39...h5 40. f3 Nc5 41. Kd2 Kd6 42. Bb1

- first200-153 ply 39, b2b3 vs f4f5, estimated loss 255 cp. Line after played move 20. b3

- first200-153 ply 37, g1f2 vs f4f5, estimated loss 135 cp. Line after played move 19. Bf2 Qd6 20. f5 Bxf5 21. Nxf5 Qxa3

- first200-150 ply 14, h8c3 vs b6a4, estimated loss 143 cp. Line after played move 7...Bc3 8. Rxb6 Bxa5 9. Rb5 b6 10. f4

- first200-150 ply 28, g8c4 vs a2c2, estimated loss 133 cp. Line after played move 14...Qxc4 15. Rfc1

- first200-158 ply 30, g6f4 vs c8e6, estimated loss 116 cp. Line after played move 15...Nf4

- first200-158 ply 40, f7f5 vs f7f6, estimated loss 172 cp. Line after played move 20...f5 21. Qxg7

- first200-158 ply 26, f8c5 vs c8e6, estimated loss 135 cp. Line after played move 13...Bc5 14. Bxc5 Qxc5 15. Qd2 Be6 16. Ne4

Reference move matches in 236 selected positions, cold start. This diagnostic cannot measure Elo.

- Pilot 36k matched 35

- No LMR 36k matched 39

- No futility, reverse futility or null move 36k matched 43

- Pilot 80k matched 38

- Calibrated 36k matched 38

- Anchor 36k matched 37
