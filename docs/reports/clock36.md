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

### First decisions, 01:04 UTC Thursday

- The short-clock timing replication on the remaining 72 families scored 62/34/48 W/D/L in run 48443328665. Combining the disjoint cohorts gives 213/124/143 across all 240 families, +51.03 Elo [26.11, 78.01]. The score includes the candidate's one forfeit at 304 ms, with 100,010 microseconds of quota throttling on that move. The expanded 0.5 s wave 48434462180 scored +11.38 [−22.78, 45.76] over 336 games, with one quota-throttled loss per arm. Trial the extra allowance only at 0.25 s.
- The bare-king terminal regression formerly scored a genuine stalemate at −1493 cp. The replacement matched python-chess on 3,995 positions. Runs 48442389443 and 48442394208 against time10 each scored +7.24 Elo over 96 games, with intervals [−47.34, 65.92] and [−54.74, 73.46]. Two baseline clock forfeits in the longer match had same-move throttling. Treat both samples as inconclusive.
- Bounded caching of pawn attacks and king shelter on branch `experiment/clock36-pawn-cache` increased local fixed-depth NPS by 2.33% and 3.03%, with every move, score and node count matching its parent over four paired passes of eight positions at each clock. A separate pin and move-update prototype produced noisy timing and was parked.
- A warm transposition table could hide Qh2# after a capture-only quiescence search. Branch `experiment/clock36-qbound` distinguishes that upper bound from a search allowing quiet checks. Both colors and both board implementations pass the reproducer. The fixed-node WAC scores improved from 221 to 224 and from 242 to 246 out of 300 with the corrected round policies. Actual-clock ablations against the bare-king parent are 48444335589 and 48444339324.
- The recovered root scout scored 15/15/18 in run 48443333054 at 0.25 s. The 48-game interval spans −120 to +73 Elo and the tactical screen showed no benefit. Give subsequent capacity to the quiescence fix and replicated timing change.
- The combined release-file candidate on `experiment/clock36-round-split`, commit `a653526`, contains the bare-king fix, pawn-cover cache and the extra short-clock allowance. SHA-256 starts `52cb11d0`. Runs 48445212279 and 48445216759 compare those exact bytes directly to time10 at 0.25 and 0.5 seconds, 240 games apiece. The quiescence fix has its own ablation before stacking.

### Dispatch and scoring

Use the `experiment/clock36` version of the existing manual `farm-batch.yml` workflow, a pinned candidate commit, release file paths for both arms, `mode=docker`, and a unique `clock36-` dispatch key. Use standard Ubuntu runners. This lane skips artifact uploads and dependency caches. Each successful shard writes a `CLOCK36_RESULT` JSON record into its job log with engine hashes, paired scores, terminal reasons and move-level forfeit findings. Preserve the run IDs at dispatch and download completed logs locally.

Run `python tools/farm/clock_score.py --clock 0.25 RUN_ID` or the 0.5 s equivalent. Combine only predeclared waves of the same comparison. Inspect forfeits, memory, abnormal terminations and missing move telemetry alongside the interval. NPS and depth diagnose a change. The direct head-to-head measures playing strength.
 
## December 10 development update, 01:46 UTC

The split build against time10 now has its full 132 long-clock opening pairs (runs 48445216759 and 48448822250). W/D/L 100/73/91, +11.85 Elo, opening-family bootstrap 95% interval [-23.73, +46.33], 228 normal endings, 36 adjudications, zero timing losses. The short clock has 120 pairs, +42.19 [+7.24, +79.53]. Keep the split build in development. Its weaker clock still includes zero. Shard receipts for both clocks are saved locally.

At 0.25 s, the bound-pruning trial scored -32.67 [-81.06, +18.11] and aspiration retry scored -14.48 [-77.25, +43.66], 48 pairs each, zero timing losses. Hold both pending the long-clock trials. Protected passers remains a separate R2 ablation.

