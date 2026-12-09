# YSL TWIZZY bot: complete history and the current best bot (for a new builder, Thu 10 Dec 2026)

Companion to B1-CONTEXT-TRANSFER.md (operations). This file is about the BOT: what it is, how it got here, what
was tried and rejected. Source of truth for every number: `versions/CHANGELOG.md` on main (one line per bundle with
the test that decided it), `docs/reports/overnight-2026-12-09.md` (last night), and git history.

---------------------------------------------------------------------------------------------------------------
## 1. THE BEST BOT RIGHT NOW

| | Current best (unconfirmed by final A/B) | Confirmed fallback |
|---|---|---|
| main commit (bot code) | 926fa97 (main HEAD is later, docs/tools only) | e716f0c |
| contents | Stack-1 + README + time10 | Stack-1 + README |
| release sha256 | 860f90cb... (63,464 B) | e02cce6ba913b543... (63,463 B) |
| kit ZIP | ~/bc/ysl-sw/dist/ysl_twizzy_926fa97_kit.zip, sha d35d1c34... | ~/bc/ysl-sw/dist/ysl_twizzy_e716f0c_kit.zip, sha 89463e3d... |
| bench (depth 5, 8 positions) | 80,642 nodes | 80,642 |
| release file in repo | versions/rel_main_t10_860f90cb.py | versions/rel_stack1_e02cce6b.py |

Older fallbacks: main 5c895d5 (release 696d99f7, ZIP 799a1481; versions/rel_main_696d99f7.py) and the
baseline ba75584 (docs/release/baseline-ba75584.md).

### Strength (what we can actually say)
- vs the previous main (5c895d5): Stack-1 +56.5 +/- 20.8 Elo at 0.25 s, +49.9 +/- 19.1 at 0.5 s (plus CLOP R2 +21.6
  at 0.5 s inside the same lineage); time10 expected about +21 / +8 more (A1 time slope; the +5 ms variant was H1 at
  0.25 s and +10.0 +/- 9.7 at 0.5 s).
- vs Stockfish (Elo-limited, `stockfish<N>` = UCI_LimitStrength, half our time per the kit wrappers, clock-scaled
  runners, holdout openings) — Stack-1 WITHOUT time10:
  - SF2100 at 0.25 s: 55.2% (744 g). SF2300 at 0.25 s: 41.6% (744 g; old main 38.6% on the same starts).
  - SF2300 at 0.5 s: 46.5% (360 g; old main 47.8%, within noise). SF2400 at 0.5 s (older main): ~28%.
  - Runs for the time10 main (sf2300-t10-025 / -05) started Thu ~04:00 IST; read them in runs/sw.
- Contempt gauntlet (old main, 1116 g/cell, 0.25 s): SF1800 69.3%, SF2100 50.7% at CONTEMPT 10.

### Architecture (what is in my_bot/bot.py today; switches are UPPERCASE module constants, all also UCI options)
**Board / move generation (S3, `USE_CORE = True`)** — our own Chess960 board `Core` inside the search: bitboards,
int-encoded moves (from | to<<6 | promo<<12 | flag<<15), make / unmake, incremental Zobrist (key ignores halfmove /
ply), incremental material + PST sums, Chess960 castling (king-onto-rook encoding), one-lookup rook/queen attack
tables (_RQA / _RQM), direct quiet-check generation (C3), legal check evasion generator (Codex patch: king moves,
captures of the checker, interpositions; no castling in check). The python-chess search is kept as the fallback
(any error -> fallback; the returned move is always checked against board.legal_moves).
**Search** — iterative deepening negamax alpha-beta with:
- aspiration windows (ASP_WINDOW 81, widen x4, full after 3 fails);
- transposition table (TT_BITS 18, int moves, depth-preferred, USE_TT_KEEP: an upper-bound store keeps the old move);
- null-move pruning (NMP_BASE 2, NMP_DIV 4; adaptive R), reverse futility (RFP_MARGIN 90), futility (FUT_MARGIN 120),
  late-move reductions (LMR_BASE 0.75 / LMR_DIV 2.25 table, quiets only, never killers/checks), internal iterative
  reduction (IIR_DEPTH 4), check extension;
- move ordering: TT move, captures MVV-LVA with SEE (USE_SEE: losing captures after killers/quiets), two killers,
  history (gravity + malus);
- quiescence: captures, promotions, all evasions in check, quiet checks at the first q-ply (USE_QS_CHECKS,
  QS_CHECK_MARGIN 453), delta pruning (DELTA_MARGIN 200), SEE pruning of checks, quiescence TT probe/store
  (USE_QS_TT) and TT-stored static eval reuse (USE_QS_STATIC); a quiet check rejected by SEE is still tested for
  mate (Codex patch: pinned recapturer case);
