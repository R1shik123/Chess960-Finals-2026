# Test lanes (Codex master plan, 8 Dec)

Owner and Codex status label per item: planned / implemented / locally verified / match-tested. Rishik's rule: every
item is built and tested; only a measured Elo loss drops it; items still queued at the Fri 06:00 IST cutoff stay
unmerged. B1 owns implementation, testing, packaging and the release decision (D1-088). Hardware (A1): runners for all
matches, replays, labelling and teacher work (matrix batches); the Mac for fits, builds, orchestration and overflow.
Teammates: `FARM_REPO=<you>/YSL-TWIZZY-IITB-CHESSBOT-EDITION` runs the farm on your fork (your runners, your API).

## Codex's lanes

| lane | item | owner | status |
|---|---|---|---|
| shared | C1b quiescence mode tags (Core + python-chess fallback; branch p1/c1b, also in p1/buildA) | B1 | match-testing: [-10, 0] at 0.25 s and 0.5 s |
| shared | C2 limits / draws, four switches (p1/c2): USE_C2_CAP, USE_C2_QSLIMIT, USE_C2_QSSTALE, USE_C2_FORCED | B1 | match-testing all-on [-10, 0] at both clocks; bisect by switch on a fail |
| shared | EP key canonicalisation (p1/buildA) | B1 | locally verified (pinned case fixed, parity 0); rides the Build A combined test |
| shared | C3 commit 1, direct quiet checks | A1 / B1 | match-tested, MERGED (a604a3b) |
| shared | C3 commit 2, checking castles + checking knight promotions in quiescence | A1 | planned (A1 building) |
| Round 2 | R2-1 root verifier (p1/a1-r2verify d25583c) | A1 / B1 | PARKED (Rishik): built and replay-tested; Elo effect unknown; off in the finalist |
| Round 2 | R2-2 learn when one more iteration is worth starting (root records, offline rule) | B1 | planned (needs A1's diagnostic build) |
| Round 2 | R2-4 aspiration policy (iteration logs, two small width tables) | B1 | planned (needs A1's diagnostic build) |
| Round 2 | S11 quiet-evasion LMR: mode 1 (34c1ae2), modes 2 / 3 (b142048) | A1 builds / B1 tests | match-testing at 0.25 s |
| reserve | R1-6 short-clock quiet-move ranker (late discoveries) | B1 | planned |
| reserve | T1 defender quality (correction around E1) | B1 | planned (offline fit first) |
| radical | Round 2 branch-allocation policy (counterfactual replays) | B1 | planned |

## Everything else queued

| item | owner | status |
|---|---|---|
| Diagnostic build (buffered counters, root iteration records, timing fields) + deterministic replay harness | A1 | implementing |
| R1-7 SEE verification when it would discard a move | A1 | planned |
| Codex #8 evasion ordering, #10 checking knight underpromotions + checking castles, #12 allocation micro-opts | A1 | planned |
| Time push: deadline limit + 5 ms at both clocks (ladder passed: 0 code-caused losses, non-freeze p99.9 261 / 510 ms) | B1 | match-testing: confirming SPRTs vs 0.005 at both clocks (mirror Docker) |
| CLOP winners, 0.25 s (path A): RFP 112 / RFP_IMPROVING 44 / FUT 140 / LMR_BASE 0.8329 / LMR_DIV 2.5341 / NMP_BASE 3 | B1 | match-testing |
| CLOP winners, 0.5 s into R2_PARAMS (path C): LMR_BASE 0.8917 / LMR_DIV 2.4876 / LMR_SHALLOW 4 / RFP 107 / FUT 132 / NMP_BASE 3 | B1 | match-testing |
| CLOP groups t0_qs, r2_qs, r2_eval (node-limited) | B1 | running (resumed) |
| Lazy evaluation, quiescence only (p1/lazyqs), timed CLOP LAZY_MARGIN 150-350 | B1 | running (~255 recommended, no gain yet) |
| T2 mobility tables, T3 king-danger table (+ safe entry squares), T4 shelter / storm, coarse 6-region E4 option | B1 | planned (residual fits on the Mac) |
| Evaluation knowledge: overloaded defender, safe mobility for attacked majors, passed-pawn races, conversion near ply 200 | B1 | planned (conversion: tools/books/conversion_audit.epd) |
| F1-F4 structure terms | A1 fitted | parked (held-out -0.2%, weights tiny) |
| Q9 mate-threat extension, Q7 win contempt on current main; S6 one-reply extension | B1 (Ishan out) | planned |
| One Texel round with tools/loop_round.py, labels at 16,000 nodes | Ishan (training), B1 (R4 and release) | A and B passed the 0.25 s and 0.50 s timed gates with zero time losses. Both passed Stockfish 2400. A passed both R0 checkpoints and all transfer rows. A's W-only branch is p2/round8-a. Exact ZIP validation and both release mirrors passed. Ready for B1's R4 decision before 06:30 UTC. |
| Scoreboard: SF2100 / SF2300 at 0.20 / 0.25 / 0.5 s after merges; Codex #18 SF2100 / SF2400 paired checks | B1 | planned (after merges) |
| Game review protocol: fixed tools, 24-pair refresh per clock, steps 2-4 (tools/review_steps.py) | B1 | running (0.5 s scan, then steps) |
| Data: self-play 12,000 games at 4,000 nodes (runners, datagen batch 48140434297); decision dataset; 807k salvage; curation; blunder suite | B1 | generating / planned |
| RC1 Wed 08:00 IST; Thursday freeze packet; Friday 06:00 IST finalist + combined match | B1 | scheduled |

## Done or dropped (for the record)
- Merged: S3 core, QS_STATIC, E1 threats, margin 0.005 + time guard, rook tables, arenafix, integrity fixes, C3.
- Dropped on a measured loss: C1 strict (-14.4), Q10 PV flag (-43.2), E6 corridor, P1 panic / Q4 HLMR (no decision
  after 6,200 games), E4 king-relative tables (removed), packed sort keys and knight / king tuples (no speed gain).

## How to run a lane on your own account
1. Fork, enable Actions on the fork, keep its `main` in sync with ours.
2. `gh auth login` as yourself; push the commit you test to your fork; `--ref` is its full SHA.
3. Prefix every farm command with `FARM_REPO=<you>/YSL-TWIZZY-IITB-CHESSBOT-EDITION`.

Ishan's public fork verified 36 concurrent standard Ubuntu runners on 9 Dec. All 36 parity jobs passed (512 positions each). Each farm workflow supports up to 32 shards. Two simultaneous farm lanes can request 18 shards each. [Capacity run](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48404766418)

Rules: test on the current main and its margin; the commit must contain `versions/nps_ref.py`; R4 merge paths A / B / C
+ R9; any code-caused time loss or crash stops all merging (quota freezes are environment events, Rishik 8 Dec).