Weiss v1.4 (src/search.c) uses surplus evaluation in null-search reduction. Candidate 612b061 tests a single extra ply at a 160 cp surplus on both search paths. Same tactical solves as its parent over the first 40 WAC positions at 6000 nodes, 33 short and 34 long. Jobs 48450968879 and 48450973543 cover 40/44 tuning pairs beginning at t241. No confirmation openings used.

Independent throughput trial on experiment/clock36-order-scan skips looking for the null sentinel in the generated move list. Candidate and parent matched on all eight depth-five moves, scores and node counts (83371 total). Parent/candidate/candidate/parent measured 49109/50353/49357/50320 nodes/s. The spread exceeds the average difference. Park this locally without allocating hosted matches.

## December 10 move ordering and reporting

Protected passer evaluation, aspiration retries and bound pruning against split returned -3.22, +10.86 and -18.11 Elo respectively at 0.5 s. All three intervals include zero. No timing losses or fallback games. The short-clock estimates for the two search trials were negative. No promotions.

Null-surplus runs 48450968879 and 48450973543 failed in the receipt step when hashing a folder. Do not pool these runs. Replacements 48453322488 and 48453326316 compare validated release files on the original slices. Directory hashing in the coordinator now resolves bot.py while preserving player names.

Quiet history on transposition cutoffs (Weiss v1.4, src/search.c) was independently implemented on both search paths. Branch experiment/clock36-tt-history, ab996c6. All 42 targeted checks passed. At 6000 nodes, the candidate and parent solved the same 66/80 positions at 0.25 s and 68/80 at 0.5 s. Release gates passed, including source/release fixed-depth parity, with 17 timing warnings. Trials 48453566492 and 48453570451 compare to the exact split build at t321, 40/44 pairs.

Separately, candidate 276cd19 gives capturing promotions credit for the gained material in move ordering. Both-color fixtures prioritize the queen and rook and preserve both minor-piece alternatives. Keep on its own branch pending broader evidence.

## December 10 public-data evaluation screen

Quiet TT history scored -8.69 [-74.97, +56.96] at 0.25 and -15.80 [-80.37, +47.67] at 0.5. Null surplus scored -21.74 [-74.97, +30.48] and +15.80 [-47.67, +72.19]. Both used 40/44 paired starts, zero timing losses. Park both.

Used the Lichess rated Chess960 January and February 2015 CC0 PGNs (database.lichess.org). Restricted both to starts_tune, both players rated at least 1700, normal results, unique move sequences. Used nonchecking quiet transitions from plies 15 through 99, spaced at least 12 plies, absolute parent static eval below 550, equal weight per game. Compared actual parent evaluations with four alternative scales (50/75/125/150 percent) for mobility, king attack, passed pawns, shelter or pawn structure, changing one at a time. This static-eval Brier screen is inspired by Texel, with positions filtered for quiet transitions in place of a quiescence score. Tentative generalization from human games requires actual matches.

January: first 1600 eligible games, 5715 positions, 586 starting families. Reserved 147 families for validation. Fit logistic scale 160 and selected mobility 125 on training only. Game-weighted Brier delta -0.000102 on training and -0.000015 on validation. Equal-family validation delta +0.000092, bootstrap interval [-0.000812, +0.001048]. February independent month, fixed scale and candidate, first 2000 eligible games, 6696 positions, 626 families: game-weighted delta -0.000216, equal-family delta -0.000486 [-0.000954, -0.000010]. Negative is better. This interval clusters starting families, and does not account for repeated human players.

Frozen split release versus itself with EVAL_SCALE_MOB=125 on A, t401 common starts. Runs 48455620237 and 48455624345, 40/44 pairs. No new model or runtime dependency. If either clock shows a credible gain, replicate on fresh openings before release. Avoid fitting more parameters to these match outcomes.

## Table experiments and planning match size

