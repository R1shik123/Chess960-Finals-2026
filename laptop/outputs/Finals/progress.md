# Chess960 finals practice

Local snapshot 2026-12-15 14:44:24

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

sf2600 after 95 games, 32 W / 22 D / 41 L. Wins 33.7%, score 45.3%. Opponent errors contributing wins 0.

## Timing by player across standard games

pilot across 245 games. Median game maximum 0.987 s, highest 1.009 s, own timeouts 0. Measurements cover returned moves only.

time10 across 150 games. Median game maximum 1.015 s, highest 1.026 s, own timeouts 0. Measurements cover returned moves only.

## Offline diagnostics

295 games reviewed. 455 Pilot choices lost at least 60 capped centipawns on recheck. The screen selects up to three suspect moves per player per game.

- ladder-pilot-90 ply 18, b8b6 vs g8f7, estimated loss 141 cp. Line after played move 9...Qb6 10. d5 Qa5+ 11. Ke2 Bxd5 12. exd5

- ladder-pilot-90 ply 46, d5a8 vs b5b4, estimated loss 91 cp. Line after played move 23...Qa8

- ladder-pilot-91 ply 21, c5c6 vs c5b6, estimated loss 172 cp. Line after played move 11. c6 Na5 12. Qe2 h3 13. Bf3 Rh6

- ladder-pilot-91 ply 45, b1d2 vs c2c1, estimated loss 122 cp. Line after played move 23. Nd2 Bb5 24. Ndf3 Ba4 25. Kc1 Na5

- ladder-pilot-92 ply 72, f5f4 vs e8g7, estimated loss 175 cp. Line after played move 36...f4 37. b5 Rb7 38. Bxb7 Kxb7 39. Rxa7+

- ladder-pilot-92 ply 20, f8a3 vs f8h6, estimated loss 173 cp. Line after played move 10...Ba3 11. Rc2

- ladder-pilot-92 ply 22, g4g3 vs d8c8, estimated loss 103 cp. Line after played move 11...g3 12. Qd2

- ladder-pilot-93 ply 35, a4a5 vs g2f1, estimated loss 140 cp. Line after played move 18. a5 b6 19. Ra1 Qd8 20. Nb3 Bb5

- ladder-pilot-93 ply 13, g2g3 vs f1d3, estimated loss 76 cp. Line after played move 7. g3 Nf6 8. Ne5 Bb5 9. f4 O-O

- ladder-pilot-94 ply 36, e8g6 vs b6d6, estimated loss 194 cp. Line after played move 18...Qg6 19. Qxa4 f4 20. Nb3 Qxg2 21. Rf1

- ladder-pilot-94 ply 30, c6e8 vs c6d7, estimated loss 111 cp. Line after played move 15...Qe8 16. e3

- ladder-pilot-95 ply 9, g2g3 vs a2a4, estimated loss 76 cp. Line after played move 5. g3

- ladder-pilot-95 ply 5, e1f3 vs a2a4, estimated loss 62 cp. Line after played move 3. Nf3 g4 4. Ne1 a5 5. a4 d5

Reference move matches in 455 selected positions, cold start. This diagnostic cannot measure Elo.

- Pilot 36k matched 62

- No LMR 36k matched 72

- No futility, reverse futility or null move 36k matched 75

- Pilot 80k matched 72

- Calibrated 36k matched 73

- Anchor 36k matched 64
