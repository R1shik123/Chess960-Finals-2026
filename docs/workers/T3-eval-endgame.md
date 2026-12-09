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
- (none yet: every check is written here before it runs)
## Trials (every one, failures too)
- (none yet)
## Ready for owners
- (none yet)
## Asks
- (none)
