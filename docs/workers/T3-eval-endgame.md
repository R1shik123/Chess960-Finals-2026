# T3-eval-endgame
chat: 78cd      started: 2026-12-09 11:06 UTC      status: active
Scope: evaluation knowledge and endgame conversion: one lanes.md / MASTER_LIST.md item still marked "planned", fitted
first (PROTOCOL steps 1-2) and traced in tools/features.py so B2's Texel loop keeps parity; or conversion fixes
(tools/books/conversion_audit.epd, lone-king mates, 50-move / repetition / ply-200). Clocks 0.25 / 0.5 s (D1-085).
Pass check: `tools/tune.py --check` 2000/2000 flag on and off; fixed-node suites (conversion_audit, mistakes.epd, WAC)
before vs after; fit numbers on our own data (tuning starts + self-play only; never holdout starts or Stockfish labels).
Base: main 8bb80b9. Hands off (implementing / running / match-testing in lanes.md): lazy evaluation p1/lazyqs, CLOP
groups, the Texel loop (B2 / Ishan), Time push, C1b / C2 (B1); A1's open eval branches (p1/a1-evalpack*, p1/a1-mopup3,
p1/a1-stack-m3pq, p1/stack1-cb). The row I build on is named here before I start. Branches w/t3-<topic>, never main.
History: this chat held T2-speed (11:00-11:08 UTC, no trials) and swapped with chat daf6 at the user's request.
Data note: tools/books/conversion_audit.epd was built from the data-branch archive, whose runs use all 960 starts
(MANIFEST starts=all, so holdout starts too) and include Stockfish games. This chat uses it as a diagnostic only;
fits and choices use our own self-play on tuning starts (calib runs, YslStart in tools/books/starts_tune.txt).
## Pre-registered (before measuring)
- P1 OCB scale (lanes.md row "Evaluation knowledge: ... conversion", B1, planned). NOTE: this line was written at 11:27
  UTC, AFTER the fit run below (my error). The fit procedure was fixed in tools/t3/fit_scale.py before it ran and
  nothing was changed after seeing it; the gates G1-G4 are registered here before they run. | Hypothesis: in
  opposite-coloured-bishop endings with no other pieces, main's eval is overconfident; scaling the score by
  OCB_SCALE / 64 fitted on our own data calibrates it. | Setting: USE_OCB_SCALE on, OCB_SCALE 20 (fit-half argmin;
  never re-chosen). | Checks: G1 `tools/tune.py --check` 2000/2000 off and on (copy with the flag on); G2 bench nodes
  off and on; G3 WAC 300 at 10,000 nodes, on vs off; G4 current engine: from the first OCB-only position with
  |eval| >= 100 of each tuning-start self-play game, main vs main at 4,000 nodes a move to the game's 200-ply cap;
  favoured side's score vs sigmoid of its eval off / on. | Thresholds: G1 exact; G2 identical with the flag off;
  G3 <= 2 positions differ; G4 descriptive (a favoured score >= 0.70 means the 5-Dec labels look stale: reported,
  value unchanged).
- P1-fix (registered 11:42 UTC, before it runs). The 11:24 fit split games by index parity, which puts the two
  games of a pair from one start in opposite halves; the archive has 106 exact duplicate games (same start, same
  moves; 1,012 games share their first 40 plies), e.g. c5-x4 games 23 / 24 reach the same OCB position. So that
  validation was not independent. Corrected procedure: drop exact duplicate games; split by YslStart parity (even
  starts fit, odd starts validate); OCB_SCALE = argmin on the even-start half over the same grid 8..64 step 4; report
  the odd-start half. If the argmin differs from 20 the branch takes the corrected value; if the odd-start half is
  not better than 64 (off), OCB is a measured "no". G4 playouts are reported on unique start positions only.
