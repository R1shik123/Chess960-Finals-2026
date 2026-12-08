# Test lanes (who runs what)

One row per lane. To take a lane: put your name in **Owner**, set **Status**, commit, push. To give one back:
set Owner to `open`. B1 updates its own rows; anyone may add a row.

Runs on your own account use your own API budget (5,000 requests / hour per user) and, on your own fork, your own
Actions runners. The farm tools take the repository from `FARM_REPO` (default: R1shik123's repo).

| # | Lane | Owner | Status |
|---|------|-------|--------|
| 1 | Margin: HARD_MARGIN 0.005 + USE_TIME_GUARD (merged 0b5662e); confirming SPRT 0.005 vs 0.060 at both clocks (pinned Docker) | B1 | running |
| 2 | DELTA ladder (pinned, fresh container per game): 0.005 passed (1,024 g at 0.25 s + 512 at 0.5 s, 0 TL, slowest 263 / 505 ms) | B1 | done |
| 3 | Scoreboard on the current main: stockfish2100 at 0.20 / 0.25 / 0.5 s (+ stockfish2300), Ishan's fork | Ishan | Both f6065e8 and 1130e73 scoreboards are complete. C3 scoreboard follows. |
| 4 | Texel loop on the current main: every W merge needs H1 [0, 10] at 0.25 s AND [-10, 0] at 0.5 s (R2d), stockfish2400 at both clocks not worse than 1 SE, release-build gates | Ishan | Round 6 relabel completed at 16,000 nodes (116,273 rows). A passed offline and release checks. The 0.25 s gate is running. |
| 5 | Search-tweak SPRTs: Q9 `USE_MTEXT=1`, Q7 `USE_WINCONT=1` on f6065e8 (margin 0.010); B1 does the R9 re-check on the current main before any merge | Ishan | running |
| 6 | S4 lazy evaluation: timed CLOP of LAZY_MARGIN (150-600) at both clocks, then SPRT (branch p1/lazy3) | B1 | running |
| 7 | E4 incremental king-relative tables: SPRT (branch p1/e4inc2) | B1 | running |
| 8 | CLOP, node-limited, S3 base: T0 (0.25 s) pruning + LMR/NMP; R2b (0.5 s) LMR + pruning | B1 | running |
| 9 | Mac lane (local, scaled by versions/nps_ref.py; no API budget): Q9 handed to Ishan; next: node-limited CLOP shards / residual-table fits | B1 | idle |
| 11 | One-lookup rook / queen attacks (p1/rooktab): in-game nodes/s comparison, merge on a gain | B1 | running |
| 10 | RC1, Wed 08:00 IST: release gates, Docker at both clocks, gauntlet SF1500-3000 at both clocks | B1 | scheduled |

## How to run a lane on your own account

1. Fork the repo, enable Actions on the fork (Settings -> Actions), keep the fork's `main` in sync with ours.
2. `gh auth login` as yourself. Push the commit you test to your fork; `--ref` must be its full SHA.
3. Every command with `FARM_REPO=<you>/YSL-TWIZZY-IITB-CHESSBOT-EDITION`. Examples:

```bash
# scoreboard (lane 3)
FARM_REPO=<you>/YSL-TWIZZY-IITB-CHESSBOT-EDITION python tools/farm/farm.py run --name ish-sf2100-025 \
  --a my_bot --b stockfish2100 --st 0.25 --no-sprt --max-games 400 --actions-shards 4 --actions-pairs 50 \
  --ts 2 --nps-ref 29000 --ref <SHA> --actions --only '' --starts holdout --save-pgn
# search tweak (lane 5)
FARM_REPO=<you>/YSL-TWIZZY-IITB-CHESSBOT-EDITION python tools/farm/farm.py run --name ish-q9-025 \
  --a my_bot --b my_bot --a-opt USE_MTEXT=1 --st 0.25 --elo0 0 --elo1 10 --max-games 6000 --actions-shards 6 \
  --ts 2 --nps-ref 29000 --ref <SHA> --actions --only '' --starts holdout --save-pgn
```

## Rules for every lane

- Test on the current main and its margin (never the old HARD_MARGIN 0.060). The commit must contain
  `versions/nps_ref.py` (the fixed clock-scale bot).
- Merge rules R4: SPRT H1 at one clock and [-10, 0] at the other; stockfish2400 at both clocks; check_bot and the
  release build (`python tools/release_build.py`, Python 3.11: all gates OK); a CHANGELOG line; one merge at a time;
  re-check (R9) if main changed under you.
- Any time loss or crash in a test: stop all merging and tell B1.
- Results go in `versions/CHANGELOG.md` (merges and rejects) with games, Elo +/- and the commit.
