# Chess960 finals practice

Local snapshot 2026-12-15 13:51:20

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

sf2600 after 69 games, 22 W / 17 D / 30 L. Wins 31.9%, score 44.2%. Opponent errors contributing wins 0.

## Timing by player across standard games

pilot across 219 games. Median game maximum 0.987 s, highest 1.009 s, own timeouts 0. Measurements cover returned moves only.

time10 across 150 games. Median game maximum 1.015 s, highest 1.026 s, own timeouts 0. Measurements cover returned moves only.

## Offline diagnostics

268 games reviewed. 408 Pilot choices lost at least 60 capped centipawns on recheck. The screen selects up to three suspect moves per player per game.

- ladder-pilot-63 ply 43, a5a8 vs a5c3, estimated loss 235 cp. Line after played move 22. Qa8+ Kh7 23. Qa6 Rb8 24. Ne1 Rxb3

- ladder-pilot-64 ply 36, g7g6 vs g8h8, estimated loss 267 cp. Line after played move 18...g6 19. Nh6+

- ladder-pilot-64 ply 30, c8c7 vs e8d7, estimated loss 365 cp. Line after played move 15...Rc7 16. Re2 Qh5 17. Ng3 Qg5 18. Rxe6

- ladder-pilot-64 ply 38, g8h8 vs g8g7, estimated loss 106 cp. Line after played move 19...Kh8 20. Rxf6

- ladder-pilot-65 ply 21, c7a5 vs c7b7, estimated loss 73 cp. Line after played move 11. Qa5

- ladder-pilot-66 ply 32, c6b7 vs f8a8, estimated loss 180 cp. Line after played move 16...Bb7 17. Rh1

- ladder-pilot-66 ply 56, e7g5 vs b5c4, estimated loss 106 cp. Line after played move 28...Bg5 29. f4

Reference move matches in 408 selected positions, cold start. This diagnostic cannot measure Elo.

- Pilot 36k matched 56

- No LMR 36k matched 65

- No futility, reverse futility or null move 36k matched 70

- Pilot 80k matched 68

- Calibrated 36k matched 68

- Anchor 36k matched 56
