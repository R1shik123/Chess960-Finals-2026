# YSL TWIZZY bot - technical specification (main 765d918, 7 Dec 2026)

One file, `my_bot/bot.py`: 2,077 lines, 72,879 bytes (limit 102,400). Python 3.11, python-chess 1.11.2, standard
library only (numpy unused in the bot). Bench signature (`tools/bench.py`, depth 5 on 8 positions): **126,577 nodes**.
Speed: about 30-37k nodes/s on an x86 cloud core, 34-46k on Apple silicon. Measured strength: +176 Elo at 0.25 s and
+199 at 0.5 s over the night-1 bot (f6f5a05), before Texel rounds 4B (+16.5) and 5B (+13.4) were merged.

Who built what: search, time, safety and testing tools - B1 / A1 / A3 (Rishik's agents); evaluation terms and the Texel
training loop (rounds 1, 2B, 4B, 5B) and the finals variant evaluation - Ishan's agents (A2 / Codex).

---------------------------------------------------------------------------------------------------------------------
## 1. Architecture and module state
- **Entry point**: `get_move(board: chess.Board, time_limit: float) -> chess.Move`. The referee rebuilds the board every
  move with full history; the bot pushes/pops on it during search and restores it exactly before returning.
- **Process lifetime**: imported once per game. Globals persist between moves of the same game: transposition table,
  killers, history, pawn cache. A new game = a new process.
- **Import-time work** (outside the move clock; the arena allows 5 s): weight tables built from the `W` dict, LMR table
  built, `gc.disable()` (line 38: no garbage-collector pauses during search), then `_warm_up()`: one 0.15 s search of a
  fixed middlegame so first-move code paths are warm, after which every table is reset.
- **Tunables**: every UPPERCASE int/float/bool constant is a UCI option in `tools/uci_bot.py` (farm A/B tests, SPSA,
  CLOP). `on_options_changed()` rebuilds derived tables (LMR) after options change.
- **Module tables**:
  - `TT`: list of 2^18 slots (`TT_BITS = 18`, ~55 MB when full; must stay <= 19 bits for 256 MB).
  - `KILLERS[ply]`: two quiet cutoff moves per ply (ints), `MAX_PLY = 64`.
  - `HISTORY[turn][from][to]`: quiet-move history, 2 x 64 x 64 ints.
  - `REP`: keys of earlier game positions that can still repeat; `PATH`: keys on the current search path.
  - `STATIC[ply]`: static eval per ply (for "improving"); `ROOT_SCORES`: root move -> score of last finished iteration.
  - `PAWN_HASH`: dict keyed by (white pawns, black pawns), cleared when it exceeds 2^15 entries.
- **Moves in tables** are ints, never `chess.Move` objects (no GC pressure):
  `enc(m) = from | to << 6 | promotion << 12 | drop << 15`; `dec()` reverses it, and a decoded move is only played after
  `board.is_legal(m)`.

## 2. Time management
- Deadline: `hard_deadline = start + min(HARD_STOP * time_limit, time_limit - HARD_MARGIN)` with `HARD_STOP = 1.0` and
  `HARD_MARGIN = 0.060 s` -> **0.190 s (Round 1), 0.440 s (Round 2), 0.940 s (Round 3)**. The referee allows T + 50 ms.
- Why 0.060: Docker emulation of the arena (1 CPU, 256 MB, real clock), 4,416 games / ~590k timed moves including a run
  with 4 games per 4-vCPU container: 0 time losses; worst move 13 ms over T (rule: <= 25 ms). Night 3 re-checked the
  merged main in Docker at 0.25 s and 0.5 s: 0 time losses, 0 crashes.
- No time banking exists (fixed time per move), so the search always runs to the hard deadline; `SOFT_STOP` is unused.
- The clock is `time.perf_counter`, checked at every node of `negamax` and `qsearch` together with the node cap:
  `if NODES >= _CAP or _clock() > HARD: raise OutOfTime`. `NODE_LIMIT` (test hook, never set in the arena) gives
  deterministic node-limited games for tools.
- **Forced move** (one legal move): the bot answers it but spends the time searching the opponent's replies, filling the
  TT for its next move.

## 3. Root, iterative deepening and aspiration windows
- `search()`: increments the TT generation `GEN`, clears killers, halves all history entries (aging: older evidence
  counts half), builds `REP`, then `_iterate()` up to depth 63.
- **Root ordering**: `order_moves()` on the root list, then the TT move (if legal) moved to the front; after every
  finished iteration the best move goes first.
- **Aspiration windows** (`USE_ASP`, `ASP_WINDOW = 81`, fitted by CLOP, night 1 +16.1 +/- 10.6): from depth 4 the window
  is prev +/- 81 cp. On a fail the half-width is multiplied by 4; after 3 fails that side opens fully. A move that failed
  high is searched first in the re-search.
- **Partial iterations count**: `_root()` adopts a root move into `result["move"]` as soon as its search finishes with a
  score above alpha, so an iteration cut by the clock still improves the answer; an interrupted move is never adopted.
- After each finished iteration: `ROOT_SCORES` updated, the root entry written to the TT as EXACT.

## 4. Main search: `negamax(board, depth, alpha, beta, ply, pv)` (fail-soft alpha-beta)
Order of operations at every node:
1. Node count + clock check (above).
2. **Repetition**: `key in REP or key in PATH` -> draw score (one earlier occurrence in the game history or on the
   current path counts, so cycles are avoided early).
3. **Rule draws**: halfmove clock >= 100 or ply >= 200 -> draw unless the side to move is mated (a mate on the move that
   reaches the limit still wins). Insufficient material -> draw (fast path: impossible while any pawn/rook/queen exists).
   Variants: `board.is_variant_end()` -> terminal score.
4. **Mate-distance pruning**: alpha = max(alpha, ply - MATE), beta = min(beta, MATE - ply - 1).
5. **Check extension**: in check -> depth + 1.
6. Depth <= 0 or ply >= 63 -> quiescence.
7. **TT probe** (always-probe, slot = key & mask): the stored move becomes `tt_move`; at non-PV nodes with stored depth
   >= depth, EXACT returns, LOWER with score >= beta returns, UPPER with score <= alpha returns. No TT cutoffs on the PV.
8. **IIR** (`IIR_DEPTH = 4`): non-PV, no TT move, depth >= 4 -> depth - 1.
9. **Static eval**: -INF in check; otherwise the TT's stored static eval if the halfmove clock <= 20 (evals near the
   50-move fade are not cached), else `evaluate()`. `improving` = static > static two plies earlier.
