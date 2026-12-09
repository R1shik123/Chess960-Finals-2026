# T1-safety
chat: 7c3a      started: 2026-12-09 11:00 UTC      status: active (paused 11:30 UTC: failing release check reported, see Asks)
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
- P7 (added 11:22 UTC after P6, before measuring this) check_bot's own process reaches the ~250 MB and its --long
  children inherit it in ru_maxrss | `check_bot.py --long --time 0.25` on dist/bot.py run in-process by a wrapper that
  prints check_bot's own VmHWM and RUSAGE_SELF / RUSAGE_CHILDREN maxrss at exit | the three numbers | self VmHWM >= 200 MB
  and children maxrss within 5 MB of it: artifact confirmed; self < 200 MB while children >= 200 MB: real, contradicts P6
## Trials (every one, failures too)
- 2026-12-09 11:05 main@6a1ea58 (bot.py = b4e5253) `PYTHONHASHSEED=0|0|4242|4242 py3.11 tools/bench.py`, then
  `python3.12 tools/bench.py` -> 80642 nodes in all 5 runs, per-position lines identical (one md5 for 5 runs) -> P4 PASS
- 2026-12-09 11:06 `py3.11 -c "print(hash(None))"` in 5 fresh processes -> 5 different values; 3.12: 5 x 4238894112 ->
  P4 FINDING, low priority (variant path only, D1-085): _key_any hashes python-chess's _transposition_key(), which holds
  None when there is no legal ep, so variant TT indices differ per process on 3.11. _key_std (standard boards) uses 64.
- 2026-12-09 11:08 `py3.11 tools/release_build.py` -> dist/bot.py 63,463 bytes, sha256 e02cce6b... (= CHANGELOG
  Stack-1 bytes); gates OK: bench 80642, selftest 12/12, check_bot 0 FAIL 0 WARN, validate.py PASSED -> reproducible
- 2026-12-09 11:10 `py3.11 tools/check_bot.py --long --time 0.25` (source) -> 1 FAIL = size 130 KB (source only; the
  release is 63 KB), 1 WARN "peak memory of a bot process: 252 MB (limit 256 MB)"; game 1-0 mate, 109 plies; slowest
  0.248 s -> size FAIL expected; memory WARN -> P6
- 2026-12-09 11:15-11:21 w/t1-memprobe `py3.11 tools/t1_memprobe.py --bot dist/bot.py --start 7 --time T [--fat]` ->
  bot VmHWM: lean 0.25 s 82 MB (180 plies), fat 0.25 s 69 MB (81 plies, parent 44 MB), lean 0.5 s 92 MB (200 plies),
  fat 0.5 s 88 MB (144 plies, parent 47 MB); ru_maxrss equal to the bots' VmHWM in every arm -> P6: the bot's own
  peak is <= 92 MB over a full 200-ply game (PASS for memory, P5's threshold applies to this number); the inheritance
  mechanism is NOT shown with a 3-position fat parent (parent too light) -> P7
- 2026-12-09 11:24 main@f4d07ec, dist/bot.py e02cce6b: `check_bot.py --bot dist/bot.py --long --time 0.25` run through
  runpy by a wrapper that prints /proc/self VmHWM and getrusage at exit -> check_bot itself VmHWM 252 MB, RUSAGE_SELF
  251 MB, RUSAGE_CHILDREN 251 MB -> P7 CONFIRMED at 0.25 s. Same run as P1 release 0.25 s: 0 FAIL, 1 WARN (that memory
  line), 1-0 mate after 141 plies, slowest 0.248 s on the referee's clock
- 2026-12-09 11:27 dist/bot.py e02cce6b `py3.11 tools/check_bot.py --bot dist/bot.py --long --time 0.5` -> 1 FAIL
  "peak memory of a bot process: 329 MB (limit 256 MB)"; 0-1 mate after 96 plies; slowest 0.498 s -> FAILING RELEASE
  CHECK: stopped and reported. Evidence says the line is check_bot's own memory, not the bot's: P7 (equal at 0.25 s;
  0.5 s not measured yet) and P6 (bot alone <= 92 MB, 200 plies at 0.5 s). Likely cause, static read, NOT measured:
  check_bot.py:192 loads a fresh bot module per variant (10 in one process) and the bot's gc.disable() leaves each
  dropped module's cycles (module dict <-> function globals) uncollected
- P1 source 0.5 s: not run (stopped). P2, P3: not started
## Ready for owners
- (none yet)
## Asks
- B1 / A3: `check_bot.py --long --time 0.5` FAILs memory on the release dist/bot.py e02cce6b (329 MB). Please confirm it
  is a harness artifact (P6, P7) and not a release blocker; a harness fix would report the worker's own VmHWM, as
  tools/t1_memprobe.py on w/t1-memprobe (7041dfa) does. I am not editing check_bot.py (owners' tool)
