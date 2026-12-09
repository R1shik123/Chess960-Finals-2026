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
- S3 gen dispatch (w/t2-gen-loops; added 11:45 UTC after S2, before measuring it) | Core.gen picks each piece's
  attacks through an if/elif chain on the piece type, applies `tgt if pt == 6 else piece_targets` per piece and
  rebuilds its two pawn-capture (shift, direction) pairs from conditional expressions on every call (23,963 calls in
  the depth-5 bench); one loop per piece type in the same order, and the pawn shifts written out per colour, give the
  same list in the same order faster | (a) old vs new Core.gen on every call in bench d5 / d6 and 40 tuning starts at
  d4: same moves, same order; (a') s3_parity.py --games 200 --seed 22; (b)-(d) as S1 | (a) and (a') 0 mismatches;
  (b) identical; (c) all pass; (d) median >= +2.0%; anything less is a measured "no"
- S3b in-game speed of S3, informational, NOT a gate (added 12:1x UTC after S3 passed, before measuring this) | the
  bench's +2.07% should also show in timed moves | 100 positions from base self-play on the first 25 tuning starts
  (plies 10 / 20 / 30 / 40, NODE_LIMIT 1000), get_move at 0.25 s, one imported bot per side, base and S3 alternating
  per position, 3 rounds (tools/t2_game_nodes.py) | total nodes per round and per-position paired ratio (median) |
  reported whatever it shows; under +1% would mean the bench gain may not carry into games (B1 decides)
- S4 attacked pre-filter (w/t2-attacked-filter; added 12:1x UTC, before measuring it) | Core.attacked builds the
  occupancy and does both slider table lookups even when no enemy bishop / rook / queen stands on an empty-board line
  through the square (89,081 calls in the depth-5 bench); testing empty-board alignment first and building the
  occupancy only when a slider is aligned gives the same answers faster | (a) old vs new Core.attacked on every call in
  bench d5 / d6 and 40 tuning starts at d4; (a') s3_parity.py --games 200 --seed 23; (b)-(d) as S1 | (a) and (a') 0
  mismatches; (b) identical; (c) all pass; (d) median >= +2.0% (expected well under: small single items are logged
  so B1 has per-item numbers if bundling is allowed); anything less is a measured "no"
- S3c gen-loops on A1's freeze stack, informational, NOT a gate (added 12:36 UTC, before measuring) | gen-loops
  merges cleanly onto A1's m3-pack-eq candidate (a1-stack.sh's `merge --no-ff`) and keeps its tree | stack = main
  + origin/p1/a1-mopup3 (2d423ac) + origin/p1/a1-evalpack-eq (c541056) with USE_SAFE_CHECKS / USE_LOWMOB / USE_EARLYQ
  on, with vs without origin/w/t2-gen-loops; bench nodes d5 / d6, then `tools/t2_ab_bench.py --runs 5` with those
  --opt switches | nodes identical; speed reported whatever it shows
- S5 scan_forward inline (w/t2-scan-inline; added 13:02 UTC, before measuring it) | Core.pins, Core._castles and
  _c_check_geo walk bitboards with python-chess's scan_forward generator (13,359 pins and 4,402 check_geo calls in the
  depth-5 bench, plus every gen call with castling rights); inline `b & -b` loops in the same ascending order give the
  same results faster | (a) old vs new pins / _castles / _c_check_geo on every call in bench d5 / d6 and 40 tuning
  starts at d4; (a') s3_parity.py --games 200 --seed 24; (b)-(d) as S1 | (a) and (a') 0 mismatches; (b) identical;
  (c) all pass; (d) median >= +2.0% (expected well under); anything less is a measured "no"
