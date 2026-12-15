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

- Machine: Intel Core Ultra 7 255HX (20 cores), 30 GB RAM, Linux, on AC in the performance profile.
- run200: 159 of 200 games, 0 errors, running 12 games at a time (`FINALS_WORKERS=12`). Slowest returned move 1.026 s, inside the 1.05 s allowance. The CPU runs at about 90 to 103 C and is heat-limited, so more workers would not help.
  - Pilot vs time10: 79 games, 30 W / 21 D / 28 L, 40.5 points (51%).
  - Controls vs SF2300/2500/2600: time10 40 games 22/5/13, Pilot 40 games 25/4/11.
- Ladder (Pilot vs sf2600, one process): 17 of 120 games, 4 W / 4 D / 9 L, 0 flags. The gate is 68 wins.
- audit.py, dashboard.py and cycle.py are running alongside. The laptop screen.py run on 76 new positions: no clear winner among protect, history and anchor_ep.
- No finals winner yet. time10 is still the submitted baseline. The surprise variant rule was still unknown.

## Rules for continuing

- One writer per experiment. The laptop is still writing to `laptop/work/finals/first200` and `ladder-pilot`. Do not run run200.py or ladder.py on these folders, or on the old `work/finals` ones, from another machine. Start your own series with `fresh_series.py` in a new folder and report it separately by machine.
- Game logs in this snapshot hold completed games only. Later laptop results will arrive in further pushes.
- Keep the submission rules in START-HERE.md: single bot.py, no engines, no neural networks, no books, truthful AI disclosure.
