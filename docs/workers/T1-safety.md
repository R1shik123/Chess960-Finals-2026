# T1-safety
chat: 7c3a      started: 2026-12-09 11:00 UTC      status: active (21:08 UTC: P17 done; B1 items in Ready for owners / Asks / issue #2)
Note (12:35 UTC): the clock times I wrote from 11:12 on had drifted up to ~65 min late; they are corrected above
from the commit times. The commit order (each pre-registration lands before its results) is the evidence.
Scope: crashes, illegal moves, time losses, nondeterminism in main and the release build (docs/release), odd FENs,
Python 3.11 behaviour; clocks 0.25 / 0.5 s (D1-085: Rounds 1-2 only, so variant boards are low priority).
Base: main b4e5253. Not touched (claimed in lanes.md): Time push / D1-086 (B1), C2 limits and draws (B1).
Findings are written up as minimal reproductions; fixes go on w/t1-<topic> branches only, never main.
## Pre-registered (before measuring)
- P1 main keeps the contract on the arena stack | bot.py of b4e5253 (unchanged on main since), as source and as
  dist/bot.py from tools/release_build.py; Py 3.11.15, chess 1.11.2, numpy 2.4.4, python-minifier 3.4.0; 1-core
  sandbox | check_bot.py --long --time 0.25 and --time 0.5 on both | 0 FAIL each; every WARN listed with its cause
- P2 Core == python-chess at scale | s3_parity.py --games 500 --seed 11, 12, 13, 14 (2,000 fresh games) and
  castle_stress.py --per-start 32 --seed 11, Py 3.11 | every check the tools print | 0 mismatches of any kind
- P3 odd positions keep the contract | ~30 hand-built FENs (en passant with a pin or a discovered check, legal and
  illegal ep squares, Chess960 castling corners, mass promotions, max-mobility and many-queen boards, single-reply
  evasions, near ply 200 / halfmove 99 with a long history) through get_move at 0.25 and 0.5 s, 3 passes, script on
  w/t1-oddpos | legal chess.Move; FEN and move stack unchanged; no error / fallback / fast_fallback in LAST_INFO;
  get_move wall time | 0 illegal, 0 board changes, 0 errors or fallbacks; worst time <= limit + 40 ms (check_bot's
  FAIL line), moves over the limit counted
- P4 deterministic across processes | tools/bench.py (depth 5) twice with PYTHONHASHSEED=0 and twice with 4242 on
  Py 3.11, once on Py 3.12; hash(None) in 5 fresh 3.11 processes (it feeds _key_any, the variant path only) |
  bench nodes and per-position lines | identical everywhere; any difference is reported as a nondeterminism finding
- P5 memory stays bounded over a full game | peak-memory line of the P1 --long runs at 0.5 s | < 200 MB (arena 256 MB)
- P6 (added 11:12 UTC, after P1's first run read 252 MB, before measuring this) the 252 MB line is inherited, not the
  bot's own memory: Linux keeps a spawned child's pre-exec RSS high-water mark in its ru_maxrss, and check_bot
  imports and searches with the bot in-process before it spawns the game | dist/bot.py, one referee game at 0.25 s
  and one at 0.5 s, start 7, two parents: lean (never imports the bot) and fat (imports dist/bot.py and runs get_move
  on 3 positions first); VmHWM from /proc/<pid>/status of each bot process every 0.1 s, plus RUSAGE_CHILDREN maxrss;
  script on w/t1-memprobe | per-bot max VmHWM; maxrss per arm | every bot VmHWM < 200 MB and maxrss(fat) well above
  maxrss(lean): artifact, tooling note for check_bot; any bot VmHWM >= 200 MB: real memory risk, stop and report
- P7 (added 11:18 UTC after P6, before measuring this) check_bot's own process reaches the ~250 MB and its --long
  children inherit it in ru_maxrss | `check_bot.py --long --time 0.25` on dist/bot.py run in-process by a wrapper that
  prints check_bot's own VmHWM and RUSAGE_SELF / RUSAGE_CHILDREN maxrss at exit | the three numbers | self VmHWM >= 200 MB
  and children maxrss within 5 MB of it: artifact confirmed; self < 200 MB while children >= 200 MB: real, contradicts P6
- P3b (added 11:50 UTC in 1a6bdec, before measuring) the root draw guard stays inside the limit on long histories | 2 KQ v K
  boards from t1_oddpos.py's walk(): ply 150 / halfmove 40 and ply 170 / halfmove 70 (mate still reachable, so the
  score should be >= GUARD_SCORE 800), dist/bot.py, 3 passes at 0.25 and 0.5 s (`t1_oddpos.py --set guard`) | as P3,
  plus the score | as P3; a case scoring < 800 did not exercise the guard and is reported as such
- P8 (added 11:50 UTC in 1a6bdec, before measuring) the Core fallback paths keep the contract | dist/bot.py, 4 P3 boards, 0.25 and
  0.5 s, faults injected by monkeypatching (tools/t1_fault.py on w/t1-fault): (a) _c_setup raises; (b) the Core search
  raises once 60% of the limit has passed; (c) the Core answer is replaced by the null move | legal chess.Move, board
  unchanged, get_move wall time, LAST_INFO fast_fallback | 0 illegal, 0 crashes, worst <= limit + 40 ms, over-limit counted
- P9 (added 11:54 UTC in 3881ede, before measuring) the Thursday-freeze candidates keep the contract | from
  tools/orders/freeze_candidates.txt: m3 = p1/a1-mopup3 2d423ac; m3-pack-eq = p1/a1-stack-m3pq d4e23ec (A1's build);
  m3-t10 and m3-pack-eq-t10 = those two plus HARD_MARGIN=-0.010 HARD_STOP=1.1 written with a1-stack.sh's own switch
  code (my builds); for each: tools/release_build.py on Py 3.11 (t10: --allow-past-limit-ms 15, as the orders file),
  s3_parity.py --games 500 --seed 21 on the source, then on dist/bot.py: t1_oddpos.py (main and guard sets) and
  t1_fault.py, 1 pass at 0.25 and 0.5 s | as P2 / P3 / P8 | release gates OK; parity 0 mismatches apart from the known
  ep-key class (counted separately); 0 FAIL in the suites; for t10 the worst return minus the limit is reported,
  FAIL only above limit + 40 ms. Not run: m3-pack (no built branch)
- P10 (added 12:12 UTC in 3c5eafc, before measuring) a check_bot memory line that measures the bot | tools/check_bot.py on
  w/t1-checkbot-mem: section 7 samples /proc/<pid>/status VmHWM of both referee bot processes every 50 ms (Linux); the
  old ru_maxrss line stays as the fallback where /proc is missing | `check_bot.py --bot dist/bot.py --long --time 0.5`
  on main's release e02cce6b (before: P1's 329 MB FAIL), and a control bot that holds 300 MB from import, `--long --time
  0.25` | the memory line | release: < 205 MB (OK level) and within 20 MB of t1_memprobe's 68-92 MB; control: still FAIL
- P11 (added 12:16 UTC in cf765f3, before measuring) the safety wrapper never has to catch anything on random game positions |
  600 boards, each from its own random playout (s3_parity's move rule: a capture 40% of the time when one exists) from a
  TUNING start (tools/books/starts_tune.txt), stopped at a random ply 10-180 and kept with its move history, as the
  worker builds it (seed 1101; tools/t1_sweep.py on w/t1-sweep) | get_move at 0.25 s on main's release e02cce6b and on
  m3-pack-eq's 0c8b540d; boards 0-299 also at 0.5 s on e02cce6b | as P3 (legal, board unchanged, no error / fallback /
  fast_fallback, time) | 0 FAIL, worst <= limit + 40 ms, over-limit counted; any error text is reported verbatim
- P12 (added 12:35 UTC in 7bf523b, before measuring) the new speed / eval stacks keep Core parity and the contract |
  p1/a1-speedstack f00e797 (T2 speed patches, A1's stack), p1/a1-fin10-s3 f6b9abc (w/t2-gen-loops + the t10 switches),
  p1/evalcache 9afa655 (USE_EVAL_CACHE on), and m3-pack-eq rebuilt from today's list (main + p1/a1-mopup3 2d423ac +
  p1/a1-evalpack-eq c541056, EARLYQ now 25, + its switches, merged and switched as a1-stack.sh does) | release build on
  Py 3.11 (fin10-s3: --allow-past-limit-ms 15); s3_parity.py --games 500 --seed 31; castle_stress.py --per-start 16
  --seed 31; t1_ep_repro (information); on dist/bot.py: t1_oddpos main + guard and t1_fault at 0.25 and 0.5 s, plus
  t1_sweep 600 boards at 0.25 s for speedstack and fin10-s3 | as P2 / P3 / P8 / P11 | gates OK; 0 parity mismatches apart
  from the known ep-key class; 0 castling mismatches; 0 FAIL in the suites; over-limit counted (fin10-s3: by design)
- P13 (added 13:03 UTC, before measuring) T3's ready OCB term keeps the contract with its switch ON | w/t3-ocb d0e4a9a
  + USE_OCB_SCALE=True written with a1-stack.sh's switch code | release build on Py 3.11 (gates incl. check_bot's eval
  mirror test); s3_parity.py --games 500 --seed 41; tools/t1_ocb_check.py on w/t1-ocb-check: (a) every position of 500
  seed-41 playouts (s3_parity's move rule) where T3's condition holds, (b) 2,000 random legal opposite-bishop boards
  (seed 41): evaluate(Core) == evaluate(board), evaluate(board) == evaluate(board.mirror()), term fires (on != off);
  on dist/bot.py: t1_oddpos main + guard and t1_fault at 0.25 and 0.5 s | as named | gates OK; parity 0 apart from the
  ep-key class; 0 Core / mirror failures on OCB boards (counts and fire rate reported); 0 FAIL in the suites
- P14 (added 13:15 UTC, before measuring) today's new freeze candidates keep the contract | (a) p1/a1-stack-max
  9348b3e = m3-pack-eq-t10-spd (A1's build: mop-up 3, eval pack eq with EARLYQ 25, T2's speed bundle, t10); (b) m3-t10-spd
  built by me from the list with a1-stack.sh's merge and switch code (main + 2d423ac + w/t2-gen-loops 5e5c6a9 + w/t2-make-
  locals 3b632b1 + w/t2-attacked-filter ca82c6a + HARD_MARGIN=-0.010 HARD_STOP=1.1); (c) Rishik's p1/m3-pack-ab e9b3675 with the
  list's m3-pack switches USE_SAFE_CHECKS=True USE_LOWMOB=True | release build on Py 3.11 (t10: --allow-past-limit-ms 15);
  s3_parity.py --games 500 --seed 51; castle_stress.py --per-start 16 --seed 51; on dist/bot.py: t1_oddpos main + guard
  and t1_fault at 0.25 / 0.5 s; t1_sweep 600 boards at 0.25 s for (a) and (b), plus boards 0-299 at 0.5 s for (a); for
  (a) also check_bot.py --long --time 0.5 with w/t1-checkbot-mem's check_bot | as P12 | gates OK; parity 0 apart from the
  ep-key class; 0 castling mismatches; 0 FAIL in the suites (t10 past the limit by design, FAIL above +40 ms);
  check_bot 0 FAIL with its memory line < 205 MB
