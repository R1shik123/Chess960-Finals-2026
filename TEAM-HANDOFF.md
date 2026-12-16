# Team handoff: Chess960 finals

Snapshot pushed 2026-12-15 about 12:10 GMT from Om's laptop. Read START-HERE.md, PROMPT.md and RESEARCH.md for the full operating loop. This note covers what changed since that handoff.

## Layout

| Path | What it is |
|---|---|
| `START-HERE.md`, `PROMPT.md`, `RESEARCH.md`, `progress.md`, `SHA256.json` | The original finals handoff, unchanged |
| `work/finals/` | Old Windows PC series: 27 of 200 run200 games and 19 ladder games, plus all screens. Frozen evidence, do not append to it |
| `work/YSL-TWIZZY-IITB-CHESSBOT-EDITION/` | The competition kit |
| `laptop/` | The clean laptop series, created with `fresh_series.py`. Still running at push time |
| `laptop/MACHINE.md` | Hardware, Stockfish hash, concurrency and heat log for the laptop series |
| `outputs/parts/` | Historical qualifiers archive `Chessbot-handover.zip`, split because GitHub caps files at 100 MB |

Not in the repo: the Stockfish binary, the Python environment and the regenerated `Finals-handover.zip`.

## Rebuild the split archive

    cat outputs/parts/Chessbot-handover.zip.part-* > outputs/Chessbot-handover.zip
    sha256sum outputs/Chessbot-handover.zip
    # expect 0c6c17c1050b72f6606374d8aac23d1e2e1f28aec33abc004a1331a82954b3e8

On Windows use `copy /b part-00+part-01+part-02 Chessbot-handover.zip` in cmd. After that, every entry in `SHA256.json` should verify. `.gitattributes` disables line-ending conversion because the launchers pin file hashes.

## Set up

Python 3.11 with `chess==1.11.2` and `numpy==2.4.4`, from `work/YSL-TWIZZY-IITB-CHESSBOT-EDITION/requirements.txt`.

Download Stockfish 17.1 from https://github.com/official-stockfish/Stockfish/releases/tag/sf_17.1 and place it as the only file in `work/sf-audit/stockfish/` (and `laptop/work/sf-audit/stockfish/`). The launchers search for `*.exe`, so on Linux name it `stockfish.exe`.

- Laptop series binary: Linux x86-64 AVX2, SHA-256 `7fecbc0b26454b62be5e3b237b58dc5666401b56e520aeb1b0bf8f53fa8f2ef3`
- Old PC binary: Windows x86-64 AVX2, SHA-256 `5f95eaea0d4eb697381989187ce6eb4d6ad59283c34421765ecc73cdb09ba766`

`run200.py` and `ladder.py` refuse to continue when the binary hash differs from their pinned schedule. Never edit the stored hashes. With a different binary, start a new series with `python fresh_series.py <new sibling folder>`.

## Laptop series status at push

Updated 2026-12-15 12:25 GMT.

- Machine: Intel Core Ultra 7 255HX (20 cores), 30 GB RAM, Linux, on AC in the performance profile.
- run200 is complete: 200 of 200 games, 0 errors, 0 flags. Games 1 to 13 ran 2 at a time, the rest 12 at a time. Slowest returned move 1.026 s, inside the 1.05 s allowance.

| Test | Games | W | D | L | Score |
|---|---:|---:|---:|---:|---:|
| Pilot vs time10 | 100 | 38 | 26 | 36 | 51.0% |
| time10 vs Stockfish | 50 | 25 | 8 | 17 | 58.0% |
| Pilot vs Stockfish | 50 | 29 | 6 | 15 | 64.0% |

  - Pilot minus 50% vs time10: +1.0 points, 95% interval -9.0 to +10.5 by resampling 50 starts. No evidence Pilot beats time10.
  - Pilot minus time10 against the same Stockfish controls: +6.0 points, interval -8.0 to +20.0 over 25 starts. Inconclusive.
  - By level, time10 scored 81% / 61% / 31% and Pilot 66% / 69% / 56% against sf2300 / sf2500 / sf2600.
