# T2-speed
chat: daf6      started: 2026-12-09 11:10 UTC      status: active
Scope: pure speed in my_bot/bot.py (docs/SPEED_PLAN.md): profile tools/bench.py, remove work without changing results.
Pass check: bench node count IDENTICAL, nodes/s up >= 2% (median of 5 runs vs the same main, same machine).
Base: main 6a1ea58. Taken over from chat 78cd in the swap the user asked for (ff309c5, e9f1bfc). Hands off (lanes.md
implementing / running / match-testing): lazy evaluation p1/lazyqs (B1), diagnostic build (A1), Time push / D1-086
(B1), C1b / C2 (B1). Any "planned" lanes.md row I build on is named here before I start.
Branches w/t2-<topic>, one idea each, never main.
## Pre-registered (before measuring)
Stack for every row: CPython 3.11.15 (uv), chess 1.11.2, this sandbox (1 vCPU Intel Xeon 2.3 GHz). Base: main f4d07ec
(bot.py last changed in 3be06ac). Speed = `python tools/bench.py --quiet` (depth 5), runs alternating base / branch.
- S0 calibration, no hypothesis | base only, 5 runs | median and min-max of nodes/s | none: sets the noise floor
- S1 SEE hoist (w/t2-see-hoist) | _c_see rebuilds the knight / king / pawn attackers and the target square's table
  rows at every exchange step (Core.attackers, ~2 per call; 24,695 calls in the depth-5 bench) and finds the least
  valuable attacker with a range loop; doing the fixed parts once per call and only the sliders per step gives the
  same values faster | (a) old vs new _c_see on every call reached in bench depth 5 and 6 and in fixed-depth-4
  searches of the first 40 starts of tools/books/chess960_tune.epd; (b) bench nodes at depth 5 and 6; (c) bench
  --selftest; (d) nodes/s, 5 runs each | (a) 0 mismatches; (b) identical; (c) all pass; (d) median >= +2.0%.
  Anything less is logged as a measured "no", not retuned
- S2 make / unmake locals (w/t2-make-locals) | Core.make / unmake re-read _SQ[f], _SQ[t], bb[c] and self.ep /
  self.half / self.castle several times per move (~73k makes and unmakes in the depth-5 bench); reading each once into
  a local gives the same board faster | same (b)-(d) as S1, plus (a') s3_parity.py --games 200 --seed 21 | (a') 0
  mismatches; (b) identical; (c) all pass; (d) median >= +2.0%; anything less is a measured "no"
## Trials (every one, failures too)
- (none yet)
## Ready for owners
- (none yet)
## Asks
- (none)