- P15 (added 13:39 UTC, before measuring) (a) A1's generic R2 overlay passes the organisers' code check: it calls
  globals() in _use_r2, which core/checks.py lists as a banned back door | core.checks.scan() exactly as check_bot.py
  section 1 calls it, on the bot.py of p1/a1-r2-generic fcb4568 and of p1/a1-tune05 19290f0 (which merges it), main as
  the control | errors listed | 0 errors; any error is a release blocker for every build that contains the change.
  (b) T2's w/t2-bundle-all 8530732 (S2 + S3 + S4 + S6) keeps parity and the contract | release build on Py 3.11;
  s3_parity.py --games 500 --seed 61; castle_stress.py --per-start 16 --seed 61; on dist/bot.py t1_oddpos main + guard
  and t1_fault at 0.25 / 0.5 s and t1_sweep 600 boards at 0.25 s | as P12 | as P12
- P16 (added 16:12 UTC, before measuring) the rebuilt freeze list keeps the contract on today's main (time10) |
  the six candidates of tools/orders/freeze_candidates.txt @60c440e, merged and switched as a1-stack.sh does onto main
  1b65150: fallback (main), m3 (+ 2d423ac), m3-spd (+ 2d423ac + w/t2-bundle-all 8530732), m3-spd-cb (+ p1/a1-cbishop
  12c1812, USE_CORNER_BISHOP=True), m3-spd-ec (+ p1/evalcache 9afa655), m3-spd-cb-ec (all, USE_CORNER_BISHOP=True) |
  release build on Py 3.11 for all six; s3_parity.py --games 500 --seed 71 and castle_stress.py --per-start 16 --seed 71
  on m3-spd and m3-spd-cb-ec (fallback and m3 run P2 / P9's Core: only HARD_MARGIN / HARD_STOP differ); t1_oddpos main +
  guard and t1_fault at 0.25 / 0.5 s on all six; t1_sweep 600 boards at 0.25 s on fallback, m3-spd, m3-spd-cb-ec;
  w/t1-checkbot-mem's check_bot --long --time 0.5 on fallback and m3-spd-cb-ec; plus core.checks.scan() on A1's fixed
  p1/a1-r2-generic f60f159 | as P12 / P14 | gates OK; parity 0 apart from the ep-key class; 0 castling mismatches; 0 FAIL
  (all builds now run to limit + 10 ms by design; FAIL above +40 ms); check_bot 0 FAIL, memory < 205 MB; scan 0 errors
  apart from the source size. P15(b) is superseded by this (w/t2-bundle-all now sits inside four candidates)
- P16b (added 16:20 UTC, after m3-spd-cb's release gate failed on one giveaway move at 0.271 s, before measuring
  this) the overrun reproduces | `check_bot.py --bot dist/bot.py` (no --long, 0.25 s, the gate's own run) 3 times on
  m3-spd-cb's dist/bot.py 05267eb7, and 2 times each on m3-spd 95bcbfab and m3-spd-cb-ec 88fca728 as controls | moves
  above limit + 17 ms (the gate's allowance for HARD_MARGIN -0.010 plus its 2 ms slack), by section | >= 1 more on
  m3-spd-cb in its 3 runs = reproduced (report the section and positions); none = a one-off, the build is rerun once
- P17 (added 21:04 UTC, before measuring) the rebuilt candidates stay deterministic and their builds reproducible |
  sources of fallback (main 1b65150) and m3-spd-cb-ec (P16's merge, bot.py 6c7fc779): tools/bench.py twice with
  PYTHONHASHSEED=0 and twice with 4242 on Py 3.11, once on Py 3.12; tools/release_build.py again in a fresh worktree of
  each | bench nodes and per-position lines; dist/bot.py sha256 | identical across all runs; sha256 = P16's 860f90cb and
  88fca728
  Process note (21:05 UTC): this pre-registration was committed (f7e8576, 21:05) before the runs, but its push was
  rejected because main had moved, and the bench runs went ahead before the retry; it landed on GitHub only after them.
  Settings and thresholds are as first written. From now on a run starts only after its pre-registration push succeeds
## Trials (every one, failures too)
- 2026-12-09 11:07-11:12 main@6a1ea58 (bot.py = b4e5253) `PYTHONHASHSEED=0|0|4242|4242 py3.11 tools/bench.py`, then
  `python3.12 tools/bench.py` -> 80642 nodes in all 5 runs, per-position lines identical (one md5 for 5 runs) -> P4 PASS
- 2026-12-09 11:07-11:12 `py3.11 -c "print(hash(None))"` in 5 fresh processes -> 5 different values; 3.12: 5 x 4238894112 ->
  P4 FINDING, low priority (variant path only, D1-085): _key_any hashes python-chess's _transposition_key(), which holds
  None when there is no legal ep, so variant TT indices differ per process on 3.11. _key_std (standard boards) uses 64.
- 2026-12-09 11:07-11:12 `py3.11 tools/release_build.py` -> dist/bot.py 63,463 bytes, sha256 e02cce6b... (= CHANGELOG
  Stack-1 bytes); gates OK: bench 80642, selftest 12/12, check_bot 0 FAIL 0 WARN, validate.py PASSED -> reproducible
- 2026-12-09 11:07-11:12 `py3.11 tools/check_bot.py --long --time 0.25` (source) -> 1 FAIL = size 130 KB (source only; the
  release is 63 KB), 1 WARN "peak memory of a bot process: 252 MB (limit 256 MB)"; game 1-0 mate, 109 plies; slowest
  0.248 s -> size FAIL expected; memory WARN -> P6
- 2026-12-09 11:12-11:18 w/t1-memprobe `py3.11 tools/t1_memprobe.py --bot dist/bot.py --start 7 --time T [--fat]` ->
  bot VmHWM: lean 0.25 s 82 MB (180 plies), fat 0.25 s 69 MB (81 plies, parent 44 MB), lean 0.5 s 92 MB (200 plies),
  fat 0.5 s 88 MB (144 plies, parent 47 MB); ru_maxrss equal to the bots' VmHWM in every arm -> P6: the bot's own
  peak is <= 92 MB over a full 200-ply game (PASS for memory, P5's threshold applies to this number); the inheritance
  mechanism is NOT shown with a 3-position fat parent (parent too light) -> P7
- 2026-12-09 11:19 main@f4d07ec, dist/bot.py e02cce6b: `check_bot.py --bot dist/bot.py --long --time 0.25` run through
  runpy by a wrapper that prints /proc/self VmHWM and getrusage at exit -> check_bot itself VmHWM 252 MB, RUSAGE_SELF
  251 MB, RUSAGE_CHILDREN 251 MB -> P7 CONFIRMED at 0.25 s. Same run as P1 release 0.25 s: 0 FAIL, 1 WARN (that memory
  line), 1-0 mate after 141 plies, slowest 0.248 s on the referee's clock
- 2026-12-09 11:21 dist/bot.py e02cce6b `py3.11 tools/check_bot.py --bot dist/bot.py --long --time 0.5` -> 1 FAIL
  "peak memory of a bot process: 329 MB (limit 256 MB)"; 0-1 mate after 96 plies; slowest 0.498 s -> FAILING RELEASE
  CHECK: stopped and reported. Evidence says the line is check_bot's own memory, not the bot's: P7 (equal at 0.25 s;
  0.5 s not measured yet) and P6 (bot alone <= 92 MB, 200 plies at 0.5 s). Likely cause, static read, NOT measured:
  check_bot.py:192 loads a fresh bot module per variant (10 in one process) and the bot's gc.disable() leaves each
  dropped module's cycles (module dict <-> function globals) uncollected
- 2026-12-09 11:25-11:50 `py3.11 tools/check_bot.py --long --time 0.5` (source) -> 2 FAIL: size 130 KB (source only) and
  "peak memory of a bot process: 334 MB" (same harness artifact as above); 1-0 mate after 77 plies; slowest 0.497 s.
  P1 overall: no bot failure at either clock on source or release; size FAIL is source-only; memory lines = artifact
- 2026-12-09 11:25-11:50 `py3.11 tools/s3_parity.py --games 500 --seed 11|12|13|14` -> 234,258 plies (58,717 / 59,173 /
  58,273 / 58,095): 0 legal-move, evaluate, SEE, insufficient, quiet-check or setup mismatches; 3 "incremental state"
  mismatches (seed 13: 1, seed 14: 2), all in Core.key and all one class: a double push that gives a DISCOVERED CHECK
  beside an enemy pawn, so the ep capture cannot answer the check and is illegal, but Core.make keeps the ep in the key.
  Repro (prev FEN + push, 3 cases): `python tools/t1_ep_repro.py BOT` on w/t1-ep-repro -> main and dist/bot.py 0/3 keys
  equal; p1/buildA 813ef2b 3/3, so B1's EP canonicalisation already fixes this class too (not only the pinned case).
  Play impact: TT keying for one ply; no repetition is possible right after a pawn push. Fixed-depth-5 agreement,
  Core vs chess.Board search (informational): 87.0 / 87.5 / 83.0 / 87.0% of 200 -> P2 NOT MET (3, one class, fixed on buildA)
- 2026-12-09 11:25-11:50 `py3.11 tools/castle_stress.py --per-start 32 --seed 11` -> 30,132 positions, 37,446 castling moves,
  0 mismatches -> PASS
- 2026-12-09 11:25-11:50 w/t1-oddpos@4f8acac `py3.11 tools/t1_oddpos.py --bot dist/bot.py|my_bot/bot.py --time 0.25|0.5`, 3
  fresh passes each -> 12 x 29 = 348 calls: 0 FAIL (0 illegal, 0 board changes, 0 error / fallback), 0 over the limit;
  worst 0.246 s at 0.25 s, 0.496 s at 0.5 s -> P3 PASS. Notes: both mass-promotion boards finish no iteration at 0.25 s
  (depth None in 12 of 12 runs; answer = first ordered move b7a8q / b2a1q; legal, in time); kqk-long-history scored -10
  (the 50-move draw is 4 plies ahead, correct), so the draw guard was NOT exercised -> P3b
- 2026-12-09 11:50-11:54 w/t1-oddpos@a5c4683 `py3.11 tools/t1_oddpos.py --set guard --bot dist/bot.py --time 0.25|0.5`, 3
  passes each -> scores 1585-1764 (>= 800: the guard ran), 12 calls, 0 FAIL, 0 over the limit, worst 0.246 / 0.496 s
  -> P3b PASS (depth only 4-6 at 0.25 s in these KQ v K boards; not a contract item, noted for T3/T5)
- 2026-12-09 11:50-11:54 w/t1-fault@9ec6155 `py3.11 tools/t1_fault.py --bot dist/bot.py --time 0.25|0.5` -> 24 calls (setup /
  late / null x 4 boards x 2 clocks): all legal, boards unchanged, fast_fallback set, 0 over the limit, worst 0.245 /
  0.496 s; "late" returns at 0.150 / 0.300 s as designed -> P8 PASS
- note for A1: tools/orders/freeze_candidates.txt on main lists m3-t10 and m3-pack-eq-t10 twice each (lines 9-12)
- 2026-12-09 11:55-12:10 P9 builds (`py3.11 tools/release_build.py`, t10 with `--allow-past-limit-ms 15`), one git
  worktree per candidate: m3 2d423ac -> 63,834 bytes, sha256 e127d7e4, bench 83371; m3-pack-eq d4e23ec -> 64,713 bytes
  (= A1's), sha256 0c8b540d, bench 71206; m3-t10 -> 63,835 bytes, 1b1531f2; m3-pack-eq-t10 -> 64,714 bytes, 98fab0ce;
  all gates OK (t10: 17 check_bot timing WARNs, accepted by the gate by design)
- `s3_parity.py --games 500 --seed 21` -> m3 and m3-pack-eq: 60,072 plies, 0 mismatches each (so evaluate(Core) ==
  evaluate(board) with SAFE_CHECKS / LOWMOB / EARLYQ / mop-up 3); fixed-depth agreement 91.0% / 88.0%. t10 parity
  skipped: their bot.py differs from the base only in HARD_MARGIN / HARD_STOP, which s3_parity never exercises
- t1_oddpos (main + guard sets) and t1_fault on each dist/bot.py, 1 pass at 0.25 and 0.5 s -> m3 and m3-pack-eq:
  0 FAIL, 0 over the limit, worst 0.247 / 0.497 s; m3-t10 and m3-pack-eq-t10: 0 FAIL, worst 0.260 / 0.512 s (limit +10
  / +12 ms as designed; 24 of 29 odd boards past the limit) -> P9 PASS for all four. Times are around get_move only;
  the arena clock adds the board rebuild and the pipe
- 2026-12-09 12:12-12:15 w/t1-checkbot-mem@be5dc45 `py3.11 tools/check_bot.py --bot dist/bot.py --long --time 0.5` (release
  e02cce6b) -> "peak memory of a bot process: 87 MB" OK; 0 FAIL, 0 WARN, 28 OK; 0-1 mate after 96 plies (the same game
  as P1's 329 MB FAIL run); slowest 0.498 s. Control `--bot <300 MB bot> --long --time 0.25` -> FAIL 318 MB -> P10 PASS
- 2026-12-09 12:16-12:25 w/t1-sweep@9ff9d6d `py3.11 tools/t1_sweep.py --bot B --time T [--first 0 --count 300]` ->
  main release e02cce6b at 0.25 s: 600 boards, 0 FAIL, 0 over the limit, median 0.245 s, worst 0.246 s; m3-pack-eq
  0c8b540d at 0.25 s: 600 boards, 0 FAIL, 0 over, median 0.245 s, worst 0.247 s; e02cce6b at 0.5 s, boards 0-299:
  0 FAIL, 0 over, median 0.495 s, worst 0.497 s. No error, fallback or fast_fallback in 1,500 calls -> P11 PASS
- Summary at 12:25 UTC: P1-P11 done. No crash, illegal move, changed board, wrapper-caught error or move past the
  limit on main or any freeze candidate (t10: past the limit by design, <= +12 ms around get_move). Bot bug found: the
  ep key (low impact, fixed on p1/buildA). Harness bug found and fixed on a branch: check_bot's memory line
- 2026-12-09 12:36-12:56 P12, one worktree each; release builds on Py 3.11 (fin10-s3 with --allow-past-limit-ms 15),
  all gates OK: speedstack f00e797 63,884 bytes c0d4d1f0, bench 80642; fin10-s3 f6b9abc 63,846 bytes 0f313c8c, bench
  80642 (17 timing WARNs accepted by design); evalcache 9afa655 63,791 bytes c71df29c, bench 80642; m3-pack-eq rebuilt
  (main + 2d423ac + c541056 + switches, EARLYQ 25) 64,713 bytes 68854f7d, bench 71057
- `s3_parity.py --games 500 --seed 31` -> 58,726 plies each: 1 mismatch on all four, the same board, Core.key after
  c7c5 in seed 31 game 110: the ep-key class again, here because the capturing d5 pawn is pinned on the d-file. The
  same replay on main mismatches there too (pre-existing, not from these stacks); p1/buildA passes it (4th case added
  to t1_ep_repro, 2264c28: main and speedstack 0/4, buildA 4/4). Fixed-depth agreement 84.5 / 84.5 / 84.5 / 82.0%
- `castle_stress.py --per-start 16 --seed 31` -> 15,090 positions, 18,579 castling moves, 0 mismatches on all four
- t1_oddpos (main + guard) and t1_fault at 0.25 and 0.5 s on each dist/bot.py -> 0 FAIL everywhere; speedstack,
  evalcache, m3-pack-eq: 0 over the limit, worst 0.245 / 0.496 s; fin10-s3: worst 0.262 / 0.511 s (past by design)
- t1_sweep 600 boards at 0.25 s -> speedstack 0 FAIL, 0 over, worst 0.247 s; fin10-s3 0 FAIL, 569 over (by design),
  median 0.260 s, worst 0.263 s -> P12 PASS for all four (only the known ep-key class)
- 2026-12-09 13:03-13:07 P13 w/t3-ocb d0e4a9a + USE_OCB_SCALE=True: release 63,682 bytes c28f9c33, gates OK, bench
  80642; `s3_parity.py --games 500 --seed 41` -> 58,690 plies, 2 Core.key mismatches, both the ep-key class
  (discovered-check pushes b7b5 / g2g4; the same replay on main mismatches at both, so pre-existing);
  `python tools/t1_ocb_check.py --bot my_bot/bot.py` (w/t1-ocb-check@11dfa59) -> playouts: 425 OCB boards, the term
  changed the score on 84.9%; random: 2,000 boards, 97.8%; 0 Core / board and 0 mirror mismatches; t1_oddpos (main +
  guard) and t1_fault at 0.25 / 0.5 s: 0 FAIL, 0 over the limit, worst 0.248 / 0.496 s -> P13 PASS
- 2026-12-09 13:15-13:36 P14 release builds on Py 3.11: (a) p1/a1-stack-max 9348b3e (m3-pack-eq-t10-spd) 65,135 bytes
  745cbf0a, bench 71057; (b) m3-t10-spd (my build) 64,256 bytes b812023b, bench 83371; (c) m3-pack (p1/m3-pack-ab e9b3675
  + the list's switches) 64,461 bytes 31f47660, bench 71092; all gates OK ((a), (b): 17 timing WARNs accepted by design)
- `s3_parity.py --games 500 --seed 51` -> 59,118 plies each; 1 mismatch on all three, the same board: the ep-key class
  with a pinned capturer (b7b5; the a5 pawn is pinned on the a-file by Ra8 against Ka2). The replay on main mismatches
  there too (pre-existing). Fixed-depth agreement 86.5 / 86.5 / 86.0%. `castle_stress.py --per-start 16 --seed 51` ->
  15,121 positions, 18,762 castling moves, 0 mismatches each
- t1_oddpos (main + guard) and t1_fault at 0.25 / 0.5 s -> 0 FAIL on all three; (c) 0 over the limit, worst 0.245 /
  0.496 s; (a) and (b) worst 0.260 / 0.511 s (t10, by design)
- t1_sweep -> (a) 600 boards at 0.25 s: 0 FAIL, median 0.260 s, worst 0.262 s; boards 0-299 at 0.5 s: 0 FAIL, median
  0.510 s, worst 0.514 s; (b) 600 at 0.25 s: 0 FAIL, median 0.260 s, worst 0.262 s
- (a) w/t1-checkbot-mem's check_bot `--long --time 0.5` -> 0 FAIL, 18 WARN (all past-the-limit timing, by design), 0-1
  mate after 86 plies, slowest move on the referee's clock 0.512 s (board rebuild and pipe included), memory 86 MB
  -> P14 PASS for all three
- 2026-12-09 13:39-13:40 P15(a) `core.checks.scan()` called exactly as check_bot.py section 1 (temp dir with bot.py) ->
  main: 1 error (the source's size only); p1/a1-r2-generic fcb4568: + "bot.py:3344: 'globals()' is not allowed";
  p1/a1-tune05 19290f0: + "bot.py:3394: 'globals()' is not allowed". `py3.11 tools/release_build.py` on fcb4568 ->
  "release gate FAILED: check_bot: 1 FAIL ... bot.py:1091: 'globals()' is not allowed" -> P15(a) FAIL: a release
  blocker for any build that contains the generic overlay. Stopped and reported (IMPROVER.md stop rule). P15(b) not started
- 2026-12-09 16:12-16:44 P16 on main 1b65150 (time10), candidates merged and switched as a1-stack.sh does; release
  builds on Py 3.11: fallback 63,464 bytes 860f90cb, bench 80642; m3 63,835 bytes 1b1531f2 (= P9's m3-t10 bytes);
  m3-spd 64,322 bytes 95bcbfab; m3-spd-cb 64,818 bytes 05267eb7; m3-spd-ec 64,650 bytes d41278b8; m3-spd-cb-ec 65,146
  bytes 88fca728 (all m3* bench 83371); all gates OK (17 timing WARNs accepted), except m3-spd-cb's first build: one
  giveaway move at 0.271 s, 4 ms past the gate's allowance
- P16b: `check_bot.py --bot dist/bot.py` 3 times on m3-spd-cb 05267eb7 -> 0 moves above 0.267 s (worst 0.266 / 0.265 /
  0.262 s); controls m3-spd 0.264 / 0.262 s, m3-spd-cb-ec 0.261 / 0.261 s; the rebuild passed with the same bytes ->
  a one-off. Note for B1: the gate's allowance (declared +10 ms, +5 ms, +2 ms slack) leaves ~5 ms for machine noise,
  so an occasional gate flake on a busy machine is expected; rebuild before treating it as real
- `s3_parity.py --games 500 --seed 71` -> m3-spd and m3-spd-cb-ec: 58,994 plies, 0 mismatches each (agreement 84.0 /
  83.0%); `castle_stress.py --per-start 16 --seed 71` -> 15,098 positions, 18,742 castling moves, 0 mismatches each
- t1_oddpos (main + guard) and t1_fault at 0.25 / 0.5 s on all six -> 0 FAIL; worst 0.260-0.262 s / 0.511 s (time10, by
  design). t1_ep_repro 0/4 on all six: the ep-key bug is in every candidate (p1/buildA is in none; low impact)
- t1_sweep 600 boards at 0.25 s -> fallback, m3-spd, m3-spd-cb-ec: 0 FAIL each, median 0.260 s, worst 0.263 / 0.262 /
  0.263 s
- w/t1-checkbot-mem's check_bot `--long --time 0.5` -> fallback: 0 FAIL, 18 WARN (timing), 1-0 mate after 51 plies,
  slowest on the referee's clock 0.514 s, memory 67 MB; m3-spd-cb-ec: 0 FAIL, 18 WARN, 1/2 at the 200-ply limit after 200
  plies, slowest 0.518 s, memory 88 MB
- core.checks.scan() on A1's fixed p1/a1-r2-generic f60f159 -> only the source-size error: globals() is gone
  -> P16 PASS for all six candidates
- 2026-12-09 21:05-21:08 P17 `PYTHONHASHSEED=0|0|4242|4242 py3.11 tools/bench.py`, then `python3.12 tools/bench.py` ->
  fallback: 80642 nodes in all 5 runs, per-position lines identical (one md5 for 5 runs, the same as P4's main);
  m3-spd-cb-ec: 83371 nodes in all 5, per-position lines identical. Fresh worktrees, merged and built again ->
  fallback source 9270f750, release 860f90cb, 63,464 bytes; m3-spd-cb-ec source 6c7fc779, release 88fca728, 65,146
  bytes: byte-identical to P16 -> P17 PASS
## Ready for owners
- B1 / A3: w/t1-oddpos@a5c4683, w/t1-fault@9ec6155, w/t1-memprobe@7041dfa, w/t1-ep-repro@2264c28: four tools/-only
  scripts (never submitted, no play change) for checking the final dist/bot.py before the upload:
  `python tools/t1_oddpos.py --bot dist/bot.py --time 0.25` (also 0.5, and `--set guard`), `python tools/t1_fault.py
  --bot dist/bot.py --time 0.25`, `python tools/t1_memprobe.py --bot dist/bot.py --time 0.5`, `python
  tools/t1_ep_repro.py my_bot/bot.py`. Evidence: P3 / P3b / P8 / P9 above. Decision test: none (tools only).
  Risk: none for bot.py (t1_fault patches its own copy of the module)
- B1 / A3: w/t1-checkbot-mem@be5dc45: check_bot --long reports the bot processes' own peak memory (VmHWM sampled
  every 50 ms from /proc; the old ru_maxrss reading stays where /proc is missing). Evidence: release e02cce6b at 0.5 s
  329 MB FAIL -> 87 MB OK (0 FAIL, 0 WARN); a control bot holding 300 MB still FAILs at 318 MB (P10). Decision test:
  none (tools only). Risk: Linux only; a peak in the last 50 ms before a bot exits would be missed
## Asks
- B1 (release decision): P16 found nothing that blocks any candidate of the rebuilt list (fallback = main with
  time10, m3, m3-spd, m3-spd-cb, m3-spd-ec, m3-spd-cb-ec): all build, gate and pass the T1 suites on Py 3.11; worst
  0.518 s on the referee's clock at 0.5 s (inside the 50 ms grace); bot memory <= 88 MB. Earlier lists: P9, P12-P14
- B1 / A3: `check_bot.py --long` reports check_bot's OWN memory as "peak memory of a bot process" (252 MB at 0.25 s,
  329-334 MB at 0.5 s, FAIL): Linux keeps the parent's pre-exec high-water mark in each child's ru_maxrss (P7). The bot
  alone peaks at <= 92 MB over a 200-ply game at 0.5 s (P6, t1_memprobe). Please don't block the release on that line;
  the harness fix is ready on w/t1-checkbot-mem (see Ready for owners); main's check_bot.py is untouched
- B1: p1/buildA 813ef2b also fixes the 3 ep-key mismatches from s3_parity seeds 13 / 14 (discovered-check double
  push) and the pinned-pawn case from seed 31 (t1_ep_repro@2264c28: main 0/4, buildA 4/4). If Build A misses Friday
  06:00 IST, carrying the EP canonicalisation alone
  keeps s3_parity clean. Play impact is low (a wrong TT key for one ply), so this is not a release blocker
- A1 (DONE by A1 at 13:58, f60f159, verified in P16): p1/a1-r2-generic's _use_r2 calls globals(), which the organisers' code check bans
  (core/checks.py _BACKDOOR_FUNCS = globals / vars / locals; sys.modules is banned too), so any build containing it
  fails the release gate (check_bot code scan, validate.py) and would be refused at upload; p1/a1-tune05 merges it.
  A ban-free form: keep the explicit _r2_values() / _r2_set() pair and add the new names there. Evidence: P15(a)
- A1 (done by A1 at 12:24): tools/orders/freeze_candidates.txt lists m3-t10 and m3-pack-eq-t10 twice each
- (12:15 UTC) the four B1 items above are also posted as GitHub issue #2, opened with the user's OK
