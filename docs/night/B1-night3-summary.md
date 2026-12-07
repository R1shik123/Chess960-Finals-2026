# Night 3 summary (B1, Part D), 2026-12-07 02:44 → 08:48 UTC

Main is `8503149`, with bench 128369. Across every test there were 0 time losses and 0 crashes.

## Results

| Test | Clock | Games | Result |
|---|---|---|---|
| ch-sprt (capture history, CH_DIV 33) | 0.25 | 6,448 | **H0**, −2.2 ± 6.5 (LLR −4.22). History code deleted. |
| ttkeep-r2 (TT_KEEP on vs off, [−10, 0]) | 0.5 | 1,440 | **Undecided** at the deadline: −6.3 ± 15.2, nElo −7.4 ± 17.9, LLR −0.29. TT_KEEP is kept (it was H1 at 0.25 s: +12.2 ± 8.8). **For A1:** not H1 at 0.5 s. |
| chal-025 (codex_9734b6a vs main) | 0.25 | 992 | **H0**, −32.7 ± 19.1 |
| chal-05 (codex_9734b6a vs main) | 0.5 | 1,200 | **H0**, −25.8 ± 16.8. The challenger is parked. |
| contempt 0 / 10 / 25 vs SF2100 | 0.25 | 496 each | 31.7% / **36.6%** / 34.2% (nElo −152 / −104 / −123). CONTEMPT stays 10. |
| speed-cal (TIME_X 1.2 vs 1.0) | 0.25 | 2,232 | **+57.7 ± 12.7** Elo per +20% time (nElo +66.7), slowest move 0.276 s |
| gain vs f6f5a05 | 0.25 | 1,116 | **+176.2 ± 21.3** (nElo +199.3) |
| gain vs f6f5a05 | 0.5 | 720 | **+198.7 ± 27.0** (nElo +230.8), slowest move 0.498 s |

## Docker (real time, 256 MB limit)

| Run | Games | Time losses | Slowest move | Peak memory per game |
|---|---|---|---|---|
| dock-025 | 992 | 0 | 0.200 s | 38 MB |
| dock-05 | 360 | 0 | 0.502 s (2 ms over, with 25 ms allowed) | 55 MB |

## Round 1 ladder (0.25 s, 156 games each)

| Level | Opponent | Score | Elo | Points (4 × (L−1) × score) |
|---|---|---|---|---|
| L2 | random | 100% | — | 4.00 |
| L3 | SF1500 | 83.7% | +283.6 | 6.69 |
| L4 | SF1800 | 51.6% | +11.1 | 6.19 |
| L5 | SF2100 | 30.1% | −146.1 | 4.82 |
| L6 | SF2400 | 17.3% | −271.7 | 3.46 |
| L7 | SF2800 | 1.9% | −683 | 0.46 |

**Expected Round 1 points: about 25.6 of 84.**

## Round 2 ladder (0.5 s, 156 games each)

| Opponent | Elo |
|---|---|
| SF1800 | +146.1 ± 54.2 |
| SF2100 | −33.5 ± 53.7 |
| SF2400 | −179.2 ± 53.5 |

## R2 SPSA (17 parameters, 0.5 s, pool SF1800 / 2100 / 2400)

Only 536 of 60,000 iterations finished. 81 groups logged "dispatch failed", even though the GitHub runs themselves succeeded, so the failure is on the client side.

The values after 536 iterations are all within about 1.5% of their starting values:

| Parameter | Value | Parameter | Value |
|---|---|---|---|
| RFP_MARGIN | 91.03 | DELTA_MARGIN | 201.09 |
| RFP_IMPROVING | 40.30 | CONTEMPT | 10.68 |
| NMP_BASE | 2.09 | EVAL_SCALE_MOB | 100.95 |
| NMP_DIV | 3.96 | EVAL_SCALE_KING | 99.85 |
| FUT_MARGIN | 118.03 | EVAL_SCALE_PAWNS | 100.20 |
| LMR_BASE | 0.74 | EVAL_SCALE_PASSED | 99.66 |
| LMR_DIV | 2.24 | EVAL_SCALE_SHELTER | 99.39 |
| LMR_SHALLOW | 6.01 | TEMPO | 9.06 |
| IIR_DEPTH | 4.00 | | |

**These are noise. Do not apply them.** The state is in `runs/spsa-spsa_params_r2.json` and can be resumed.

## Merges and deletions

| Commit | Change | Bench |
|---|---|---|
| `be91ffe` | Merged p1/trim, keeping main's W block | 127,912 |
| `d26bbca` | Deleted LMP | 127,912 |
| `7351532` | USE_TT_KEEP = True | 127,912 → 128,369 |
| `8503149` | Deleted capture history and correction history (H0) | 128,369 unchanged; bot.py is 72,791 bytes |
| — | codex_complete_1206 dropped | H0 −20.6 ± 15.5 over 1,488 games at 0.237 s (in the CHANGELOG) |

Checks on `8503149`:
- selftest 12/12;
- check_bot 0 FAIL / 0 WARN;
- validate.py PASSED on Python 3.11.9, run inside the unzipped kit.

## Retried, skipped or odd

- **Run-ID collision.** chal-025 and chal-05 had the same run title and attached to one GitHub run. Both were stopped, the run was cancelled, and both restarted from 0 games.
- **Ladders run by hand.** The R2 and R1 ladders were run on spare runners after the challengers finished early. Lane V resumed the finished files.
- **R2 ladder step skipped.** Lane T never reached its night3-r2-ladder step before the deadline. That ladder had already been run by hand.
- **Resumed shard counts.** Resumed tests kept 8 shards instead of 6 or 4. This changes speed only.
- **r2d leftovers.** A leftover r2d farm process and three SPSA runs from the first stop were killed or cancelled. Four SPSA runs still in flight at the deadline were cancelled.
- **SPSA timing.** spsa.py `--farm` plays timed games, not node-limited ones.
- **Challenger size.** codex_9734b6a.py is 99,957 bytes.
