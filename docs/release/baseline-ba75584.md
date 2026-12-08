# Rollback baseline: main ba75584 (frozen Tue 8 Dec, ~19:30 London)

The fallback candidate for Friday's release decision (A1 B.1 / Codex timeline). Bot code identical to 1130e73 (arenafix merge).

## Identity
- Commit: ba75584 (bot.py last changed in 1130e73).
- Release `dist/bot.py` (tools/release_build.py, python-minifier 3.4.0, names kept): 59,338 bytes,
  sha256 `bb5b59aa7969f77d8d3c9b7a09930f1bfb44d6cf5d6ae51e92e56db7221ae6ec`.
- ZIP `dist/baseline-ba75584.zip` (bot.py + my_bot/README.md, zip -X): sha256
  `28d0504d2bc43af2432b29be21d5bd31eb591d6390322b39eebd0f559a5cf6ea`.
- Gates: bench 89641; selftest 12/12; check_bot 0 FAIL / 0 WARN; validate.py PASSED (3.11); imports chess, gc, math,
  operator, random, time.

## Flags per clock
- Both clocks: USE_CORE, USE_QS_TT, USE_QS_STATIC, USE_THREATS (29 / 29 / 28), USE_TIME_GUARD; HARD_MARGIN 0.005,
  HARD_STOP 1.0; CLOCK_BATCH 256, CLOCK_NEAR 0.030; TT 2^18.
- 0.5 s only: R2_PARAMS = {} (overlay mechanism present, empty).
- Off: USE_HLMR, USE_FSEE, USE_WINCONT, USE_PANIC, USE_MTEXT, USE_PASSER_KING, USE_SHELTER960, USE_CORRIDOR,
  USE_DEVDEF.

## Test infrastructure
- Strength SPRTs: GitHub-hosted ubuntu-latest (4 vCPU), fastchess, 2 games per runner, ts2 (clock scaled by the bench
  of the fixed reference bot versions/nps_ref.py to nps_ref 29000), holdout starts.
- Timing gates: arena mirror (organisers 25c54ce): Docker python:3.11 + chess 1.11.2 + numpy 2.4.4, --cpus=1 quota,
  --memory=256m --memory-swap=256m, --network none, --pids-limit 32, fresh container per bot per game, 2 games per
  4-vCPU runner, per-move cpu.stat logging. Baseline: 0.25 s 300 g 0 TL, slowest 253 ms; 0.5 s 200 g 1 TL from one
  quota freeze (throttled 100,988 us), all other moves <= limit + 5 ms.
- Stockfish 19 (Threads 1, Hash 16, UCI_LimitStrength + UCI_Elo), half our time per move (kit convention).
- Opening pools: chess960.epd (960); chess960_holdout.epd (240, tests); chess960_tune.epd (720, tuning / data);
  chess960_r6.epd (node-limited book); chess960_ply68.epd (3,487, tuning only); conversion_audit.epd (334);
  chess960_confirm.epd (480, FINAL frozen-build confirmation only).
- Workers: ~40 concurrent Actions jobs (GitHub Pro; standard runners only); the Mac (4 performance cores) for fits,
  builds, orchestration, overflow.

## Feature status (planned / implemented / locally verified / match-tested)
| feature | status |
|---|---|
| S3 Core board + search | match-tested, merged |
| QS_STATIC | match-tested (pure speed), merged |
| E1 threats | match-tested, merged |
| margin 0.005 + time guard | match-tested (+94.6 / +35.1), merged |
| rook tables | match-tested (pure speed +2.1%), merged |
| arenafix (limit nodes, draw guard, guard -40) | locally verified + Docker, merged |
| integrity fixes (QS_TT switch, NODE_LIMIT clamp, R2 overlay) | locally verified, merged |
| C1 strict mode tags | match-tested: H0 -14.4 (dropped) |
| C1b lower-bound reuse | locally verified (Ra8#), match-testing |
| C2 limits / draws | locally verified (4 regressions), match-testing |
| C3 direct quiet checks (A1) | locally verified, throughput testing |
| S11 modes 1 / 2 (A1) | implemented, match-testing |
| lazy eval, qsearch only | implemented, CLOP running |
| time push (deadline >= limit) | implemented (options), ladder running |
| CLOP groups T0 / R2b | running |
| E4 king-relative tables | match-tested: H0 x 3 (removed) |