- P2 Texel parity for the Thursday freeze candidates (T3: "traced in tools/features.py so B2's loop keeps parity";
  registered 12:03 UTC, before the change). | Hypothesis: main's features.py does not trace A1's mop-up part 3 or the
  eval pack, so B2's loop would stop on parity if m3 / m3-pack / m3-pack-eq is merged (as round 7 did on Stack-1):
  `python tools/tune.py --check` on today's p1/a1-mopup3 bot.py gives 1970/2000, on p1/a1-stack-m3pq 281/2000. |
  Setting: tools/features.py only, no bot.py change; terms read from the bot (USE_LOWMOB / LOWMOB_*, USE_SAFE_CHECKS
  / SAFE_CHECK_*, USE_EARLYQ / EARLYQ; mop-up 3 when the bot defines _mop_material) and added as fixed offsets (not
  fitted); mop-up-3 positions (pawnless lone king) marked drop, since their score no longer depends on W. | Check:
  tune.py --check on main; p1/a1-mopup3; main + mopup3 + evalpack-eq with the three switches on together and each
  alone; p1/a1-stack-m3pq; `tools/tune.py --selftest`. | Threshold: 2000/2000 everywhere; main unchanged.
- P1b OCB refit on today's-engine labels (registered 12:13 UTC, before it runs). Why: G4 and the extra Brier
  showed the 5-Dec game results understate how often today's engine converts OCB-only endings, so P1-fix's 12 would
  overcorrect. | Data: deduped tuning-start archive games; OCB-only positions at ply >= 20, ply = 0 mod 10, not in
  check, |eval| >= 50 (flag off), at most 3 per game (113 positions, 43 games; even starts 46, odd 67). Label: today's
  engine on both sides (bot.py of w/t3-ocb-scale, flag off), NODE_LIMIT 8,000 a move (about 0.25 s here), played to
  the game's own 200-ply cap with the arena's draw rules. | Fit: OCB_SCALE grid 8..64 step 4, game-weighted Brier, K
  0.00480 (P1-fix), argmin on the even-start half. | Decision: if the odd-start Brier at that value is below the one
  at 64 (off), the branch takes the value and goes to the owners with SPRT commands; otherwise OCB is a measured
  "no" and the branch is parked. No other variants.
- P4 pawnless small-material scale (lanes.md row "Evaluation knowledge ... conversion"; registered 13:02 UTC,
  before it runs). | Hypothesis: with no pawns on the board, both sides holding a piece and nominal material (N 3,
  B 3, R 5, Q 9) within 3 pawns, main's eval is overconfident (11:20 MEASURE: 0.683 vs 0.839, 63 games); scaling by
  PAWNLESS_SCALE / 64 fitted on today's-engine labels calibrates it. | Setting: USE_PAWNLESS_SCALE off by default,
  applied after A8 and after the OCB scale, traced in features.py; branch w/t3-pawnless stacked on w/t3-ocb. | Data,
  labels, fit: P1b's pipeline with --cls pawnless: 99 positions / 46 games (even starts 49, odd 50), today's engine on
  both sides at 8,000 nodes, grid 8..64 step 4, K 0.00480, argmin on even starts. | Decision: odd-start Brier at the
  argmin below off (64) -> the w/t3-ocb gates (tune.py --check off / on, class and archive parity, bench off / on,
  WAC on = off within 2, release build) -> ready with SPRT commands; otherwise a measured "no".
