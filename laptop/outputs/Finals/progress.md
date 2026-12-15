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


## Pilot strength ladder

Each rung needs 68 outright wins from 120 games. Strength settings are practice labels. The score includes draws.

sf2600 after 61 games, 20 W / 15 D / 26 L. Wins 32.8%, score 45.1%. Opponent errors contributing wins 0.

## Timing by player across standard games

pilot across 211 games. Median game maximum 0.987 s, highest 1.009 s, own timeouts 0. Measurements cover returned moves only.

time10 across 150 games. Median game maximum 1.015 s, highest 1.026 s, own timeouts 0. Measurements cover returned moves only.

## Offline diagnostics

261 games reviewed. 399 Pilot choices lost at least 60 capped centipawns on recheck. The screen selects up to three suspect moves per player per game.

- ladder-pilot-56 ply 36, a2a3 vs a2e2, estimated loss 138 cp. Line after played move 18...Ra3 19. Kb2 Ra7 20. Rc1 Nf6 21. Nd3

- ladder-pilot-57 ply 59, g3d3 vs a2a4, estimated loss 137 cp. Line after played move 30. Qd3 Rb8 31. a4 bxa4 32. Bc4 Qh6

- ladder-pilot-58 ply 10, e8e6 vs g8e7, estimated loss 107 cp. Line after played move 5...Qe6 6. O-O Nf6 7. c3 Nc6 8. d4

- ladder-pilot-58 ply 18, b7b6 vs g7g5, estimated loss 280 cp. Line after played move 9...b6 10. c3 Nc6 11. c4 Nd4 12. d3

- ladder-pilot-59 ply 43, f3g2 vs f3d5, estimated loss 61 cp. Line after played move 22. Qg2

Reference move matches in 399 selected positions, cold start. This diagnostic cannot measure Elo.

- Pilot 36k matched 56

- No LMR 36k matched 63

- No futility, reverse futility or null move 36k matched 68

- Pilot 80k matched 66

- Calibrated 36k matched 66

- Anchor 36k matched 56