10. **Pruning gate** `prune_ok = not pv and not in_check and STANDARD`, and |beta| < mate bound:
    - **Reverse futility**: depth <= 6 and static - (90 x depth - 40 if improving) >= beta -> return static.
    - **Null move**: depth >= 3, static >= beta, previous move not null, side to move has a non-pawn piece;
      R = 2 + depth // 4; null-window search at depth - 1 - R; a fail-high returns its score (a mate score is replaced by
      beta: mates through a null line aren't trusted).
11. **Move loop** (staged: the TT move is tried before any move generation; the rest are generated and ordered only if
    needed):
    - **Futility** (depth <= 3, quiet, static + 120 x depth <= alpha, a real move already scored): the move is skipped
      unless it gives check (fast `gives_check` via a per-node `check_info`).
    - **Late-move reductions** (`LMR_MIN_DEPTH = 3`): quiet moves after the first 2 (3 on the PV), not killers, not
      checking: `r = LMR[depth][searched] + (non-PV ? 1 : 0) - improving`, where
      `LMR[d][m] = int(0.75 + ln d x ln m / 2.25)`; clamped to [0, depth - 2], and to at most 1 below depth 6.
      Reduced moves get a null-window search; a fail-high re-searches at full depth with the full window.
    - First move: full window; later moves: full window (this is plain alpha-beta, not PVS: PVS was rejected twice).
    - **Cutoff bookkeeping** (quiet moves only): killer shift, history `+depth^2` for the cutoff move and `-depth^2` for
      every quiet searched before it, with gravity `h += bonus - h x |bonus| // 16384` (saturates at +/-16384).
    - No legal moves -> mate or stalemate score from `board.outcome()`.
