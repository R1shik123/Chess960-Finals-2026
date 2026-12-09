# T3-eval-endgame
chat: daf6      started: 2026-12-09 11:03 UTC      status: active
Scope: evaluation knowledge and endgame conversion. Either one lanes.md / MASTER_LIST.md item still marked "planned",
fitted first (PROTOCOL steps 1-2) and traced in tools/features.py so B2's Texel loop keeps parity, or conversion fixes
(tools/books/conversion_audit.epd, lone-king mates, 50-move / repetition / ply-200). Clocks 0.25 / 0.5 s (D1-085).
Pass check: `tools/tune.py --check` 2000/2000 flag on and off; fixed-node suites (conversion_audit, mistakes.epd, WAC)
before vs after; fit numbers on our own data (tuning starts + self-play only; never holdout starts or Stockfish labels).
Base: main eba76cd. Hands off (implementing / running / match-testing in lanes.md): lazy evaluation p1/lazyqs, CLOP
groups, the Texel loop (B2 / Ishan), Time push, C1b / C2 (B1). The row I build on is named here before I start.
Branches w/t3-<topic>, one idea each, never main.
## Pre-registered (before measuring)
- (none yet: every check is written here before it runs)
## Trials (every one, failures too)
- (none yet)
## Ready for owners
- (none yet)
## Asks
- (none)
