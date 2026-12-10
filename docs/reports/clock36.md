# Chess960 strength trials, 10–11 December 2026

Measure the submitted Python against the fixed time10 engine at SHA-256 `860f90cb88e1eebf01dcd4d38659b5e86560b932fd611566562ad3db2c92ca20` separately at 0.25 and 0.5 seconds per move. A +250 head-to-head Elo estimate requires 80.8% of points. For a claim of **at least** +250 at both clocks, require the lower endpoint of each opening-family bootstrap 95% interval to reach +250 on the frozen comparison. Report uncertainty even if the target is missed.

## Evidence recovered

| Experiment | Clock | Games | W/D/L | Elo, opening-family 95% interval | Move timing |
|---|---:|---:|---|---|---|
| time20 vs time10, run 48434462271 | 0.25 | 336 | 151/90/95 | +58.45 [27.98, 90.95] | Zero time forfeits |
| Preflight stack vs time10, run 48432810229 | 0.25 | 240 | 90/60/90 | 0.00 [−39.25, 39.25] | Zero time forfeits |
| Preflight stack vs time10, run 48432810671 | 0.5 | 240 | 90/85/65 | +36.32 [0.00, 71.95] | One forfeit with quota throttling on the losing move |

These are individual development waves. The time20 trial changes the search allowance from 10 to 20 ms past nominal, inside the referee's 50 ms tolerance. Retain every forfeit in the primary score. Audit the expanded 0.5 s run 48434462180 and subsequent waves before recommending a deadline change. Preserve expiring JSON, PGNs and per-move diagnostics under the local evidence directory. Older runs lacking artifact dispatch keys need their hosted inputs checked.

## Selection and testing

1. **Screen locally.** Reproduce the specific failure before fixing it. Check board behavior against python-chess. For speed-only changes compare move, score and node count at fixed depth, then alternate parent and candidate timing order. Use a round-specific policy in fixed-node tactical suites. Record paired position flips and the cost of extra search. Spend hosted slots on a small number of independent hypotheses.
2. **Play development matches.** Use exact release-file bytes, real Docker clocks, fresh processes for both players, one CPU and 256 MB per bot. Pair colors on each start. Use the same openings per arm and record which families have already been used. The first bare-king candidate uses h121–h168, 96 games per clock, against time10. These short matches screen for large regressions. A small lead needs independent openings. Keep the reserved confirmation book closed during development.
3. **Decide what runs next.** Give new slots first to replication of a large clock-specific signal, then the direct combined-build comparison. Check the existing farm for matching work. If a new idea fails its reproduction, produces unexplained forfeits, or loses clearly, diagnose it locally before increasing its allocation. Use small independent ablations when a combined result leaves attribution unclear. Record every failed trial so later selection can account for the number tried.
4. **Freeze and confirm.** Freeze fallback bytes by 14:00 UTC Thursday and choose at most one finalist by 00:30 UTC Friday. Record the finalist hash before opening confirmation data. Compare directly to time10 at both clocks and separately check the release fallback. Target 3,000 games per clock for the fallback comparison from the handoff, giving the time10 target comparison its own capacity. Repeat colors together. Cluster repeated starts and both variants of each Chess960 family in the interval. Avoid interim winner selection on this set.
5. **Release decision.** Check the exact ZIP on Python 3.11 for rounds 1 and 2, including legality, startup, size, timing and memory. Require zero added engine-caused losses and resolve unknown losses before promotion. The fallback non-regression gate from the handoff is a lower 95% bound above −10 per clock. Recommend the best qualified package by 12:00 UTC Friday. If free runner throughput falls short, publish achieved sample sizes, intervals and the validated fallback. The team handles the one-shot competition upload.

## Running the public experiment

Use the `experiment/clock36` version of the existing manual `farm-batch.yml` workflow, a pinned candidate commit, release file paths for both arms, `mode=docker`, and a unique `clock36-` dispatch key. Use standard Ubuntu runners. This lane skips artifact uploads and dependency caches. Each successful shard writes a `CLOCK36_RESULT` JSON record into its job log with engine hashes, paired scores, terminal reasons and move-level forfeit findings. Preserve the run IDs at dispatch and download completed logs locally.

Run `python tools/farm/clock_score.py --clock 0.25 RUN_ID` or the 0.5 s equivalent. Combine only predeclared waves of the same comparison. Inspect forfeits, memory, abnormal terminations and missing move telemetry alongside the interval. NPS and depth diagnose a change. The direct head-to-head measures playing strength.