12. **TT store**: flag LOWER / EXACT / UPPER from the window; replace if the slot is empty, holds the same key, is from an
    older search generation, or the new depth >= stored depth. **TT_KEEP** (night 2, +12.2 +/- 8.8): an UPPER store for
    the same key keeps the slot's old move. Entry = `(key, depth, flag, score (mate-adjusted to the node), move_int, GEN,
    static_eval_or_None)`.

## 5. Move ordering (`order_moves`)
Scores (sorted descending):
- Captures not losing material: `2,000,000 + 10 x victim - attacker` (MVV-LVA; en passant victim = pawn).
- Captures losing material by SEE (attacker worth more than victim and `see() < 0`): `-1,000,000 + MVV-LVA`, i.e.
  after all quiet moves.
- Non-capturing queen promotion: 1,900,000. Killer 1: 1,000,000; killer 2: 990,000. Other quiets: history score.
Piece values for ordering / SEE / delta: P 100, N 320, B 330, R 500, Q 900, K 20000.

## 6. Quiescence (`qsearch`)
- In check: no stand-pat; all legal evasions searched (ordered), mate detected.
- Otherwise stand-pat = `evaluate()`; >= beta returns, raises alpha.
- Moves: pseudo-legal captures + non-capturing queen promotions; ordered by `10 x victim - attacker (+9000 promotion)`.
- **Delta pruning**: skip a non-promotion capture if stand + victim + 200 < alpha.
- **SEE pruning** (night 1, +123 +/- 30): skip a capture where attacker > victim and `see() < 0`.
- Legality of pseudo-legal captures via python-chess's pin data (`_slider_blockers`, `_is_safe`) instead of push-and-test.
- **Quiet checks** at the first quiescence ply (night 1, +10.2 +/- 7.8): if stand + 453 >= alpha, non-capturing checking
  moves are searched too, skipping those whose piece is simply lost (SEE < 0).
- No depth cap other than MAX_PLY.

## 7. Static exchange evaluation (`see`)
Swap-list SEE with x-rays: alternately the least valuable attacker of the target square captures, sliders behind
removed pieces are added, and the negamax of the swap list gives the material balance. Self-tests (12/12) cover pawn
takes defended minor, rook trades, queen-falls-to-king, en passant.

## 8. Keys, repetition and draws
- `_key_std` (standard chess): Python `hash()` of the 6 piece bitboards + white occupancy, plus a word holding the top 3
  bits of each bitboard (Python folds ints modulo 2^61 - 1, which once let different positions collide: the "TT key fix"),
  side to move, cleaned castling rights and the en-passant square only when an en-passant capture is legal.
- `_key_any` (variants): python-chess's `_transposition_key()` (includes pockets, check counters...) with the same top-bit
  word.
- `REP`: walking back from the root through the game history up to the last irreversible move (halfmove clock), every
  earlier position key.
- **Contempt** 10: a draw scores -10 for the side to move at the root (even plies) and +10 at odd plies. Night 3 measured
  0 / 10 / 25 against Stockfish 2100: 10 stays.
- **Root draw guard**: when the best score >= 800, a move that draws at once (stalemate, dead position, threefold, 50-move,
  ply 200) is replaced by the best other root move within 250 cp that doesn't.

## 9. Evaluation (`evaluate`, centipawns from the side to move)
Tapered: separate middlegame (mg) and endgame (eg) sums, phase = N + B + 2R + 4Q (capped at 24),
`score = (mg x phase + eg x (24 - phase)) / 24`, rounded toward zero so mirrored positions score exactly opposite
(verified: 0 mirror mismatches on 2,000 real positions). Plus tempo 7.

Weights: the `W` dict, **813 weights**, Texel-tuned (rounds 1, 2B, 4B, 5B). Material is folded into the piece-square
tables at import (`MG_W/EG_W` per piece type and colour), so the hot loop is one table lookup per piece:
- Material MG P 90 ... Q 950; EG P 115 ... Q 960. Piece-square tables: 2 x 384 entries (MG range -145..106, EG -84..128).
- **A4 pawn structure** (cached in `PAWN_HASH` by the two pawn bitboards): doubled (MG -9 / EG -25), isolated (-13 / -7),
  passed pawns by rank (MG -3..30, EG 10..153), via front-span fills. Scaled by `EVAL_SCALE_PAWNS / _PASSED` (100).
- **A5 mobility and king attack** (`_mobility`): per piece, attacked squares not occupied by own pieces and not attacked
  by enemy pawns, minus a baseline (N 4, B 6, R 6, Q 12), weighted MOB_MG 5..7 / MOB_EG 1..7. King zone = enemy king
  square + its neighbours; attack units N/B 2, R 3, Q 5 per zone square hit; with >= 2 attackers,
  bonus = min(500, units^2 / 4) (MG only).
- **A6 king shelter**: for a king on its first two ranks, each of the 3 nearby files: +6 if an own pawn is on the next two
  ranks, -16 if the file has no own pawn at all (relative to the king's actual square, so Chess960-safe); castling rights
  +7 each (MG).
- **A7 pieces**: bishop pair (43 / 55), rook on open file (47 / 4), on semi-open file (18 / 34), undeveloped minor on the
  back rank (-9 MG).
- **A8 endgame** (`_endgame`): advantages that can't win are suppressed (`_can_win`: needs a pawn, rook, queen, two
  bishops or bishop + knight); mop-up drives a lone king to the edge and brings the strong king closer; the score fades
  toward 0 as the 50-move counter rises.
- **Variant terms** (finals preparation, Ishan): `_switch_eval` re-binds tables when the board type changes; presets
  for crazyhouse and atomic piece values, king-of-the-hill steps (40 per rank toward the centre) and a three-check bonus
  (120). Inactive on a standard board.

## 10. Rules handling and safety
- `STANDARD = type(board) is chess.Board` (set per search). Standard boards use the fast key, SEE, quiet checks, fast
  legality and all pruning; any other board class (a finals variant) turns those off and uses python-chess for every
  rule (cost measured by A3: about -190 Elo, 51 games, so the finals plan adds per-rule gates).
- The chess rules always come from python-chess; nothing is hard-coded.
- **Move safety**: `result["move"]` starts as the first legal move, so an answer exists from the first microsecond; any
  exception in the search is caught and logged (`LAST_INFO["error"]`); the board is restored to its original move stack;
  the final move must be in `board.legal_moves`, otherwise the first legal move is played and `LAST_INFO["fallback"]` is
  set.
- Memory: peak 33-62 MB per bot process in the validator (limit 256 MB).

## 11. Tunables (all UCI options on the farm)
`HARD_MARGIN 0.060`, `CONTEMPT 10`, `TT_BITS 18`, `RFP_DEPTH 6 / RFP_MARGIN 90 / RFP_IMPROVING 40`,
`NMP_MIN_DEPTH 3 / NMP_BASE 2 / NMP_DIV 4`, `LMR_MIN_DEPTH 3 / LMR_BASE 0.75 / LMR_DIV 2.25 / LMR_SHALLOW 6`,
`FUT_DEPTH 3 / FUT_MARGIN 120`, `DELTA_MARGIN 200`, `ASP_WINDOW 81`, `IIR_DEPTH 4`, `QS_CHECK_MARGIN 453`,
`GUARD_SCORE 800 / GUARD_LOSS 250`, `EVAL_SCALE_* 100`, switches `USE_ASP/NMP/LMR/TT_KEEP/RFP/FUT/SEE/IIR/QS_CHECKS`
(all on), `USE_EVAL_A4..A8` (all on).

## 12. Not in the bot (tested and rejected, or parked)
PVS (-14, -56), late-move pruning (-49.6; -41 at CLOP values), countermove (~0), continuation history (+1.7 +/- 8.7),
capture history and pawn correction history (H0 at their CLOP values), Chess960 trapped-piece terms (-44.7), RFP/futility
depth tables, razoring, threat ordering, Codex's challenger builds (-29.2; lost at 0.25 s and 0.5 s), SPSA #1 / #2 values
(undecided, ~0). Parked: FastBoard (own board class, identical search, 1.09x x86 / 1.24x Apple, +0.3 +/- 8.2 in 4,464
games; branch p1/fastboard). Not applicable: singular extensions, ProbCut (depth too shallow), books, tablebases,
threads (banned).

## 13. How to check a build
`python tools/bench.py` (node signature + speed), `python tools/check_bot.py` (25 contract checks, timing, eval mirror
symmetry), `python validate.py <zip>` under Python 3.11 (the arena's validator), `python tools/epd_test.py` (WAC 300 at
10k nodes), `python tools/match.py` / farm SPRTs (the only judge of a change), `python tools/core_parity.py` (any own
board vs python-chess).