The league kit permits numeric tables in code and excludes opening books and endgame tablebases. Candidate 74c809b computes 49 capture-order entries from our own piece values. Its best moves, scores and all 178990 nodes matched the parent across eight depth-six fixtures. An initial comparison with the minified release looked faster. Source-to-source paired candidate/parent measurements were 47026/47382, 47560/45079 and 43420/46023 nodes/s. Ratios were inconsistent. Park the change until a larger deployment-byte benchmark supports it.

Instrumented the split parent's full-key table on those eight fixed-depth searches with fresh tables. Across initial probes there were 83293 empty slots, 58030 hits and 2755 collisions. Only 399 probes revisited a previously evicted key that was now missing. This is a diagnostic for cold positions. Check warm multi-move R2 searches before paying for two slot probes in Python.

Research leads:
- Weiss v1.4 src/bitboard.c precomputes rays, between squares and pawn geometry. We already have most of these. Profile callers that still recompute the same geometry before adding new structures.
- Stash v36.0 src/sources/pawns.c records pawn attack spans on pawn-cache fills. A backward pawn whose advance is attacked and cannot gain friendly pawn support is distinct from our previously tested supported passer. Screen mirror symmetry and exposure frequency before a new match.
- Stash v36.0 src/sources/tuner.c traces middle/endgame coefficients and blends result and search labels. For this bot, compare a restricted phase-specific fit to our own deeper-search labels plus outcomes on held-out opening families. Validate move choices before hosted games. A global mobility refit already failed the arena screen (-39.25/0.00).
- Ethereal V12.00 src/transposition.c uses buckets and generation information. Measure eviction revisits in the real workload first. Its history.c also rewards moves conditioned on earlier plies; local continuation and countermove tests have already been flat.
- Ethereal V12.00 src/search.c has a depth/move-count reduction table. Our engine already builds one. Concentrate any black-box tuning on the depth/move combinations actually visited in each round and verify against the current round overlay.

The scorer now quotes an approximate total pair count for a fixed 95% interval with half-width 20 Elo from observed between-family variance. Only applicable to one pair per independent family. The split/time10 pilots at both clocks project 387 pairs each. This assumes fresh families and comparable variance; repeated positions cannot meet that assumption. The 40/44-pair waves are exploratory. Final comparisons retain their existing precision and non-regression gates.

## Overnight diagnostic routine and first game audit

The active hourly routine now includes Stockfish game review, targeted source review and regression fixes while matches run. Sample the first color pair per development shard into Action logs for future reviews. Measure candidate startup once per new Docker wave on one CPU and 256 MB. Use a public repository, standard ubuntu-latest runners and log-only storage for this lane.

Stockfish 17.1, Chess960, one thread, 16 MB hash, fresh engine game token per analysis. Systematically sampled every fifth candidate move at a fixed offset across 64 archived time20-vs-time10 games (first 8 per shard in runs 48434462180 and 48434462271). At 0.25 s, 433 moves screened, 19 rechecked, 13 lost at least 100 cp at 80000 nodes with the best move still within 500 cp of equality. At 0.5 s the respective counts were 429, 26 and 19. Screen used 10000 nodes for the best and forced played move; this selective sample measures neither total blunders nor a statistically established clock difference. In the long-clock flags, three positions were pure rook/pawn endings and two preferred queenside castling. A 400000-node two-line review retained castling as a top-two choice in both. First priority is replaying those decisions on the current release and separating ordering, depth and evaluation errors. The richer assessment is saved locally in work/evidence/sf17-time20-64games.jsonl.

Independent search review reproduced qsearch returning +142 instead of the engine draw score (-10) in a rook-up position at the 100-halfmove limit. Branch experiment/clock36-qdraw-limit checks the 50-move and 200-ply limits before probing the table on both paths, with mate precedence. 32 targeted cases and all 12 engine selftests passed. The frozen release is 66120 bytes; five fresh Windows imports measured 315-333 ms. Release validator passed with 17 accepted move-timing warnings. Trials 48458615154 and 48458619277 test overhead and playing strength directly against split. Speed bundle vs time10 finished at +30.48 [-34.86,102.78] / -11.85 [-67.97,43.66], zero timing losses. Keep the split finalist for now.

