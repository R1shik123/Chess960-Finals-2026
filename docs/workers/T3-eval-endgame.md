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
## Trials (every one, failures too)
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
## Ready for owners
- (none yet)
## Asks
- (none)