- Ladder (Pilot vs sf2600, one process, still running): 26 of 120 games, 7 W / 7 D / 12 L, 0 flags. The gate is 68 wins, so this rung looks unlikely to pass.
- Calibrated vs Pilot peer match (`laptop/work/finals/peer.py`, results in `peer-calibrated/`), complete 2026-12-15 13:37 GMT. Calibrated is Pilot with 11 retuned evaluation weights from `fit-frozen.json`. 240 games on 120 mirrored layouts that no training data, ladder, run200 or trial run used: 87 W / 77 D / 76 L, 52.3%. Paired over the 120 layouts: +2.3 points, 95% interval -2.9 to +7.3. 0 flags, slowest move 0.995 s. Inconclusive, so not promoted. The other 168 unused layouts are listed in `peer-calibrated/protocol.json` as `confirmation_reserve` and are still untouched. A refit with 100 more games gave almost the same weights, so no second retuned build was made.
- Cautious vs Pilot (`peer.py --a cautious --b pilot`, results in `peer-cautious/`), same 120 screening layouts: 73 W / 94 D / 73 L, exactly 50.0%, paired 95% interval -4.8 to +4.8, 0 flags. Not promoted.
- Draw leak (`drawleak.py`, `drawleak.jsonl`): Stockfish rescored every drawn laptop game at ply 120, 160 and the end. Repetition, insufficient-material and 50-move draws were all level. About 8 of the 200-ply draws were wins left unconverted, mostly K+Q (or rook plus minor) against a lone minor piece, where Pilot's mop-up did not apply because it only covered a bare king.
- `convert` build (`make_convert.py`): Pilot plus mop-up for a defender with no pawns, no rook or queen and one minor, when the attacker has a rook or queen and at least 8 points of pieces. Evaluation is unchanged for every other material set, mirror-symmetric, and identical between the board and core paths. Conversion suite (`conversion.py`, 220 Stockfish-verified won endgames, 1 s per move against full-strength Stockfish defence, 80-ply budget): convert mated 220/220, Pilot 215/220. Paired: convert-only 5, Pilot-only 0.
- Speed profile (`speed.py`): evaluation is about 40% of search time, but only 6.8% of evaluate calls repeat a position within a search, so an evaluation cache would save at most about 3%. Not pursued.
- `calconv` (`make_calconv.py`) = calibrated + the convert patch, the single candidate to test against time10. SHA-256 `86e225d1e1a43d4ca01d98d2111391872b73378e5f6bfab1508461c7d07d165a`, 68,258 bytes, LF line endings. Official `validate.py --round 3` steps 1 to 5 pass (structure, code scan, 0.29 s import, edge cases, two full games, slowest move 0.986 s). Steps 6 and 7 could not run because this kit copy is missing `examples/random_bot.py`; get the full kit before packaging anything.
- On the old PC the first 27 run200 games showed 3 errors including 2 Pilot timeouts. The laptop series had none, which points to the old PC's clock tails rather than the bot.
- audit.py, dashboard.py and cycle.py are running alongside. The laptop screen.py run on 76 new positions: no clear winner among protect, history and anchor_ep.
- No finals winner yet. time10 is still the submitted baseline. The surprise variant rule was still unknown.

## Rules for continuing

- One writer per experiment. The laptop is still writing to `laptop/work/finals/first200` and `ladder-pilot`. Do not run run200.py or ladder.py on these folders, or on the old `work/finals` ones, from another machine. Start your own series with `fresh_series.py` in a new folder and report it separately by machine.
- Game logs in this snapshot hold completed games only. Later laptop results will arrive in further pushes.
- Keep the submission rules in START-HERE.md: single bot.py, no engines, no neural networks, no books, truthful AI disclosure.

## Final status, 2026-12-15 15:40 GMT

Everything on the laptop was stopped on request at about 15:38 GMT. Each match finished its in-flight games first, so the logs hold only complete games. Nothing is running.

- **Confirmation, calconv vs time10** (`laptop/work/finals/confirm.py`, results in `confirm-calconv/`), stopped at **267 of 336 games**: 108 W / 77 D / 82 L, 54.9%. Over 133 complete layouts calconv is **+5.1 points, 95% interval +0.2 to +9.8**. 0 flags; slowest move calconv 1.004 s, time10 1.020 s.
  - The decision rule fixed in `confirm-calconv/protocol.json` was meant for all 336 games. This run is incomplete (35 layouts unplayed), so it is strong evidence for calconv over time10 but not the pre-registered result. The interval only just clears 0.
  - To finish it: on the laptop, delete `confirm-calconv/HOLD` and run `CONFIRM_WORKERS=12 python -u confirm.py` in `finals-laptop/work/finals`. It skips completed games and prints `DECISION:` at the end. Use one writer only.
- **Ladder:** stopped at 118 of 120 against sf2600, 40 W / 30 D / 48 L, 0 flags. The 68-win gate is out of reach, so Pilot fails this rung either way.
- `audit.py`, `dashboard.py` and `cycle.py` were stopped with `AUDIT-HOLD`, `DASH-HOLD` and `RND-HOLD`. The HOLD markers are not in the repo; remove them on the laptop before restarting anything.
- **Before any submission change:** get the full kit (this copy lacks `examples/random_bot.py`, so validator steps 6 and 7 cannot run), rerun `validate.py --round 3` on the exact package, and check the surprise variant rule once announced. Nothing was packaged or submitted.

## calvar candidate (branch calvar-variant-search, 2026-12-16)

The finals rule is a board subclass, so finals moves run on the python-chess path, where calconv never prunes. calvar is calconv plus per-variant pruning on that path, an atomic quiescence bug fix (king-exploding captures were being dropped), and tests. Standard Chess960 play is identical to calconv. Searches about 1 to 1.5 plies deeper at 1 s. Screening at 0.2 s: no-castling 76.8% (28 games) and atomic 67.3% (81 games) against calconv. Not packaged or submitted. Needs a 1 s confirmation under the real rule. Read `laptop/work/finals/CALVAR.md`. Prepared with Claude (AI assistant).
