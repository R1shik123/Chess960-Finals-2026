# B1 CONTEXT TRANSFER — YSL TWIZZY, Chessbot League 2026 (written Thu 10 Dec 2026 ~01:50 IST)

Read this first if you are taking over as B1 (builder). Everything needed to continue is here or linked.
The bot itself (architecture, full history, rejected ideas, lessons): ~/bc/BOT-HISTORY-AND-BEST.md (repo docs/reports/).

## 1. Who / what / deadlines
- Team YSL TWIZZY (Rishik Siripurapu, Ishan). IIT Bombay Quant Club Chessbot League. Only `my_bot/bot.py` is
  submitted (compacted release build) + `my_bot/README.md`.
- Repo (public until the Thursday freeze): R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION. ALWAYS pass
  `--repo R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION` to `gh` (bare `gh repo view` resolves to the organisers'
  upstream amritas191106/chessbot-league-starter-kit).
- Roles: B1 = builder (implementation, testing, packaging, RELEASE DECISION per D1-088). A1 = chat architect
  (Claude chat; sends "TO B1 (from A1, via Rishik)" rounds; pushes tools-only commits and branches p1/a1-*).
  Codex = reviewer (daily review). T1/T2/T3 = other agents (T2 speed branches w/t2-*). Ishan = Stockfish scoreboard.
- Deadlines (IST): Thu 10 Dec 19:30 freeze fallback ZIP + one row per candidate; Fri 11 Dec 06:00 pick finalist +
  combined confirmation match; Fri 17:30 release decision; Fri 18:00 submit (humans submit; B1 NEVER submits).
  Official deadline 11 Dec 23:59. Round 1 (0.25 s/move) 12 Dec, Round 2 (0.5 s) 12-13 Dec, finals 1 s.