- repetition / 50-move / 200-ply draws; mate on the move that reaches a limit still counts; draw guard at the root
  (when clearly winning, avoid moves allowing an immediate draw; checks the 5 best alternatives);
- a root move whose search finished in an interrupted iteration and beats the rest is adopted;
- forced move: search the reply to warm the TT.
**0.5 s overlay (R2_PARAMS)** — applied while time_limit >= 0.45 s: LMR_BASE 0.8917, LMR_DIV 2.4876, LMR_SHALLOW 4,
RFP_MARGIN 107, FUT_MARGIN 132, NMP_BASE 3 (CLOP winner, +21.6 at 0.5 s). Exact restore at 0.25 s.
**Evaluation** — tapered (phase 24 -> 0) linear eval, 813 weights in the readable dict `W` (self-distilled Texel:
round 1 + p2-loop 2B / 4B / 5B, labels from our own search + results):
- material + piece-square tables; pawn structure (doubled / isolated / passed by rank; A4); mobility and king-zone
  attack units (A5); king shelter (A6); bishop pair, rook open / semi-open files, undeveloped minors, castling rights,
  tempo (TEMPO 7) (A7); endgame rules (A8: unwinnable material -> 0, 50-move fade from halfmove 20);
- E1 threats (USE_THREATS: THREAT_MINOR 29, THREAT_MAJOR 29, HANGING 28, CLOP-tuned);
- E2 passer-king distance (USE_PASSER_KING, PASSER_KING 1);
- mop-up for lone-king mates (USE_MOPUP2: no 50-move fade in KxK mates, steeper edge/distance gradient; KRK, KQK,
  KBBK, KBNK pull to the bishop's corner); mate test 13/13 on mop-up part 3 (not yet merged; Stack-1 has parts 1-2).
**Time management** — per-move clock, no game clock. Deadline = min(HARD_STOP x limit, limit - HARD_MARGIN):
**HARD_STOP 1.1, HARD_MARGIN -0.010 = limit + 10 ms** (arena tolerance is limit + 50 ms). USE_TIME_GUARD: after a
late move, margin = max(HARD_MARGIN, 1.5 x overrun - 40 ms). Clock read every 256 nodes and every node within 30 ms
of the deadline (USE_CLOCK_BATCH). The referee's clock starts before our board is rebuilt; that time counts.
CONTEMPT 10 (a draw scores -10 for the side to move at the root).
**Release build** — tools/release_build.py: strip comments/docstrings, pack W, python-minifier (no renaming),
gates: imports only chess / gc / math / operator / random / time, bench nodes = source, selftest 12/12, check_bot
(timing WARNs allowed up to the HARD_MARGIN-derived allowance, 15 ms for time10), validate.py. Organisers approved
the compacted build (8 Dec); README says so. Readable source ~130 KB; release ~63 KB (limit 100 KB, team cap 97 KB).

---------------------------------------------------------------------------------------------------------------
## 2. HISTORY (chronological; Elo = SPRT result of that step vs its parent)

### 4-5 Dec: foundations
- v2 (P1): core engine — ID alpha-beta, qsearch, TT, ordering, draws, tapered PST eval, forced move, NODE_LIMIT +
  tunables, bench.py: +990 vs v1 (skeleton); level2 40-0.
- p1-01/02: HARD_MARGIN 0.095 safety; mate on the limit move; insufficient-material guard.
- Eval A4-A8 enabled: +76.9 (A5 mobility alone worth +57).
- p1-06: NMP (+11.7), RFP (+67.9), futility (+49.0) screens -> on. v3 = v2 + NMP + RFP + FUT: +12.8 timed.
- p1-07: LMR + IIR +28.3. v4 = 5af38cb reference.
- Texel round 1 (p2-03 C1): +29.3.
- p1-16 deadline limit - 0.076 s: +44.7 (time is Elo).
- Correctness: TT key fix (hash folding collisions).
### 5-6 Dec nights: search big wins
- SEE (pruning + ordering): **+123.3**. QS checks (CLOP 453): +10.2. Aspiration windows (CLOP 81): +16.1.
- HARD_MARGIN 0.076 -> 0.060 (590k timed moves, 0 TL).
- USE_TT_KEEP: +12.2.
- Self-distilled Texel p2-loop: r2B **+58.8**, r4B +16.5, r5B +13.4 (A variants and r3 dropped at the offline gate).
### 7-8 Dec: speed + time
- S1 clock batching (pure speed). FastBoard (S3a) -> replaced by **S3 Core board: +135.3 at 0.25 s, +110.7 at 0.5 s**
  (in-game nodes/s 35.9k -> 55.8k).
- USE_QS_STATIC (+5.6% nodes/s), one-lookup rook/queen tables (+2.1%), C3 quiet-check generation (+2.8%).
- E1 threats (CLOP): +27.0 at 0.25 s, non-regression H1 at 0.5 s.
- HARD_MARGIN 0.060 -> 0.010 -> 0.005 + time guard (organisers confirmed fresh 1-CPU container per bot per game):
  **+94.6 at 0.25 s, +35.1 at 0.5 s**. Rishik accepted the CPU-quota freeze risk.
- Release build pipeline + import gate; arena-path review fixes; diagnostic build + replay harness (Codex).
- R2_PARAMS overlay plumbing (empty until 9 Dec).
### 9 Dec (overnight + day)
- CLOP Round-2 values -> R2_PARAMS: +21.6 at 0.5 s (0.25 s untouched).
- **Stack-1**: Codex evasion/quiet-mate patch (+31.8 / +23.0 alone) + mop-up a04b961 + passer-king (+18.3 / +28.7
  alone): **+56.5 at 0.25 s, +49.9 at 0.5 s**, mirror 0 time losses.
- README (self-distilled weights; Stockfish only for testing).
- **time10**: deadline limit + 10 ms; ladders 2,016 games per clock, forfeits at the CPU-freeze rate
  (3 / 270k and 6 / 277k moves), max non-freeze return +12.8 / +17.4 ms.

Rough cumulative picture: v1 skeleton -> v2 (+990) -> eval/pruning/LMR/Texel (~+250) -> SEE/QS/asp/Texel loops
(~+220) -> Core + time (~+230) -> 9 Dec stack (~+60-80 more). Individual results don't add exactly.

---------------------------------------------------------------------------------------------------------------
## 3. TRIED AND REJECTED (do not retry without a new idea; full lines in CHANGELOG)
- PVS (H0 -13.8 and -56.2), LMP (H0 -386 / -49.6 / -41.2 at CLOP values; deleted), razoring (-8.1), RFP / futility
  depth tables, threat-aware ordering (-10.9), continuation history (+1.7, H0), countermove (-0.9), capture history
  (-2.2), pawn correction history (H0), trapped pieces (-44.7), E4 king-relative tables (H0 -38.9; deleted),
  E6 corridor (-9.3), Q2 repetition counts (-18.5), Q3 prewarm (-6.1), Q4 piece-to history (-6.5), Q10 PV flag
  (-43.2), P1 panic / Q4 HLMR (undecided at 6,200 g), Codex "complete build" (dropped).
- 9 Dec: CLOP path-A 0.25 s values (-5.5), eval pack = safe checks + low mobility (H0 -15.6 screen; H0 again vs m3),
  safe checks alone (-5.6), early queen (-4.3), quiet SEE (undecided +1.8 at 6,324 g), S11 v2 modes 2/3 (undecided),
  extra quiet checks (-6.5, dropped), Build A3 terminal-cache fix (undecided at 0.25 s; correct but no Elo),
  every Stockfish-label Texel refit (6 Dec -61.3; W1 -86.8; W1c -33.5; W1d +1.6 flat), contempt 20/30/50 (no points
  gain), R2-1 root verifier (parked: Elo unknown), HARD_MARGIN 0.025 trial (time loss), p1-12 budget (time loss).

## 4. LESSONS (what actually moved Elo)
1. Speed and time are Elo: Core board +135, margins +95 / +35, time10 ~+21. ~258 Elo per doubling of time at 0.25 s.
2. Pruning with SEE was the single biggest search win (+123). Big classic features (PVS, LMP, countermove) lost in
   Python at our depths — test, don't assume.
3. Self-distilled Texel (own search labels) works; Stockfish-label Texel does not (absorbs tactics into static
   weights). The win%-per-move oracle does NOT predict games for weight changes — use fixed-node screens then timed.
4. CLOP helps for new features / an untuned clock; re-tuning already-tuned 0.25 s values gave nothing.
5. Correctness fixes (evasions, mop-up mates) gained real Elo in combination.
6. Time losses: CPU-quota freezes (~1 per 23-45k moves, ~100 ms) are the only forfeits seen at our margins; code-side
   overruns at limit + 10 ms max out around +12-17 ms.

## 5. OPEN AT HANDOVER
- In-flight tests and the Fri 06:00 finalist procedure: B1-CONTEXT-TRANSFER.md sections 4, 9, 10.
- CHECK: CHANGELOG (another lane, Texel r8 on c697e80) reports "main forfeited in A's 0.25 s test (run 48405581815,
  53 ms overrun)". Classify it (cpu.stat throttled >= 50 ms = freeze = environment event) with
  `python ~/bc/texel/ladder_timing.py <downloaded run dir> 250` or its docker-time logs before the final A/B;
  a code-caused overrun would stop merging per the hard rules.
- Mop-up part 3 (p1/a1-mopup3) fixes the KBNK mate from b1 that Stack-1 misses (50-move draw).
