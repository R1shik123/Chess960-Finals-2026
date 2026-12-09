# T1-safety
chat: 7c3a      started: 2026-12-09 11:00 UTC      status: active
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
## Trials (every one, failures too)
- (none yet)
## Ready for owners
- (none yet)
## Asks
- (none)