- Escalation: everything goes to Rishik in chat (NOT GitHub issue #1) + ONE macOS notification per important event:
  `osascript -e 'display notification "<summary>" with title "B1 needs you"'`. No routine pings.

## 2. Hard rules
- Free resources only (GitHub Actions runners via tools/farm/farm.py; the Mac for fits/builds; never paid runners).
- Every item is built and tested; only a measured loss (SPRT H0, or failed non-regression for correctness/speed)
  drops it. Nothing removed without Rishik's approval: pause / supersede only.
- Merge only with: release gates (tools/release_build.py), check_bot, validate.py on Python 3.11 on the actual ZIP,
  size <= 97,000 B, imports only chess / numpy / stdlib, mirror (Docker) timing clean. Any code-caused time loss or
  crash stops merging; CPU-quota freezes (cpu.stat throttled >= 50 ms on that move) are environment events.
- No force-push (push under new branch names). Commit email 309395448+R1shik123@users.noreply.github.com; commit
  messages end with "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>". Never print/commit tokens. Don't edit
  core/ or kit files. W stays a readable dict in source (release build packs it).
- Weights are self-distilled (Texel 1, p2-loop 2B/4B/5B, own-search labels). Stockfish only for testing/analysis —
  README says so. Every Stockfish-label refit lost (6 Dec -61; tonight W1 -87, W1c -34, W1d +1.6 flat). Lane closed.

## 3. Current state of main (origin/main ~f57efe7; bot code = 926fa97)
- 926fa97 = Stack-1 + README + time10. Release sha256 860f90cb... (63,464 B, built with
  `tools/release_build.py --allow-past-limit-ms 15`). Kit: `~/bc/ysl-sw/dist/ysl_twizzy_926fa97_kit.zip`
  (sha d35d1c34..., validate PASSED). NOT yet confirmed by the final A/B.
- CONFIRMED FALLBACK: main e716f0c, release e02cce6b (63,463 B), kit `~/bc/ysl-sw/dist/ysl_twizzy_e716f0c_kit.zip`
  sha 89463e3d... (has README). Older fallback: release 696d99f7 / ZIP 799a1481 (5c895d5).
- Merged tonight (all in versions/CHANGELOG.md):
  1. CLOP Round-2 values into R2_PARAMS (7a3ae1e): 0.5 s H1 +21.6; 0.25 s untouched.
  2. STACK-1 (dc49c41): Codex evasion/quiet-mate patch + mop-up part 1-2 (USE_MOPUP2) + passer-king (USE_PASSER_KING,
     PASSER_KING 1): 0.25 s H1 +56.5 +/- 20.8; 0.5 s H1 +49.9 / +42.4; mirror 0 time losses.
  3. README (e716f0c) from p1/a1-readme (approved via Rishik).
  4. time10 (926fa97): HARD_MARGIN -0.010 AND HARD_STOP 1.1 (BOTH needed) = deadline limit + 10 ms. Ladders 2016 g per
     clock: forfeits 3/270k (0.25), 6/277k (0.5) = freeze rate; max non-freeze +12.8 / +17.4 ms. Post-merge smokes
     clean (one 0.25 forfeit = CPU-quota freeze, 100 ms throttled).
- Stockfish scoreboard (Stack-1 release, holdout starts): SF2300 0.25 s 41.6% (old main 38.6%); SF2300 0.5 s 46.5%
  (old 47.8%, noise); SF2100 0.25 s 55.2%.
- Contempt stays 10 (c50 vs SF1800/2100 and c20 vs half-time copy: no significant points gain).

## 4. Finalist rules (B1 decision, adopted from A1 round 27; in docs/reports/overnight-2026-12-09.md)
Base = current main. Nothing undecided at Fri 06:00 ships.
- Speed bundle (p1/a1-speedstack f00e797 = gen-loops + make-locals + attacked-filter; exact, +2.5% on 3.11): IN
  unless its non-regression is H0.
- Mop-up part 3 (p1/a1-mopup3 2d423ac; mate test 13/13): IN unless H0.
- TEMPO 14: 0.25 s H1 +18.1 +/- 12.2 (2232 g); needs 0.5 s [-10,0] (tempo14-05 running) -> IN on pass.
- Everything else H1 only: corner bishop, NMP_EVAL_DIV=200, USE_SQUARE (non-regression), lazy qsearch (0.5 only ->
  via R2_PARAMS), eval cache (speed; merge only if non-regression passes AND it shows a real gain).
- Rejected: eval pack (safe checks + low mobility) H0 twice (incl. pack vs m3 744 g H0); early queen H0; safe checks
  H0; quiet SEE undecided at cap; S11 v2 modes undecided; CLOP path-A H0; Texel W1/W1c/W1d; Build A3 (terminal-cache
  fix) undecided (0.25 -4.2 at 6324 g; 0.5 still running ~-1.3) — not in the finalist unless Rishik wants it.
- CONFIRMATION before Fri 06:00: build the finalist (main + passed items) with FINAL=1 (README gate) and
  ALLOW_PAST_LIMIT_MS=15 via `bash tools/orders/a1-stack.sh NAME origin/main <branches> -- <SWITCH=VALUE...>` or by
  hand; T1 suites; then the combined finalist vs the confirmed fallback release e02cce6b at both clocks,
  >= 3,000 games each, lower 95% bound > -10, 0 extra (non-freeze) time losses. Individual new items are A/B'd
  against their own parent (current main release 860f90cb or the option-off build). Fail -> drop newest non-exact item, re-confirm. Then build kit, validate, sha256, notify.

## 5. Tests in flight (Thu ~01:50 IST) — results land in ~/bc/ysl-sw/runs/sw/<name>.log
| name | what | bounds | latest |
|---|---|---|---|
| sp-025 / sp-05 | speed bundle release c0d4d1f0 vs e02cce6b | [-10,0] | 0.25 1488 g (resumed); 0.5 720 g +9.7 +/- 21.5 |
| m3-025 / m3-05 | mop-up 3 (2d423ac) vs Stack-1 release | [-10,0] | 0.25 2604 g (resumed); 0.5 1260 g +7.4 +/- 15.4 LLR 1.49 |
| tempo14-05 | TEMPO 14 vs 7 on main 926fa97 | [-10,0] | 90 g (resumed) |
| ec-025 / ec-05 | eval cache p1/evalcache 9afa655 (release c71df29c) | [-10,0] | 0.25 1736 g -10.8 (resumed); 0.5 900 g +4.6 |
| lazy-05 | lazy qsearch p1/main-lazy, USE_LAZY=1 LAZY_MARGIN=254 | [0,10] | 1080 g +5.5 +/- 17.7 |
| cbishop-s1-025 | corner bishop on Stack-1 (p1/stack1-cb) | [0,10] | 3348 g +5.3 +/- 9.7 |
| nmpev-025 / nmpev-05 | NMP_EVAL_DIV=200 (p1/a1-nmpev-square aeaa903) | [0,10] | +18.1 +/- 16.2 (1116 g) / +6.6 (900 g) |
| square-025 | USE_SQUARE=1 (same branch) | [-10,0] | 1488 g +14.0 LLR 2.66 (near H1) |
| c20-self | CONTEMPT 20 vs 10 self-play | [-10,0] | 1860 g +1.5 (contempt decision already: stays 10) |
| buildA3-05 | Build A3 0.5 s | [-10,0] | 3120 g -1.3 +/- 10.3 |
CLOPs: t0_qs 406/480 (ASP 89 / QS_CHECK 520 / DELTA 237), r2_qs 372/480 (88 / 498 / 235), lazyM025 187/300 (374).
When a CLOP finishes: confirmation SPRT (0.25 values [0,10] at 0.25 on main; r2 values via R2_PARAMS path C at 0.5).

## 6. How to operate
- Resume everything after any reboot / network loss: `bash ~/bc/RESUME-B1.sh` (repo copy
  docs/reports/b1-resume-2026-12-09.sh). Farm state is per wave in `<worktree>/runs/farm-<name>.json`; resume with
  `cd <worktree> && python tools/farm/farm.py resume runs/farm-<name>.json >> ~/bc/ysl-sw/runs/sw/<name>.log`.
  A run that loses network 3 waves in a row writes "result: undecided" (dropped) — just resume it.
- Python: /Users/rishik/bc/YSL-TWIZZY-IITB-CHESSBOT-EDITION/venv/bin/python (3.11.9; measure speed ONLY on 3.11).
  Stockfish / fastchess: YSL-TWIZZY-IITB-CHESSBOT-EDITION/tools/bin/ (set STOCKFISH_PATH, FASTCHESS for sprt.py).
- Launch an A/B (GitHub runners): `python tools/farm/farm.py run --name N --a my_bot --b my_bot --a-opt X=1
  --b-opt X=0 --st 0.25 --ts 2 --nps-ref 29000 --ref <pushed sha> --actions --only '' --save-pgn --actions-conc 2
  --starts holdout --actions-shards 6 --elo0 0 --elo1 10 --max-games 6000`. Release-bytes tests: --a versions/rel_*.py
  --b versions/rel_*.py (files must exist AT the --ref commit). Fixed-node screen: --nodes 12600 (no --starts).
  Docker mirror: --docker --no-sprt. --actions can't use custom books.
- Watcher (wakes the agent on new results): `bash ~/bc/ysl-sw/runs/sw/watch8.sh` (run in background, attached).
- Timing gate analysis: `python ~/bc/texel/ladder_timing.py <worktree>/runs/farm/<run> <limit_ms>`.
- Release: `python tools/release_build.py [--allow-past-limit-ms 15] --out X.py` (gates: imports, bench = source,
  selftest, check_bot, validate). Kit: copy dist/ysl_twizzy_r1_kit, drop in release bot.py + README, run
  validate.py + make_submission.py inside, zip, sha256.
- Regressions: tools/regress_limit_cache.py, regress_qs_cache.py, regress_c1c2.py (Build A branches),
  tools/regress_parity.py (Chess960/SEE/insufficient), tools/a1_train/mate_technique.py (needs --on where relevant).
- Notes log: ~/bc/ysl-sw/runs/sw/overnight-notes.txt (copy in docs/reports/). Full results table:
  docs/reports/overnight-2026-12-09.md on main. Worktrees: ysl-sw (p1/buildA2), ysl-stack1 (detached main), ysl-ec,
  ysl-sp, ysl-m3p, ysl-mlazy, ysl-c3b, ysl-s1cb, ysl-r2, ysl-evm, ysl-evz, ysl-qsee, ysl-texel, ysl-lazy, ysl-mac,
  ysl-history, ysl-gui, ysl-lichess, ysl-oracle, ysl-p12, ysl-gl. Archive of old run data: GitHub release
  archive-runs-2026-12-09.

## 7. Gotchas learned tonight
- `pgrep -f "a\|b"` does NOT alternate — kill each pattern separately (several "paused" runs kept running).
- Farm options parse by the default's type: a bool default turns "2" into True (S5 bug). Multi-valued switches need
  int defaults. TEMPO option sticks (on_options_changed doesn't rebuild W).
- Control files (versions/*.py) must exist at the tested ref or every shard fails ("uciok" timeout, 0 games).
- macOS multiprocessing needs `if __name__ == "__main__"` (spawn loop otherwise).
- /private/tmp is cleared on reboot; keep artefacts under ~/bc. `xz` CLI absent (use gzip / tar -z).
- The oracle (win% per move) does not predict games for W changes; use fixed-node screens.
- release_build gate can flake with check_bot timing WARNs under Mac load — rerun; bytes are identical.
- A1's mate_technique had an illegal KBNK start (fixed on main 71c180f).

## 8. Next actions in order
1. Make sure the four resumed runs (ec-025, m3-025, sp-025, tempo14-05) are progressing; keep the watcher running.
2. On sp H1 (both clocks) -> merge speed bundle (release gates with --allow-past-limit-ms 15, CHANGELOG line, smoke).
3. On m3 H1 (both) -> merge mop-up part 3 (+ mate test 13/13).
4. On tempo14-05 pass -> TEMPO 14 into W ('TEMPO': 14) and merge.
5. Square / NMP_EVAL / corner bishop / lazy (0.5 via R2_PARAMS) only on H1 (+ 0.5 check for 0.25 winners).
6. Thu 19:30: freeze fallback ZIP + table (one row per candidate: switches, base, games, Elo +/-, LLR, time losses,
   decision). `bash tools/orders/a1-freeze.sh` rebuilds candidates with hashes.
7. Fri 06:00: finalist confirmation A/B (section 4), then kit + validate + sha256 + notification to Rishik.

## 9. A1 deltas, Thu 03:50 IST (supersede earlier A1 messages where they differ)
- FINALIST at Fri 06:00: `bash tools/orders/a1-finalist.sh m3-spd-x [USE_CORNER_BISHOP=True] [NMP_EVAL_DIV=200]
  [USE_SQUARE=True] [W:TEMPO=14]` on main >= 8d597a7. m3-spd-x = main + m3 + TESTED speed bundle (release c0d4d1f0) +
  corner bishop + nmpev/square code, all OFF (bench 83371 = m3). Pass ONLY H1 items; drop m3 / speed lines for any
  item that ends H0. TEMPO goes in as W:TEMPO=14 (edits W). Script runs FINAL=1, all gates, mate test, prints hashes.
- release_build.py derives the timing allowance from HARD_MARGIN (main 91f7605): no --allow-past-limit-ms flag needed.
- Lazy qsearch, only if lazy-05 passes: merge p1/a1-lazy-r2 (b3abb42) = USE_LAZY / LAZY_MARGIN in R2 lists +
  R2_PARAMS {USE_LAZY: True, LAZY_MARGIN: 254} (off at 0.25 s, verified).
- Do NOT merge T3's w/t3-square (same names as A1's USE_SQUARE under test; weaker).
- Since main b33b283, 0.5 s option tests on R2 keys (FUT_MARGIN / LMR_* / NMP_BASE / RFP_MARGIN) work; before it they
  were silently replaced by R2 values. Checked: tempo14-05 (TEMPO not set by R2_PARAMS), nmpev-05, lazy-05 are valid.
- Optional if runners idle: ROOT_NODE_ORDER=1 at 0.5 s [0,10] on p1/a1-tune05b (3896c21). No more CLOPs.
- Eval cache (ec-025 -10.8) expected to drop; not in m3-spd-x.

## 10. STATUS AT HANDOVER (Wed 09 Dec 22:39 GMT = +5:30 IST) — supersedes the table in section 5
All 16 farm runs + 3 CLOPs alive. Resume list regenerated from live processes: ~/bc/RESUME-B1.sh (16 farm + 3 CLOP).
| run | bounds | games | Elo | LLR |
|---|---|---|---|---|
| sp-025 | [-10.0, 0.0] | 1488 | +11.0 +/- 15.1 | 2.19 |
| sp-05 | [-10.0, 0.0] | 900 | +5.8 +/- 19.1 | 0.89 |
| m3-025 | [-10.0, 0.0] | 2604 | -5.1 +/- 10.9 | -0.26 |
| m3-05 | [-10.0, 0.0] | 1260 | +7.4 +/- 15.4 | 1.49 |
| tempo14-05 | [-10.0, 0.0] | 90 | +86.7 +/- 64.9 | 0.72 |
| square-025 | [-10.0, 0.0] | 1860 | +10.1 +/- 13.3 | 2.61 |
| nmpev-025 | [0.0, 10.0] | 1488 | +11.9 +/- 14.0 | 1.23 |
| nmpev-05 | [0.0, 10.0] | 900 | +6.6 +/- 18.8 | 0.22 |
| cbishop-s1-025 | [0.0, 10.0] | 3720 | +6.0 +/- 9.3 | 0.67 |
| lazy-05 | [0.0, 10.0] | 1260 | -0.0 +/- 16.5 | -0.52 |
| ec-025 | [-10.0, 0.0] | 2108 | -8.9 +/- 12.4 | -0.98 |
| ec-05 | [-10.0, 0.0] | 1080 | +7.1 +/- 17.0 | 1.22 |
| c20-self | [-10.0, 0.0] | 2232 | +1.9 +/- 12.3 | 1.33 |
| buildA3-05 | [-10.0, 0.0] | 3240 | -1.3 +/- 10.1 | 0.93 |
| sf2300-t10-025 | no-sprt | 0 | — | — |
| sf2300-t10-05 | no-sprt | 0 | — | — |

Reading: speed bundle and m3 leaning pass (merge-gate items, in unless H0); square closest to H1 (LLR 2.61); NMP_EVAL 0.25 promising; corner bishop / lazy flat; eval cache 0.25 leaning fail; tempo14-05 early. sf2300-t10-* = SF2300 scoreboard of main 926fa97 (time10), paired with Wednesday's Stack-1 runs (41.6% at 0.25 s, 46.5% at 0.5 s).
Note: square-025 uses non-regression bounds [-10,0] (A1 round 24: USE_SQUARE fires only in pawn endings), so its H1
means "no loss"; treat that H1 as qualifying USE_SQUARE for m3-spd-x (correctness-type item). NMP_EVAL_DIV, corner
bishop and lazy need H1 on [0,10]. TEMPO 14 has 0.25 s H1 [0,10] and needs tempo14-05 [-10,0] H1.

## 11. FREE COMPUTE ONLY — and how the GitHub runners are used
**Rule (Rishik / A1, binding): every order must run on free resources.** Never larger/paid runners, never paid cloud,
never anything that bills. If a job can't run free, it doesn't run — ask Rishik.

**Why GitHub Actions is free for us:** the repo R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION is PUBLIC, and standard
`ubuntu-latest` runners are free for public repos. The account (GitHub Pro) runs up to 40 jobs at once
(`ACCOUNT_JOBS = 40` in tools/farm/farm.py). `farm.py --actions` REFUSES to run if the repo turns private (minutes
would then be billed), so when the repo goes private after the freeze, only the Mac is left (tools/sprt.py locally).
Only standard runners: never change `runs-on:` to a larger runner label.

**How a test runs on the runners:**
1. Commit and PUSH the code under test (plus any versions/*.py control file it needs — it must exist at that commit).
2. On the Mac, start the orchestrator: `python tools/farm/farm.py run --name NAME ... --ref <sha> --actions --only ''`
   (full example in section 6). `--only ''` = no local workers, runners only.
3. farm.py dispatches the workflow `.github/workflows/farm-batch.yml` (`workflow_dispatch`, inputs: ref, a, b,
   a_opts, b_opts, mode, value, pairs, shards, start). One dispatch = one "wave": a matrix of up to 32 shards; each
   shard is one 4-vCPU runner playing `pairs` game pairs via tools/sprt.py --no-sprt on its own disjoint slice of the
   opening book, then uploads results.json + PGN (+ Docker timing logs in docker mode) as artifacts.
   - Timed games are clock-scaled per runner (`--ts 2 --nps-ref 29000`: each runner's bench nodes/s scales `st`), so
     different CPUs play at arena-equivalent strength. `mode docker` = arena emulation (own container per bot per game,
     1 CPU, 256 MB, real seconds, cpu.stat logged).
4. farm.py polls the wave (`ghapi.POLL = 180 s`, ETag conditional requests: unchanged polls are free), downloads
   artifacts into `<worktree>/runs/farm/<name>/<run_id>/`, adds the games to the SPRT, saves state to
   `<worktree>/runs/farm-<name>.json`, and dispatches the next wave until H0 / H1 / --max-games.
5. Waves are sized to the free job slots (other workflows keep `OTHER_RESERVE = 4` slots each, e.g. datagen).
   With many tests in flight, waves queue on GitHub — that is normal; results just arrive later.
**API budget:** 5,000 REST calls / hour. ghapi.wait_budget() sleeps when < 20% remains. Check with
`gh api rate_limit -q .resources.core.remaining`. Keep total tests reasonable (~20 at once is fine).
**Network loss / laptop closed:** runners keep playing the wave already dispatched, but the Mac orchestrator can't
collect; after 3 failed dispatches it writes "result: undecided ... dropped". Just resume it
(`farm.py resume runs/farm-<name>.json`, or `bash ~/bc/RESUME-B1.sh`). No games are lost.
**Stopping a test:** kill its local farm.py process (`pgrep -f "farm-<name>.json"` for resumed runs,
`pgrep -f -- "--name <name> "` for fresh runs — one pattern per pgrep). The wave already on GitHub finishes on its own.
**Other free workflows:** datagen.yml (self-play data, 20-40 shard matrix, ~60 min/shard), lichess-bot.yml (Lichess
bot; token only from the env secret LICHESS_BOT_TOKEN, never printed).
**The Mac (free, local):** fits (tools/tune.py), builds, release gates, kits, timing analysis, overflow games
(tools/sprt.py with FASTCHESS / STOCKFISH_PATH set). Max 4 performance cores; keep it awake with `caffeinate -i`.
Mac timings are never used for release decisions (only the Docker mirror on runners).
