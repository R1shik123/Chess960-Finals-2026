# Chess960 finals practice

Local snapshot 2026-12-15 12:24:44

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

sf2600 after 26 games, 7 W / 7 D / 12 L. Wins 26.9%, score 40.4%. Opponent errors contributing wins 0.

## Timing by player across standard games

pilot across 176 games. Median game maximum 0.988 s, highest 0.998 s, own timeouts 0. Measurements cover returned moves only.

time10 across 150 games. Median game maximum 1.015 s, highest 1.026 s, own timeouts 0. Measurements cover returned moves only.

## Offline diagnostics

225 games reviewed. 345 Pilot choices lost at least 60 capped centipawns on recheck. The screen selects up to three suspect moves per player per game.

- first200-191 ply 36, c4b6 vs c4e5, estimated loss 147 cp. Line after played move 18...Nb6 19. Nxb6 Qxc3+ 20. Kd1 Qd4 21. Nxa8

- ladder-pilot-21 ply 31, h7f8 vs b1d3, estimated loss 237 cp. Line after played move 16. Nxf8 Bf5

- ladder-pilot-21 ply 5, a2a4 vs c2c4, estimated loss 100 cp. Line after played move 3. a4 e4 4. Ng5 d5 5. d3 Qc7

- ladder-pilot-22 ply 32, d8a8 vs f6d5, estimated loss 205 cp. Line after played move 16...O-O-O 17. Ba6+ Kb8 18. Qc4 Nd5 19. Bb7

- ladder-pilot-22 ply 18, c4b3 vs f8h6, estimated loss 171 cp. Line after played move 9...cxb3 10. Nxb3 Qc8 11. Nf4 Bd7 12. Bd3

- ladder-pilot-24 ply 40, d5c4 vs d5d4, estimated loss 176 cp. Line after played move 20...dxc4 21. d4

- ladder-pilot-24 ply 52, e7f6 vs g4f6, estimated loss 254 cp. Line after played move 26...exf6 27. Nd5 Bd7 28. Rd1 c3 29. Qxc3

- ladder-pilot-24 ply 44, h5e8 vs h5f7, estimated loss 99 cp. Line after played move 22...Be8 23. d5

- ladder-pilot-25 ply 11, b1d3 vs g2g4, estimated loss 87 cp. Line after played move 6. Bd3

Reference move matches in 345 selected positions, cold start. This diagnostic cannot measure Elo.

- Pilot 36k matched 50

- No LMR 36k matched 56

- No futility, reverse futility or null move 36k matched 61

- Pilot 80k matched 57

- Calibrated 36k matched 57

- Anchor 36k matched 51
