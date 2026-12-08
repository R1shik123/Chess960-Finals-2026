# Chessbot League 2026 - competition context for every agent (7 Dec 2026)

Sources: the official `problem_statement.pdf` (text copy: `docs/kit/problem_statement.txt`), the organisers' starter-kit
README (`README.md`) and referee code (`core/`, identical to the arena's), and organiser answers in the participants'
WhatsApp group. Marked **[official]**, **[kit]**, **[organisers, WhatsApp]** or **[team]** (our own decisions, not rules).

## 1. Hard rules - a violation means a lost game or disqualification
**Submission** [official]
- Exactly one file, `bot.py`, **at most 100 KB** (the validator's limit is 100 x 1024 = 102,400 bytes, counted as raw
  bytes: keep LF line endings), zipped with a short README.md (`python make_submission.py`). Only `bot.py` runs: no helper
  modules, no data files.
- It must define `get_move(board: chess.Board, time_limit: float) -> chess.Move` and return a move from
  `board.legal_moves`.
- **One submission per team; it cannot be replaced.** Deadline **11 Dec 2026, 23:59 IST**. The only other submission is
  the finals resubmission (top 8, after the rule change, within 24 h).

**Banned** [official, kit]
- Other engines: Stockfish, Sunfish, any engine code, and `chess.engine` (no engine processes at all).
- Opening books and endgame tablebases.
- Pretrained networks and **any external files** (nothing read from disk).
- Threads and extra processes (`threading`, `multiprocessing`, `subprocess`, `concurrent`...).
- Network access.
- `exec`, `eval`, `compile`.
- Loading packed code or data: `pickle`, `base64`, `zlib`, `marshal` and the like.
- Allowed: our own numeric tables written into the code (e.g. piece-square tables). Very long embedded data is reviewed.

**Instant loss** (per game) [official]
- An illegal move or anything that isn't a `chess.Move` from `board.legal_moves`.
- Exceeding the time limit plus tolerance.
- A crash, failing to load, or exceeding memory.

**Fair play** [official]
- Every submission gets an automatic code check and a code-similarity check (**Dolos**) against all other teams and
  against public engines; violations disqualify. Ideas are free; copied code is not.
- AI tools are allowed, but both team members must understand the bot: winners take a **viva** on the algorithm, and a
  team that cannot explain its bot may be disqualified.

**Chess rules** [kit]
- Use python-chess for every rule; never hard-code chess rules, because the finals change them.

## 2. Running conditions [official, kit]
| item | value |
|---|---|
| Python | 3.11 (arena), standard library + `chess` 1.11.2 + `numpy` 2.4.4 only (`requirements.txt`) |
| Hardware | 1 CPU core, 256 MB RAM, no GPU, no network |
| Board | python-chess `Board` in **Chess960** mode with the full move history, rebuilt every move (push/pop on it is safe) |
| Process | loaded once per game, stays loaded between moves (globals persist within a game); a fresh process per game |
| Startup | importing `bot.py`, including building tables, may take up to **5 s**; not counted against moves |
| Time per move | Round 1 **0.25 s**, Round 2 **0.5 s**, Round 3 **1 s**; no game clock, no increment; **+50 ms tolerance** for overhead. The time limit is passed to `get_move` every move (`core/worker.py`: `get_move(board, float(req["time_limit"]))`) |
| Draws | stalemate, threefold repetition, 50-move rule, insufficient material, **200 plies** |
| Test server | none: everything is tested on our own machines; the kit's referee in `core/` is the arena's |

## 3. Rounds and scoring [official]
- **Round 1 (12 Dec), qualifier, 0.25 s**: 24 games, 4 against each house bot level 2 to 7 (2 Chess960 positions, both
  colours), rising in strength. A win is worth 1 to 6 points by level (level 2 = 1 ... level 7 = 6), a draw half;
  maximum 84. Every team plays the same positions. Ties: points against the strongest levels first. **Top 16 advance.**
  60 of the 84 points are at levels 5-7.
- **Round 2 (13 Dec), 0.5 s**: round robin of the 16, 4 games per pair, win 1 / draw 1/2. **Top 8 advance.**
- **Round 3 (14 Dec), finals, 1 s**: the top 8 get a **surprise rule change and 24 hours** to adapt and resubmit; round
  robin, 8 games per pair.
- One submission plays Rounds 1 and 2 (the time limit arrives with every move).

## 4. House bots and practice opponents [kit]
- House levels 1 and 2 are in `house_bots/` (we won 40-0 against level 2). The kit says level 3 beats
  stockfish-skill0 and plays roughly even with **stockfish1500**. Levels 4-7 are secret and stronger.
- Practice Stockfish wrappers (`practice/`): stockfish-skill0, 1320, 1500, 2100, 2800, all with UCI_LimitStrength /
  UCI_Elo at **half the bot's time limit**. Our farm uses the same convention for levels 1400-3100. Stockfish is for
  testing on our machines only, never inside `bot.py`.

## 5. Organiser clarifications [organisers, WhatsApp]
- **6 Dec 2026, 11:59** (answer to a participant's question): a bot **may use its own board representation, move
  generator and make/unmake logic inside the search, as long as the returned move is verified against
  `board.legal_moves`**. The question proposed keeping python-chess for variants; the answer did not object.
  Consequence for us: an own board (FastBoard / "Track R") is allowed; our bot already checks every returned move
  against `board.legal_moves` and falls back to python-chess on any doubt.
- **8 Dec 2026, ~06:50 IST** (answer to our question about piece-square tables that depend on the king's square,
  stored as numbers in bot.py, expanded into full tables at import, fitted offline like Texel tuning): **allowed - "it's
  not a pretrained network, rather it counts as linear evaluation with tuned weights."** Conditions stated: (1) describe
  it in the submission README; (2) the submission must be under 100 KB; (3) **keep it as a table evaluation**.
  Consequence: king-relative tables are fine as expanded lookup tables; runtime factor products / accumulator dot
  products (anything that computes like a network during the search) are out.
- **8 Dec 2026** (answer to our question: bot.py produced from our readable source by an automatic build step that removes
  comments, docstrings and extra whitespace; names unchanged; plain Python; no compression, encoding or exec; the tool
  runs only on our machine): **allowed - "as long as the bot only needs numpy and chess to run, nothing else."**
  Consequence: the compacted release build (python-minifier at build time) is fine; bot.py must import nothing beyond
  the standard library, chess and numpy.
- **8 Dec 2026, 13:18 IST** (arena setup): **each bot gets its own container in which only the bot runs; a new container
  every game; everything else (referee, opponent) runs outside it; moves alternate, so only our bot is thinking during
  our move.** Consequences: CPU throttling from other busy processes in our container cannot happen (the runners'
  ~100 ms freezes came from that); the time margin is validated in a bot-alone setup; every game starts in a fresh
  process and container (cold first move: check first-move times in fresh containers).
- **Arena machine** (organisers; also in LOG-A1): each bot runs in its own **Linux Docker container, Python 3.11,
  1-CPU quota, 256 MB, no threads or multiprocessing**. **A few games run in parallel, never more than half the
  machine's CPU threads.** Consequences: a single-threaded bot is never throttled by its 1-CPU quota; the host is not
  oversubscribed (parallel games mean slower nodes from shared caches / laptop clocks, not stalls); timing is validated
  in Linux containers with --cpus=1 and parallel games up to half the threads, NOT on macOS natively (Mac timings,
  including an external reviewer's native-Mac validator timeouts, don't represent the arena).
- No other organiser rulings are recorded. Add new ones here with date and wording.

## 6. Team constraints and decisions [team] (ours, not organiser rules)
- **Scope: Rounds 1 and 2 only** (user decision, 8 Dec 2026, standing for all future plans). No Round 3 / finals
  work: no 1.0 s testing, no rule-change gates, no variant fitting, no finals drills. Every test, gauntlet and release
  check uses 0.25 s and 0.5 s. (The same file would play Round 3 with the same margin, untested.)
- **Time safety**: our search stops at T - 0.060 s (0.190 / 0.440 / 0.940 s), validated on ~590k Docker-timed moves with
  0 time losses. Any change that adds per-move work, caches with eviction, or a different margin needs a new Docker run.
- **Size budget**: bot.py <= 97,000 bytes on main (headroom for the finals fix); now 72,879.
- **Python 3.11 syntax only** (e.g. no nested same-quote f-strings, a 3.12 feature); LF line endings (`.gitattributes`).
- **Engine labels offline**: Stockfish may label or analyse positions on our machines for testing; the current evaluation
  is trained on labels from our own engine's search (Texel loop). Nothing from Stockfish ships in the file.
- **Code originality**: write our own code; ideas from Stockfish/other engines are re-implemented, never copied (Dolos).
  Dolos check of the parked FastBoard vs python-chess source: similarity 0.13 (main bot without it 0.10).
- **Testing**: decisions only by timed SPRTs (paired Chess960 starts, both colours) on GitHub Actions; every merge also
  gets a 0.5 s check; main and every release candidate get a Stockfish gauntlet up to 3000 at all three clocks.
- **GitHub**: the repo stays public while the farm runs (Actions minutes on standard runners are free for public repos;
  billing shows "Free usage, 100% off"); make it private only after the last farm run. Only standard `ubuntu-latest`
  runners; no long-running services on Actions.
- **Release plan**: RC1 Wed 9 Dec 12:00 IST, freeze Thu 10 Dec, submit Fri 11 Dec by 18:00 IST (deadline 23:59 IST).