## 02:49 UTC castling diagnosis

The quiescence limit fix scored 28/21/31 in the short-clock development match, -13.03 Elo [-79.53,+52.51] against split, with zero timing losses. Saved all shard receipts and 16 sampled games. Long-clock wave already in flight. The corrected terminal score is established; the playing-strength effect remains open.

Chess960 castling generation agreed with python-chess on 11520 stripped-down valid fixtures across all 960 arrays, both sides, and six enemy-attacker configurations (15526 legal castles). All three missed castles from the independent 64-game Stockfish audit were generated legally by the split engine. Candidate bd8fb64 exempts late castling moves from reduction on both search paths. At 12000/24000 fixed nodes for short/long, it changed none of the three chosen moves and completed one fewer ply on one long-clock position. Park the candidate. Next diagnostic: score the played and castling root moves at identical depths on these fixtures and inspect the first divergent line. Preserve confirmation positions for the finalist.

## 03:49 UTC draw-limit replication and castling evaluation

Long-clock qdraw vs split finished 37/25/26, +43.66 Elo [-15.80,+105.81] in 44 pairs, no timing losses. Short clock was -13.03 [-79.53,+52.51]. The distinct long-clock replication is 48467398237 on 120 fresh tuning pairs t541-t660; do not promote on the exploratory result. Saved the long-clock receipts and all 22 logged sample games, with a blank PGN separator between games. Offline Stockfish 17.1 reviewed 302 candidate decisions, rechecked 12, retained 9 losses of at least 100 cp in competitive positions. The largest was 8.Nf3 instead of 8.Nef5 (+4 instead of +191 at 80000 nodes). The sample is from development openings and is diagnostic only.

Tested whether counting both castling rights separately makes the bot reluctant to castle. Candidate 3281d50 awards the existing middlegame rights bonus once per side. Forced root alternatives from the archived missed castles were searched to identical child depths 3 and 5. In the first long-clock case the parent changed from preferring the played alternative by 64 cp to preferring castling by 3 cp as depth increased. The other long-clock case still favored the played alternative by 51 cp at depth 5; the modified bonus narrowed this to 45. The short-clock case still favored the played move by 85 cp. The candidate changed none of the three depth-five rankings. Park it without allocating runners.

## 04:52 UTC draw-limit replication and passed-pawn experiment

Fresh long-clock replication 48467398237: 86/74/80 versus split, +8.69 [-24.65,+43.66]. Including the original screen: 123/99/106, +18.02 [-12.72,+47.97]. One parent time loss at ply 45 (591 ms, 99.992 ms throttled, 100.08 ms gap). The pair scored 2/2 for the candidate. Removing both games gives +5.84 for this replication. Candidate startup in the one-CPU arena: 255.5 ms, 66120 bytes, import peak 35128 KiB; match peak 104640512 bytes. No release change. Receipts and 24 sampled games preserved. Stockfish audited both players on the same 24 games at 0.5 s. Candidate: 14 verified losses of at least 100 cp in 319 sampled moves; parent: 9 in 318. Both had six middle-game flags, with five vs one late-game flags. This is a diagnostic sample with different positions per player.

The pawn evaluation counted every pawn on a passed file, including doubled rear pawns whose front pawn blocks them. New isolated candidate 6154cce restricts passed-pawn bonuses and king-distance terms to the leading pawn. Square-by-square reference agreed on 10000 side/structure combinations. In the 862-position historical audit, 32 evaluations changed (-56 to +18 cp); none changed in the 302-position qdraw sample. Release AST/bench, 12 selftests and validator passed, 65851 bytes and 17 timing warnings. Real-clock parent comparisons 48475578366 and 48475581669 cover 40/44 pairs at t661; both use the existing frozen split release and preserve the confirmation book.