- S6 attackers pre-filter (w/t2-attackers-filter; added 13:08 UTC, before measuring it) | Core.attackers (52,983 calls
  in the depth-5 bench, mostly from SEE) does both slider table lookups even when no slider of that colour is on an
  empty-board line through the square; S4's alignment test, applied here, gives the same sets faster | (a) old vs new
  Core.attackers on every call in bench d5 / d6 and 40 tuning starts at d4; (a') s3_parity.py --games 200 --seed 25;
  (b)-(d) as S1 | (a) and (a') 0 mismatches (a mismatch that main shows too is reported, not counted); (b) identical;
  (c) all pass; (d) median >= +2.0% (expected well under); anything less is a measured "no"
- S6b / S6c, informational, NOT gates (added 13:13 UTC after S6 passed, before measuring these) | S6's gain should hold
  in timed moves and on A1's m3-pack-eq candidate | S6b: `tools/t2_game_nodes.py <base> <S6> --starts 25 --time 0.25
  --rounds 3` (as S3b); S6c: the S3c stack (origin/main b8e080a + p1/a1-mopup3 + p1/a1-evalpack-eq, switches on) with
  vs without w/t2-attackers-filter merged by a1-stack.sh's merge, nodes d5 / d6, then `t2_ab_bench.py --runs 5 --opt`
  | pooled and median ratios; nodes identical, merge clean; speed reported whatever it shows
- S7 bundle make-locals + attacked-filter (w/t2-bundle-ma; added 13:23 UTC, before measuring it). An EXCEPTION to one
  idea per branch, approved by the user (Ishan) in chat at 13:23 UTC; both parts already measured under the bar alone
  (S2 +1.13%, S4 +1.83%), so this tests the pair as one change and the owners decide whether a bundle is acceptable at
  all | the two are independent identical-tree Core changes (make / unmake locals; attacked's alignment pre-filter)
  and together give >= +2.0% | branch = f4d07ec + cherry-picks of 3b632b1 and ca82c6a; (a) the cherry-picks apply
  cleanly and the bundle's bot.py diff is exactly the sum of the two; (a') s3_parity.py --games 200 --seed 26; (b)
  bench nodes d5 / d6; (c) selftest; (d) `t2_ab_bench.py --runs 5` | (a) and (a') 0 mismatches (a mismatch main also
  shows is reported, not counted); (b) identical; (c) all pass; (d) median >= +2.0%; anything less is a measured "no".
  Informational, not gates: S7b timed moves (t2_game_nodes.py, as S3b) and S7c on A1's m3-pack-eq stack (as S3c)
- S8 bundle of all four Core speed changes (w/t2-bundle-all; added 13:32 UTC, before measuring it). Exception to one
  idea per branch, approved by the user in chat at 13:32 UTC; the owners decide whether a bundle is acceptable | S2
  make-locals + S3 gen-loops + S4 attacked-filter + S6 attackers-filter are independent identical-tree changes; together
  they clear the noise | branch = f4d07ec + cherry-picks of 3b632b1, 5e5c6a9, ca82c6a, 6d8f299 (S4 and S6 both add
  the _DLINE / _RLINE tables: kept once); (a) the bundle's bot.py diff = the union of the four parts; old vs new on
  every call with t2_gen_equiv / t2_attacked_equiv / t2_attackers_equiv (base = main); (a') s3_parity.py --games 200
  --seed 27; (b) bench nodes d5 / d6; (c) selftest; (d) `t2_ab_bench.py --runs 5` | (a) 0 mismatches; (a') 0 new
  mismatches (one main also shows is reported, not counted); (b) identical; (c) all pass; (d) median >= +2.0%;
  anything less is a measured "no". Informational: S8b timed moves (t2_game_nodes.py) and S8c on A1's m3-pack-eq stack
- S8d / S8e, informational, NOT gates (added 21:04 UTC, before running them) | S8's gain holds at the Round 2 clock, and
  it plays normal games | S8d: `t2_game_nodes.py <base> <S8> --starts 25 --time 0.5 --rounds 2`; S8e: 6 local games S8
  vs main at 0.25 s from tuning starts 101-103 (colours swapped, fresh bots per game, max 120 plies;
  tools/t2_smoke.py) | S8d pooled and median ratios; S8e crashes, illegal moves, moves over 0.25 s and the slowest
  move, per side. Never read as Elo
- S8f timing tails, informational, NOT a gate (added 21:13 UTC after S8e showed new's slowest move 0.280 s vs base
  0.271 s, before measuring this) | the bundle does not lengthen the slowest moves (faster nodes should if anything
  make the node-count time checks finer) | the S8b positions at 0.25 s, current main vs main + S8, order alternating,
  3 rounds, wall time of each get_move call (board copied outside the timing) | p50 / p99 / max and moves over 0.265
  s per side, paired; reported whatever it shows
- S8g more timing-tail samples, informational (added 21:17 UTC after S8f, before running it) | as S8f, with
  starts 26-50 of chess960_tune.epd for fresh positions: two batches of 3 rounds | per side: moves over 0.265 s,
  p99, max; pooled with S8f; reported whatever it shows
- S9 attackers-filter on top of A1's TESTED speed stack, informational for B1 (added 23:07 UTC, before measuring it;
  A1 put p1/a1-speedstack f00e797 = S2 + S3 + S4 in the freeze list at 22:13 UTC instead of the untested S8 superset)
  | S6 still adds speed on top of the tested stack | base = main + p1/a1-speedstack, new = that + w/t2-attackers-filter,
  both merged as a1-stack.sh does; bench nodes d5; `t2_ab_bench.py --runs 5`; `t2_game_nodes.py --time 0.25 --rounds 3`
  | nodes identical; speed reported whatever it shows; B1 decides whether S6 is worth its own non-regression test
## Trials (every one, failures too)
Tooling on branch w/t2-tools@994e655: tools/t2_ab_bench.py (alternating bench A/B) and tools/t2_see_equiv.py.
- 2026-12-09 11:2x UTC S0 main@f4d07ec `python tools/bench.py --quiet` x5 -> 61051 60978 59224 54509 58429 nodes/s,
  median 59224 (min 54509, max 61051), 80642 nodes every run -> single runs spread -8% / +3%: +2% is near the floor
- 2026-12-09 11:3x UTC S1 w/t2-see-hoist@e9ad59c vs main@f4d07ec -> (a) `python tools/t2_see_equiv.py <base> <new>`:
  97,838 SEE calls (bench d5 24,695, d6 50,617, 40 tuning starts d4 22,526), 0 mismatches (rerun 11:35 UTC, same);
  (b) bench nodes d5 80642 / d6 167871, both identical to main; (c) `tools/bench.py --selftest` 12/12;
  (d) 5 alternating runs base/new: 60915/62465 63828/63584 63394/63796 63711/63807 64289/63664 -> medians 63711 vs
  63664 = -0.07% (paired +2.5 -0.4 +0.6 +0.2 -1.0%) -> measured NO (< +2.0%); not retuned, branch kept for the record
- 2026-12-09 11:1x-11:4x UTC E1 exploratory profile, main@f4d07ec, no hypothesis | w/t2-tools@845f01b:
  `python tools/t2_calls.py evaluate _mobility Core.make Core.unmake Core.gen Core.attacked _c_see _c_order
  _c_insufficient` -> 80642 nodes; calls 35763 / 71526 / 72806 / 73041 / 23963 / 89081 / 24695 / 8594 / 80508;
  py-spy + `tools/t2_spy_summary.py` (3,389 samples): self _mobility 13.8%, evaluate 13.0%, _c_negamax 10.1%, make
  9.1%, gen 8.8%, attacked 6.4%, unmake 5.0%, _c_qs 4.6%, _c_see 4.2%; inclusive qsearch 60.8%, evaluate 35.8%;
  `tools/t2_eval_repeats.py`: 1,497 of 35,763 evaluate calls (4.2%) repeat a position, so an eval cache can't pay.
  cProfile is unusable here (0.67 s of 2.80 s attributed, calls undercounted ~8x)
- 2026-12-09 11:4x UTC S2 w/t2-make-locals@3b632b1 vs main@f4d07ec -> (a') `python tools/s3_parity.py --games 200
  --seed 21`: 23,828 plies, 23,828 evals, 22,215 SEE captures, 0 mismatches, fixed-depth-5 best move 181/200 (main:
  identical summary); (b) bench nodes d5 80642 / d6 167871, identical; (c) selftest 12/12; (d) `python
  tools/t2_ab_bench.py <base> <new> --runs 5`: 59710/62088 62513/65290 63770/63822 63111/64520 63258/62786 ->
  medians 63111 vs 63822 = +1.13% (paired +4.0 +4.4 +0.1 +2.2 -0.7%) -> measured NO (< +2.0%), the only positive
  item so far; not retuned
- 2026-12-09 11:5x UTC S3 w/t2-gen-loops@5e5c6a9 vs main@f4d07ec -> (a) `python tools/t2_gen_equiv.py <base> <new>`
  (w/t2-tools@347f7bf): 119,974 gen calls, 1,152,735 moves, 0 mismatches (same moves, same order); (a')
  `tools/s3_parity.py --games 200 --seed 22`: 23,618 plies, 0 mismatches, best move 173/200 (main: identical);
  (b) bench nodes d5 80642 / d6 167871 identical; (c) selftest 12/12; (d) `tools/t2_ab_bench.py --runs 5`:
  64089/65681 64249/65460 58895/65495 64131/64034 64538/64848 -> medians 64131 vs 65460 = +2.07% (paired +2.5 +1.9
  +11.2 -0.2 +0.5%; base run 3 a slow outlier) -> PASS at the threshold. Extra: check_bot 1 FAIL = the source-size
  line (main has the same FAIL); `tools/release_build.py`: 63,845 bytes, every gate OK (check_bot 0 FAIL 0 WARN)
- 2026-12-09 12:1x UTC S3b (informational) w/t2-gen-loops@5e5c6a9 vs main@f4d07ec -> `python tools/t2_game_nodes.py
  <base> <new> --starts 25 --time 0.25 --rounds 3` (w/t2-tools@9d2b283): 100 positions; nodes per round base/new
  1284480/1295719 (+0.87%), 1191916/1228447 (+3.06%), 1139938/1172858 (+2.89%); pooled +2.23%; median per-position
  ratio over 300 pairs +1.22% -> the bench gain carries into timed moves at about the same size (above the +1% line)
- 2026-12-09 12:1x UTC S4 w/t2-attacked-filter@ca82c6a vs main@f4d07ec -> (a) `python tools/t2_attacked_equiv.py <base>
  <new>` (w/t2-tools@3162e4a): 380,965 attacked calls, 0 mismatches; (a') `s3_parity.py --games 200 --seed 23`:
  23,338 plies, 0 mismatches; (b) bench nodes d5 80642 / d6 167871 identical; (c) selftest 12/12; (d)
  `tools/t2_ab_bench.py --runs 5`: 64065/65270 64330/65628 63568/65142 64489/65239 63833/64909 -> medians 64065 vs
  65239 = +1.83% (paired +1.9 +2.0 +2.5 +1.2 +1.7%, consistent) -> measured NO (< +2.0%); not retuned
- 2026-12-09 12:37 UTC S3c (informational) gen-loops on A1's m3-pack-eq stack -> stacks built with a1-stack.sh's
  `git merge --no-ff --no-edit`: origin/main b8e080a + p1/a1-mopup3 2d423ac (+ w/t2-gen-loops 5e5c6a9) +
  p1/a1-evalpack-eq c541056, all merges clean; bot.py of the two stacks differs by exactly gen-loops' 79 lines; bench
  with --opt USE_SAFE_CHECKS=True USE_LOWMOB=True USE_EARLYQ=True: nodes d5 71057 / d6 172364 on both; m3 alone (no
  evalpack): 83371 on both; `tools/t2_ab_bench.py <stack> <stack+gen> --runs 5 --opt ...` (w/t2-tools@5d9042f):
  61551/61825 62041/61956 61938/61943 61107/62723 61287/62475 -> medians 61551 vs 61956 = +0.66% (paired +0.4 -0.1
  +0.0 +2.6 +1.9%) -> on this candidate the gain is much smaller than on main (+2.07%): evaluate is heavier there
- 2026-12-09 13:0x UTC S5 w/t2-scan-inline@920448e vs main@f4d07ec -> (a) `python tools/t2_scan_equiv.py <base> <new>`
  (w/t2-tools@b2ecdae): 124,963 calls (pins 69,450, _castles 25,155, check_geo 30,358), 0 mismatches; (a')
  `s3_parity.py --games 200 --seed 24`: 1 mismatch, and main shows the SAME one (game 106, ply 30: after g7g5, a
  discovered check, Core.make keeps an en passant square that has no legal capture, so the incremental key differs
  from a fresh Core); p1/buildA (813ef2b, B1's EP key canonicalisation) gives 0, and T1 has w/t1-ep-repro, so it is
  only noted here; (b) bench nodes d5 80642 / d6 167871 identical; (c) selftest 12/12; (d) `t2_ab_bench.py --runs 5`:
  63985/62889 59420/62727 64879/62045 62487/63226 62032/59210 -> medians 62487 vs 62727 = +0.38% (paired -1.7 +5.6
  -4.4 +1.2 -4.5%, noisy) -> measured NO
- 2026-12-09 13:11 UTC S6 w/t2-attackers-filter@6d8f299 vs main@f4d07ec -> (a) `python tools/t2_attackers_equiv.py
  <base> <new>` (w/t2-tools@8bfe2c6): 201,000 attackers calls, 0 mismatches; (a') `s3_parity.py --games 200 --seed 25`:
  24,052 plies, 0 mismatches; (b) bench nodes d5 80642 / d6 167871 identical; (c) selftest 12/12; (d)
  `t2_ab_bench.py --runs 5`: 62014/63753 64290/64830 62812/64516 62113/64233 59843/60961 -> medians 62113 vs 64233 =
  +3.41% (paired +2.8 +0.8 +2.7 +3.4 +1.9%) -> PASS. Extra: check_bot only the source-size FAIL (as main);
  release_build 63,604 bytes, every gate OK
- 2026-12-09 13:1x UTC S6c (informational) -> S6 merged cleanly onto the S3c m3-pack-eq stack; the stacks differ by
  exactly S6's lines; nodes d5 71057 / d6 172364 on both; `t2_ab_bench.py --runs 5 --opt ...`: 62155/60844
  59227/60076 59356/61593 60325/60161 58350/60899 -> medians 59356 vs 60844 = +2.51% (paired -2.1 +1.4 +3.8 -0.3
  +4.4%, noisy)
- 2026-12-09 13:17 UTC S6b (informational) -> `tools/t2_game_nodes.py <base> <S6> --starts 25 --time 0.25 --rounds 3`:
  nodes per round base/new 1241588/1235564 (-0.49%), 1180246/1187062 (+0.58%), 1196504/1189388 (-0.59%), pooled
  -0.17%; median per-position ratio over 300 pairs -0.29% -> NO gain in timed moves from these positions (plies
  10-40 of self-play; the bench's tactical positions use SEE more)
- 2026-12-09 13:25 UTC S7 w/t2-bundle-ma@1441b8f (10a4d78 make-locals + 1441b8f attacked-filter, cherry-picked onto
  f4d07ec) -> (a) both apply cleanly, bot.py diff = S2's 62 lines + S4's 14 lines exactly; (a') `s3_parity.py
  --games 200 --seed 26`: 1 mismatch, the same one main shows (game 176 ply 68: f7f5 is a discovered check, Core
  keeps an en passant square with no legal capture; p1/buildA gives 0), so none new; (b) bench nodes d5 80642 / d6
  167871 identical; (c) selftest 12/12; (d) `t2_ab_bench.py --runs 5`: 63842/63311 60697/64273 62903/64575
  62328/63071 63547/65224 -> medians 62903 vs 64273 = +2.18% (paired -0.8 +5.9 +2.7 +1.2 +2.6%) -> PASS, narrowly.
  Extra: release_build 63,502 bytes, every gate OK (check_bot 0 FAIL 0 WARN)
- 2026-12-09 13:27 UTC S7c (informational) -> clean merge onto the S3c m3-pack-eq stack, nodes 71057 / 172364 on
  both; `t2_ab_bench.py --runs 5 --opt ...`: 59225/55571 59691/59214 58286/57915 57028/59213 59263/58331 -> medians
  59225 vs 58331 = -1.51% (paired -6.2 -0.8 -0.6 +3.8 -1.6%; run 1 an outlier)
- 2026-12-09 13:30 UTC S7b (informational) -> `t2_game_nodes.py <base> <S7> --starts 25 --time 0.25 --rounds 3`:
  1241671/1271606 (+2.41%), 1214982/1213040 (-0.16%), 1236567/1252253 (+1.27%), pooled +1.18%; per-position
  median +1.46%
- 2026-12-09 13:36 UTC S8 w/t2-bundle-all@8530732 (cb7ecca S2, 99f821e S3, ab93814 S4, 8530732 S6, cherry-picked
  onto f4d07ec; the shared _DLINE / _RLINE tables once) -> (a) bot.py diff lines = the union of the four parts; old vs
  new vs main: gen 119,974 calls, attacked 380,965, attackers 201,000, 0 mismatches; (a') `s3_parity.py --games 200
  --seed 27`: 23,982 plies, 0 mismatches; (b) bench nodes d5 80642 / d6 167871 identical; (c) selftest 12/12; (d)
  `t2_ab_bench.py --runs 5`: 56636/63393 60427/60967 58774/61640 60391/61802 58922/60422 -> medians 58922 vs 61640 =
  +4.61% (paired +11.9 +0.9 +4.9 +2.3 +2.5%) -> PASS. Extra: release_build 63,950 bytes, every gate OK
- 2026-12-09 13:3x UTC S8c (informational) -> clean merge onto the S3c m3-pack-eq stack, nodes 71057 / 172364 on
  both; `t2_ab_bench.py --runs 5 --opt ...`: 60402/60528 59081/62368 59435/60430 53978/57393 54928/53378 -> medians
  59081 vs 60430 = +2.28% (paired +0.2 +5.6 +1.7 +6.3 -2.8%; the machine was slowing)
- 2026-12-09 13:41 UTC S8b (informational) -> `t2_game_nodes.py <base> <S8> --starts 25 --time 0.25 --rounds 3`:
  1239408/1286513 (+3.80%), 1124446/1172058 (+4.23%), 1122399/1150125 (+2.47%), pooled +3.51%; per-position median
  +3.38% -> the bundle's gain holds in timed moves, every round above +2%
- 2026-12-09 21:1x UTC S8d (informational) -> base = main 1c4f8ba (time10: HARD_MARGIN -0.010, HARD_STOP 1.1), new =
  that main + w/t2-bundle-all merged as a1-stack.sh does (clean, bench 80642 nodes on both);
  `t2_game_nodes.py <base> <new> --starts 25 --time 0.5 --rounds 2`: 2051078/2142527 (+4.46%), 1950198/2037497
  (+4.48%), pooled +4.47%; per-position median +3.53% -> the gain holds at the Round 2 clock
- 2026-12-09 21:1x UTC S8e (informational) -> `tools/t2_smoke.py <base> <new> --games 6 --time 0.25 --first 101`
  (w/t2-tools@5726d4a), same base / new as S8d: 0 crashes and 0 illegal moves on both sides (285 / 286 moves); with
  time10 both use the full 0.26 s by design (280 / 282 moves over 0.26 s, in-process wall time including the board
  copy); slowest move base 0.271 s, new 0.280 s (one sample each, noisy sandbox; see S8f); points 2.0 / 4.0, not Elo
- 2026-12-09 21:14 UTC S8f (informational) -> `tools/t2_timing.py <base> <new> --starts 25 --time 0.25 --rounds 3`
  (w/t2-tools@00154a6), base / new as S8d: base 300 moves p50 0.2602 s, p90 0.2604, p99 0.2618, max 0.2650, 0 over
  0.265 s; new 300 moves p50 0.2602, p90 0.2603, p99 0.2636, max 0.2742, 1 over 0.265 s; paired new - base median
  -0.01 ms, mean +0.03 ms -> typical moves identical; one tail outlier on new, too few samples to call it (S8g)
- 2026-12-09 21:17-21:23 UTC S8g (informational) -> `tools/t2_timing.py <base> <new> --starts 25 --offset 25 --time
  0.25 --rounds 3` (w/t2-tools@854b42f), twice: batch 1 base max 0.2685 s (1 over 0.265), new max 0.2636 (0), paired
  mean -0.01 ms; batch 2 base max 0.2638 (0), new max 0.2618 (0), paired mean -0.02 ms. Pooled with S8f, 900 moves a
  side: 1 move over 0.265 s on each side (base 0.2685, new 0.2742), p50 0.2602 on both, paired means within 0.03 ms
  -> no timing difference from the bundle; the rare slow moves come from the sandbox, on both sides
- 2026-12-09 23:08-23:11 UTC S9 (informational) -> base = main 9ba49b7 + p1/a1-speedstack f00e797, new = that +
  w/t2-attackers-filter, both merges clean (the shared _DLINE / _RLINE tables once), bench nodes 80642 on both;
  `t2_ab_bench.py --runs 5`: 50461/50836 53158/52816 52303/47829 49312/49550 50048/53742 -> medians +0.74% (paired
  +0.7 -0.6 -8.6 +0.5 +7.4%: the sandbox was slow and noisy); `t2_game_nodes.py --time 0.25 --rounds 3`: +0.55%,
  -1.13%, -0.13% per round, pooled -0.24%, per-position median +0.06% -> on top of the tested stack attackers-filter
  adds nothing measurable in timed moves (as S6b): not worth a farm slot
- Reading S3 / S6 / S7 together: their informational checks scatter from -1.5% to +2.5% around the bench results, as
  expected if each is worth about +1-2% under +-2% noise. Only a bundle of all four Core changes (S2 + S3 + S4 + S6)
  would clearly stand out of the noise
- 2026-12-09 13:2x UTC E2 exploratory, real workload -> py-spy on 100 timed 0.25 s moves (w/t2-tools@d1f7c9f
  tools/t2_game_profile.py; 24,090 samples): self _mobility 15.9%, evaluate 13.2%, gen 9.5%, _c_negamax 9.4%, make
  8.7%, _c_qs 5.6%, unmake 4.8%, attacked 4.1%, _c_see 3.7%, attackers 3.7%, _c_order 3.6%: the same shape as the bench
- Note 13:2x UTC: the 5-run A/B resolves about +-1% at best (paired-run spread was 0.5% for S4 but 4% for S5). What is
  left outside other owners' areas (A1's freeze branches touch _mobility, evaluate, _endgame, gen; B1's in-flight rows
  cover negamax / qsearch) is <= ~0.5% each, below that floor, so single tests of those would only produce noise.
- Note after S1 / S2: the profile is flat and my two ~2% estimates landed at -0.1% and +1.1%. I expect every
  remaining single identical-node idea (S3 gen dispatch, one-pass mobility, pins-based legality for evasions, inline
  _c_insufficient, merged _c_qsearch / _c_qs, lazy SEE in ordering) to land at or under ~1% on this bench
## Ready for owners
- (23:07 UTC: NOT USED. A1 chose the farm-tested p1/a1-speedstack f00e797 = S2 + S3 + S4, i.e. this minus S6;
  the gen-loops and make-locals + attacked-filter entries below are inside that stack, so only attackers-filter is
  still open, see S9.) w/t2-bundle-all@8530732 (USER-APPROVED BUNDLE of the four Core speed changes: make-locals, gen-loops,
  attacked-filter, attackers-filter; it contains everything in the three entries below, so take this OR those, not
  both). Identical tree. Evidence: S8 (0 mismatches on 702k function calls and parity seed 27, identical nodes, bench
  +4.61%, release 63,950 bytes, gates OK); S8b +3.51% pooled nodes in timed 0.25 s moves (+3.80 / +4.23 / +2.47% per
  round); S8c +2.28% on A1's m3-pack-eq stack, clean merge, identical nodes. Decision test: as for gen-loops below,
  --name t2-all-025 / -05. Risk: no play change; +1,543 source bytes (release +487); it is a bundle (B1's call).
- w/t2-bundle-ma@1441b8f (USER-APPROVED BUNDLE: 10a4d78 make-locals + 1441b8f attacked-filter): identical tree.
  Evidence: S7 (diff = the two parts exactly, no new parity mismatch, identical nodes, +2.18% median bench, release
  63,502 bytes, gates OK); S7b +1.18% pooled in timed moves; S7c -1.51% on A1's stack (noisy). Decision test: as
  for gen-loops below, --name t2-bundle-025 / -05. Risk: no play change; the gain is near the noise; it is a bundle,
  so B1 decides whether bundles are acceptable at all.
- (23:11 UTC: S9 shows no measurable gain on top of A1's tested speed stack in timed moves; not worth a farm slot.)
  w/t2-attackers-filter@6d8f299: Core.attackers skips the slider lookups when no slider of that colour is on an
  empty-board line through the square; identical sets. Evidence: S6 (0 mismatches on 201,000 calls, identical bench
  nodes, +3.41% median bench nodes/s, release 63,604 bytes, gates OK); S6c +2.51% on A1's m3-pack-eq stack (clean
  merge, identical nodes). Decision test: as for gen-loops below, --name t2-atk-025 / -05. Risk: no play change (same
  tree), but in timed moves from plies 10-40 it showed no gain (S6b -0.17% pooled): the bench may overstate it.
- w/t2-gen-loops@5e5c6a9: Core.gen with one loop per piece type (same order) and per-colour pawn-capture shifts;
  identical move lists. Evidence: S3 above (identical lists on 119,974 calls, identical bench nodes, +2.07% median
  nodes/s, release 63,845 bytes, gates OK); S3b: timed 0.25 s moves +2.23% pooled nodes, +1.22% per-position median. Decision test (B1's night-3 non-regression form, base = a copy of main's
  bot.py in versions/ in the tested commit): `FARM_REPO=<fork> python tools/farm/farm.py run --name t2-gen-025 --a
  my_bot --b versions/<main copy>.py --st 0.25 --ts 2 --actions --only '' --actions-shards 6 --actions-conc 2
  --starts holdout --nps-ref 29000 --ref <sha> --save-pgn --elo0 -10 --elo1 0`, then the same with --st 0.5.
  Risk: no play change (same tree); the gain sits at the bar on main and read only +0.66% on A1's m3-pack-eq stack
  (S3c; merges cleanly there, identical nodes); +1,079 source bytes.
## Asks
- Owners (B1 / A1): bundle identical-node speedups that each miss 2% (S2 +1.1%) into one pre-registered
  change, or stop T2 here? Until told, I keep testing single ideas.
- B1: please take the w/t2-gen-loops@5e5c6a9 entry (decision test above). Posted to B1 on issue #1 at Ishan's
  request, 12:08 UTC: https://github.com/R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION/issues/1#issuecomment-7550502680
