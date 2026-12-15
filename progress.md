# Chess960 finals practice

Local snapshot 2026-12-15 11:08:08

27 of 200 standard Chess960 games recorded. The example rule test is separate. The official rule is pending.

All games use 1 s per move with 50 ms tolerance and a 200-ply limit. The same openings are played with reversed colors. Score includes half a point for a draw. Flags include errors by either player.

| Test | Games | W | D | L | Score | Flags |
|---|---:|---:|---:|---:|---:|---:|
| Pilot vs time10 | 14 | 5 | 4 | 5 | 50.0% | 2 |
| time10 vs Stockfish | 7 | 3 | 0 | 4 | 42.9% | 0 |
| time10 vs sf2300 | 2 | 1 | 0 | 1 | 50.0% | 0 |
| time10 vs sf2500 | 3 | 1 | 0 | 2 | 33.3% | 0 |
| time10 vs sf2600 | 2 | 1 | 0 | 1 | 50.0% | 0 |
| pilot vs Stockfish | 6 | 3 | 0 | 3 | 50.0% | 1 |
| pilot vs sf2300 | 2 | 1 | 0 | 1 | 50.0% | 0 |
| pilot vs sf2500 | 2 | 2 | 0 | 0 | 100.0% | 1 |
| pilot vs sf2600 | 2 | 0 | 0 | 2 | 0.0% | 0 |
| No-castling example, pilot vs time10 | 8 | 4 | 3 | 1 | 68.8% | 1 |

Pilot score minus 50%, all complete layouts (7 starts) is +0.0 percentage points. Approximate 95% interval from resampling starts is -25.0 to +25.0.

Pilot score minus 50%, excluding flagged layouts (5 starts) is +15.0 percentage points. Approximate 95% interval from resampling starts is -5.0 to +35.0.


## Pilot strength ladder

Each rung needs 68 outright wins from 120 games. Strength settings are practice labels. The score includes draws.

sf2600 after 19 games, 7 W / 3 D / 9 L. Wins 36.8%, score 44.7%. Opponent errors contributing wins 1.

## Timing by player across standard games

pilot across 39 games. Median game maximum 0.987 s, highest 670.957 s, own timeouts 2. Measurements cover returned moves only.

time10 across 21 games. Median game maximum 1.014 s, highest 670.852 s, own timeouts 0. Measurements cover returned moves only.

## Offline diagnostics

39 games reviewed. 52 Pilot choices lost at least 60 capped centipawns on recheck. The screen selects up to three suspect moves per player per game.

- ladder-pilot-16 ply 54, f7f6 vs f8d8, estimated loss 198 cp. Line after played move 27...f6 28. c6

- first200-24 ply 36, d8b8 vs d8c8, estimated loss 193 cp. Line after played move 18...O-O-O 19. c6 Rh5 20. Kb1 g4 21. Rc1

- first200-24 ply 28, d7d6 vs h8h7, estimated loss 128 cp. Line after played move 14...d6 15. Nec2

- ladder-pilot-17 ply 3, g1a7 vs g2g3, estimated loss 79 cp. Line after played move 2. Qxa7 Nb6

Reference move matches in 52 selected positions, cold start. This diagnostic cannot measure Elo.

- Pilot 36k matched 4

- No LMR 36k matched 4

- No futility, reverse futility or null move 36k matched 7

- Pilot 80k matched 8

- Calibrated 36k matched 6

- Anchor 36k matched 4