- P5 passed-pawn races, rule of the square (lanes.md row "Evaluation knowledge: ... passed-pawn races"; registered
  13:29 UTC, before it runs). | Hypothesis: in pure pawn endings a passed pawn the enemy king cannot catch is
  undervalued (11:20 data, old labels: that side scored 0.921 vs sigmoid 0.781, 74 games); an eg bonus SQUARE_BONUS
  for the side that ALONE has such a passer, fitted on today's-engine labels, calibrates it. | Rule: passer from A4;
  moves to queen = ranks to go (5 from the 2nd rank), +1 if any piece stands on its path; uncatchable if the enemy
  king's distance to the queening square, minus 1 when the enemy is to move, exceeds that. Both sides or neither:
  no bonus. | Setting: USE_SQUARE off by default, applied with the A4 passer terms only with no knights, bishops,
  rooks or queens on the board, both kings present, standard boards; traced in features.py (eg offset); branch
  w/t3-square stacked on w/t3-pawnless. | Data: deduped tuning-start archive games, firing positions at ply >= 20,
  ply = 0 mod 4, not in check, at most 3 per game (156 positions / 119 games; even starts 68, odd 88); labels from
  today's engine on both sides at 8,000 nodes to the 200-ply cap. | Fit: SQUARE_BONUS 0..600 step 50 (0 = off),
  game-weighted Brier, K 0.00480, argmin on even starts. | Decision: odd-start Brier at the argmin below the value at
  0 -> P4's gates -> ready with SPRT commands; otherwise a measured "no".
- P6 "the side ahead has no pawns" scale (lanes.md row "Evaluation knowledge ... conversion"; registered
  23:11 UTC, before it runs; for after the freeze: it cannot be farm-tested before Friday). | Hypothesis: when
  the side the score favours has no pawns, has a piece, and the other side has pawns, main's eval is overconfident
  (measured 23:11 UTC, old labels, first position per game at |eval| >= 150: strong side 0.618 / 0.663 / 0.863
  vs sigmoid 0.725 / 0.803 / 0.960 for a nominal piece edge <= 3 / <= 5 / > 5; 17 / 43 / 160 games); NOPAWN_SCALE / 64
  fitted on today's-engine labels calibrates it. | Setting: USE_NOPAWN_SCALE off by default, applied after A8 and
  the OCB and pawnless scales (strong side = the score's sign), traced in features.py; branch w/t3-nopawn stacked on
  w/t3-pawnless-r. Collision check: no branch has such a term (A1's mop-up 3 is the lone-king case). | Data, labels,
  fit: P4's pipeline with this class: 168 positions / 113 games (even starts 83, odd 85), ply = 0 mod 10, |eval| >=
  50, cap 3; today's engine at 8,000 nodes; grid 8..64 step 4; K 0.00480; argmin on even starts. | Decision: odd-start
  Brier at the argmin below off (64) -> P4's gates -> ready entry; otherwise a measured "no".
## Trials (every one, failures too)
- 2026-12-09 11:53 UTC w/t3-ocb-scale@428ff65 `python tools/t3/fit_scale.py` (P1-fix, --split start) -> 3,383
  positions / 50 games (fit 20 even-start games, validation 30 odd-start), K 0.00480; fit-half argmin 12 (0.09709);
  validation half 0.07599 (off) -> 0.05762 at 12 (its own min 0.05568 at 20); parity 3383/3383 -> OCB_SCALE 12 per
  P1-fix. `--split index` reproduces the 11:24 numbers exactly. G1-G3 above ran at 20, not yet at 12.
- 2026-12-09 12:05 UTC same, G4 `python tools/t3/playout.py` (47 starts, 42 unique; today's engine both sides, flag
  off, 4,000 nodes a move) -> favoured side 0.655 (60% draws) vs 0.536 in the original 5-Dec games; sigmoid of its
  eval off 0.724, on (12) 0.547. Extra, not pre-registered: Brier vs the playout results off 0.0727, on 0.0847 ->
  today's engine converts these endings more often than the 5-Dec engines whose results the fit used, and at 12 the
  eval underrates them. Verdict: OCB HELD BACK (not offered for an SPRT); back to measurement with today's-engine
  labels if time is left.
- 2026-12-09 12:10 UTC main 78a7ef0 diagnostic: `python tools/tune.py --check <bot.py of p1/a1-mopup3 2d423ac>` ->
  1970/2000; `... <p1/a1-stack-m3pq d4e23ec>` -> 281/2000 (first mismatches: mop-up 3 on 8/3bk3/7r/8/8/5n2/K7/8,
  the pack on br2nqnb/...) -> P2.
- 2026-12-09 11:20 UTC main e9f1bfc (same code on w/t3-ocb-scale@289a3fb), exploratory MEASURE:
  `python tools/t3/endgame_classes.py` -> 2,340 tuning-start self-play games (data-branch calib runs); favoured side's
  score vs sigmoid(0.00533 x |eval|), first position per game with |eval| >= 150: OCB only 0.544 vs 0.776 (45 g, 69%
  draws); pawnless diff <= 300 0.683 vs 0.839 (63 g); pawnless diff > 300 0.874 vs 0.985 (131 g); OCB + equal R/Q
  0.716 vs 0.749 (197 g); rook ending 0.783 vs 0.785 (267 g); pawn ending 0.859 vs 0.814 (230 g) -> overconfident:
  OCB only and small pawnless; underconfident: pawn endings.
- 2026-12-09 11:22 UTC same, diagnostic: `python tools/t3/cap_draws.py` -> 239 / 2,340 games are 200-ply draws; at
  ply 199: 115 level, 55 lone king (A1's mop-up lane), 41 strong side with pawns, 22 strong side without pawns, 6 OCB.
  `python tools/t3/cap_draws.py --sf` (diagnostic only) -> vs SF1320 / ladder-1400 we score 0.912 / 0.906 with 1 / 3
  cap draws while >= +3 material -> no separate ply-200 item from this chat.
- 2026-12-09 11:24 UTC w/t3-ocb-scale@30cc3ce `python tools/t3/fit_scale.py` -> 3,383 OCB-only positions / 50 games
  (fit half 23 g, validation half 27 g), K 0.00485 (flag off, 57,079 positions); game-weighted Brier, fit half
  0.10464 at 64 (off) -> 0.07671 at 20 (argmin); validation half 0.09470 -> 0.06973 at 20 (its own min 0.06934 at
  16); parity exact_eval == evaluate 3383/3383 at 20 -> OCB_SCALE 20.
- 2026-12-09 12:08 UTC w/t3-pack-parity@b22813a (tools only) `python tools/tune.py --check <bot>` -> 2000/2000 on
  main; on p1/a1-mopup3 (main's features.py: 1970); on p1/a1-stack-m3pq (281); on main + p1/a1-mopup3 +
  p1/a1-evalpack-eq@c541056 (octopus merge, b16fa0a) with USE_SAFE_CHECKS + USE_LOWMOB + USE_EARLYQ on (283), with
  each alone, and with all off -> P2 threshold met. `python tools/tune.py --selftest` -> holdout MSE 0.001378 ->
  0.000003, correlation 0.979 (as on main).
- 2026-12-09 12:10 UTC same, real positions: `python tools/t3/parity_archive.py --bot <bot> --step 5` -> 55,176 /
  55,176 on the full candidate above (main's features.py: 11,329 / 55,176), on mop-up 3 alone and on main.
- 2026-12-09 12:52 UTC w/t3-ocb-scale@20460c9 `python tools/t3/relabel_fit.py play` (113 positions, today's engine,
  8,000 nodes a move) then `... fit` -> 76% draws; fit half (18 games, even starts) argmin 32 (0.05670; off 0.06599);
  validation (25 games, odd starts) 0.06421 (off) -> 0.04561 at 32 (its own min 0.04454 at 24) -> P1b rule met:
  OCB_SCALE 32. Labels committed as tools/t3/labels/relabel-ocb.jsonl (`fit --out` that file reproduces exactly).
- 2026-12-09 12:59 UTC w/t3-ocb@d0e4a9a (OCB_SCALE 32, stacked on w/t3-pack-parity), gates: `python tools/tune.py
  --check` 2000/2000 off and on; the m3pq stack and main + mopup3 + evalpack-eq still 2000/2000; `python
  tools/t3/parity_archive.py --bot <flag-on copy>` 55,176/55,176; every OCB-only archive position 3,556/3,556;
  `python tools/bench.py` 80642 nodes off and on (nodes/s 46-49k both, noise); WAC 219/300 at 10,000 nodes on = off
  position by position; `python tools/release_build.py --src <flag-on copy>` 63,682 bytes, all gates OK -> pass.
- 2026-12-09 13:20 UTC w/t3-pawnless@3d7720e `python tools/t3/relabel_fit.py play --cls pawnless --flag
  USE_PAWNLESS_SCALE --param PAWNLESS_SCALE --out runs/t3/relabel-pawnless.jsonl`, then `fit` (same options) -> 99
  positions, 90% draws; fit half (23 games, even starts) argmin 24 (0.02794; off 0.04941); validation (23 games, odd
  starts) 0.08318 (off) -> 0.04141 at 24 (its own min 0.03699 at 8) -> P4 rule met: PAWNLESS_SCALE 24. Labels:
  tools/t3/labels/relabel-pawnless.jsonl (`fit --out` that file reproduces exactly).
- 2026-12-09 13:26 UTC w/t3-pawnless@bd5757a (PAWNLESS_SCALE 24), gates: `tools/tune.py --check` 2000/2000 off and
  on, and with both T3 scales on; candidates m3pq and main + mopup3 + evalpack-eq still 2000/2000;
  `tools/t3/parity_archive.py` 55,176/55,176 (pawnless on; both on); every pawnless-small archive position
  5,713/5,713; bench 80642 off and on; WAC 219/300 on = off position by position; `tools/release_build.py --src
  <flag-on copy>` 64,082 bytes, all gates OK -> pass.
- 2026-12-09 13:38 UTC w/t3-square@d7689e5 `python tools/t3/relabel_fit.py play --cls square --flag USE_SQUARE
  --param SQUARE_BONUS --every 4 --min 0 --cap 3 --out runs/t3/relabel-square.jsonl`, then `fit` (same options,
  --grid 0,50,...,600 --off 0) -> 156 positions, 10% draws; fit half (53 games, even starts) argmin 350 (0.02672;
  off 0.05491); validation (66 games, odd starts) 0.05553 (off) -> 0.02988 at 350 (its own min also 350) -> P5 rule
  met: SQUARE_BONUS 350. Labels: tools/t3/labels/relabel-square.jsonl.
- 2026-12-09 16:17 UTC w/t3-square@aceedd9 (SQUARE_BONUS 350), gates: tune.py --check 2000/2000 off, on, and with
  all three T3 terms on; 3,667/3,667 pure pawn-ending and 55,176/55,176 archive positions exact; bench 80642 off,
  80643 on; WAC 219/300 on = off position by position; release build 64,800 bytes, all gates OK -> pass.
- 2026-12-09 16:22 UTC main moved (time10 merged at 926fa97; A1 rebuilt the freeze list at 60c440e: the pack is out,
  mop-up 3 is in every candidate, corner bishop in two). Rebased everything on main 2df965a: w/t3-parity@9d17c2d =
  P2 + corner-bishop tracing; w/t3-ocb-r@8e33cfb, w/t3-pawnless-r@3c0bba3, w/t3-square-r@32bd75b stacked on it (the
  old branches stay for the trial record). `python tools/tune.py --check <candidate bot.py>` on the five built
  candidates: m3, m3-spd, m3-spd-ec 2000/2000 (main's features.py: 1970); m3-spd-cb, m3-spd-cb-ec 2000/2000 (main's:
  1793); parity_archive on m3-spd-cb-ec 55,176/55,176. On the rebased stack head: tune.py --check 2000/2000 off and
  with each T3 flag and all three on; bench 80642 off, OCB 80642, pawnless 80642, square 80643, all 80643; release
  build with all three on 64,799 bytes, all gates OK (time10 timing WARNs accepted by design).
- 2026-12-09 16:33 UTC COLLISION, P5 WITHDRAWN: A1 pushed the same idea, with the same switch names, at 12:49 UTC:
  p1/a1-nmpev-square@aeaa903 (also in p1/a1-tune05), USE_SQUARE / SQUARE_BONUS 500 via _unstoppable(); B1's notes
  list "square-025 [-10,0] (USE_SQUARE) on aeaa903" launched 12:54 UTC. My P5 started 13:29 without seeing it (my
  branch check grepped OCB / pawnless terms, not "square"). A1's version stands; w/t3-square and w/t3-square-r must
  not be merged (same names). If useful to A1: tools/t3/labels/relabel-square.jsonl (156 positions, today's engine at
  8,000 nodes) put the best bonus for MY rule at 350 (validation 0.05553 -> 0.02988); A1's rule differs (defender
  with king + pawns only, clear path, first-to-promote when both), so the number does not transfer as is.
  `git grep -n -i -E 'OCB|PAWNLESS|opposite.col|drawish|unstoppable|USE_SQUARE' <every origin branch> -- my_bot/bot.py`
  finds no other collision (A1's mop-up 3 is the lone-king case; the pawnless scale needs a piece on each side).
- 2026-12-09 21:06 UTC w/t3-parity@b5956e5: features.py also mirrors A1's rule of the square (USE_SQUARE with
  _unstoppable, p1/a1-nmpev-square), in case it is merged. `python tools/tune.py --check <bot>` -> A1's branch with
  USE_SQUARE on 2000/2000 (main's features.py: 1756); m3-spd-cb-ec + A1's square, both on, 2000/2000 (main's: 1552);
  m3, m3-spd, m3-spd-cb, m3-spd-ec, m3-spd-cb-ec and main still 2000/2000; `python tools/t3/parity_archive.py --bot
  <m3-spd-cb-ec + square>` 55,176/55,176 -> pass.
- 2026-12-09 23:09 UTC w/t3-parity@b5956e5 on the realigned finalist (freeze_candidates.txt @8d597a7): m3-spd-x =
  main 7dc0200 + p1/a1-mopup3 + p1/a1-speedstack + p1/a1-cbishop + p1/a1-nmpev-square, with every optional switch of
  B1's finalist command on (USE_CORNER_BISHOP, NMP_EVAL_DIV 200, USE_SQUARE, W:TEMPO 14), also + p1/a1-lazy-r2:
  `python tools/tune.py --check <bot>` 2000/2000 all off, all on, all on + lazy (main's features.py: 1970 off, 1552
  on); `python tools/t3/parity_archive.py --bot <all on + lazy>` 55,176/55,176 -> the finalist keeps Texel parity
  only with w/t3-parity.
- 2026-12-09 23:09 UTC diagnostic for A1's USE_SQUARE (no decision): its rule fires on 155 of the 156 T3 P5
  positions (tools/t3/labels/relabel-square.jsonl on w/t3-square-r, labels from today's engine at 8,000 nodes);
  game-weighted Brier, all 156: off 0.05525, A1's 500 0.02932, 350 0.02753, 700 0.03563 (350 is biased low: it was
  chosen on half of these positions). Independent support for A1's term; code read: matches the rule of the square
  (defender king + pawns only, clear path, defender's tempo, first to promote when both).
- 2026-12-09 23:22 UTC w/t3-nopawn@8cb4b10 `python tools/t3/relabel_fit.py play --cls nopawn --flag
  USE_NOPAWN_SCALE --param NOPAWN_SCALE --every 10 --min 50 --cap 3 --out runs/t3/relabel-nopawn.jsonl`, then `fit`
  (same options) -> 168 positions, 33% draws; fit half (56 games, even starts) argmin 40 (0.03605; off 0.04228);
  validation (57 games, odd starts) 0.03566 (off) -> 0.03140 at 40 (its own min 0.03139 at 44) -> P6 rule met:
  NOPAWN_SCALE 40. Labels: tools/t3/labels/relabel-nopawn.jsonl.
- 2026-12-09 23:35 UTC w/t3-nopawn@74cc966 (NOPAWN_SCALE 40; latest w/t3-parity merged in), gates: tune.py --check
  2000/2000 off, on, with the OCB + pawnless + nopawn scales on, and on the finalist m3-spd-x with all its switches
  + lazy; 16,237/16,237 class positions and 55,176/55,176 archive positions exact; bench 80642 off and on; WAC
  219/300 on = off position by position; release build with it on 64,336 bytes, all gates OK -> pass.
## Ready for owners
- B2 / A2 / B1: w/t3-parity@b5956e5 (tools only, bot.py untouched; replaces w/t3-pack-parity): tools/features.py
  traces mop-up part 3, the corner bishop and A1's rule of the square, i.e. the finalist m3-spd-x with any of its
  switches (plus the dropped pack terms), as fixed offsets read from the bot. Without it tools/loop_round.py's parity gate stops the
  Texel loop after the freeze merge (1970/2000 with the switches off, 1552/2000 with all on). Evidence: the 16:22, 21:06 and 23:09 trials. Decision test: none (no
  play change); merge it with the chosen candidate, then `python tools/tune.py --check my_bot` must read 2000/2000.
- B1: two endgame scales, one flag each, off by default, fitted on today's-engine playout labels from tuning-start
  self-play, stacked on w/t3-parity. Test each flag on the stack head w/t3-pawnless-r@3c0bba3 (the other stays off):
  `python tools/farm/farm.py run --name t3-<x>-025 --a my_bot --b my_bot --a-opt <FLAG>=1 --b-opt <FLAG>=0 --st 0.25
  --ts 2 --actions --only '' --actions-shards 6 --actions-conc 2 --starts holdout --nps-ref 29000
  --ref 3c0bba3fa1c4506772f07b7adc3857f4895bf443 --save-pgn --elo0 0 --elo1 10`, then the same at --st 0.5 with
  --elo0 -10 --elo1 0.
  1. USE_PAWNLESS_SCALE (24/64): no pawns, a piece each, nominal material within 3 pawns. Validation Brier 0.08318 ->
     0.04141 (99 positions, 46 games). Bench 80642 on and off.
  2. USE_OCB_SCALE (32/64): one bishop each on opposite colours and only pawns besides. 0.06421 -> 0.04561 (113
     positions, 43 games). Bench 80642 on and off.
  Risk: both classes are rare (about 2% of our games each), so an SPRT may run long; small label sets.
- B1 / after the freeze (not testable before Friday): w/t3-nopawn@74cc966 (stacked on w/t3-pawnless-r + the latest
  w/t3-parity): USE_NOPAWN_SCALE, NOPAWN_SCALE 40/64: when the side the score favours has no pawns but a piece and
  the other side has pawns (R v pawns, Q v R + P, ...), the score is multiplied by 40/64. Validation Brier 0.03566 ->
  0.03140 (168 positions, 113 games, today's-engine labels); bench 80642 on and off. Decision test: the command
  above with --a-opt USE_NOPAWN_SCALE=1 --b-opt USE_NOPAWN_SCALE=0 --ref 74cc966156b5282ba148d08b2eaf452444bab6d0.
  Risk: smaller calibration gain than the other two (12%), class in ~5% of our games.
## Asks
- user: relay w/t3-parity to B1 / B2 so it lands with the freeze candidate (w/t3-pack-parity is superseded).
- user: tell A1 that T3's P5 duplicated p1/a1-nmpev-square's USE_SQUARE and is withdrawn (labels offered above).
- user / B1: the two T3 scale SPRTs above, if farm time allows before Friday 06:00 IST.
