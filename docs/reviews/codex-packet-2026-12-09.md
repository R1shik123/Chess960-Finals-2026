# Codex review packet, 9 Dec (B1)

Main at the time of writing: a826f3e+ (bot.py play identical to 1130e73 + C3 a604a3b; bench 89641; release gates OK).

## 1. Corrected clock-selection replay
- A1's POLICY_CLOCK (2dc6f87) merged; tools/test_policy_clock.py R2 -> R1 -> R2: PASS (R1 restores base values,
  0 verifier nodes). replay_harness arms must name clock 0.25 / 0.5; rows record clock, overlay, verify_eligible,
  verify_nodes, actual_nodes. Warm prefixes now run under the warm arms' clock (B1 fix 39b9e8f, mixed-clock warm arms
  rejected). tools/review_steps.py replays under the game's clock.
- The 264-root Round 2 budget comparison (12.6k vs 29.8k) stands: R2_PARAMS is empty on main, so the overlay could not
  differ. Result: 29.8k changes the move on 23.9% of roots; teacher-better 24 / worse 13 (cold), 23 / 9 (warm); the
  runner-up's root score is exact in 0-2% of roots (fail-low bounds) -> R2-1 needed its own comparable runner-up
  search (A1 built it).

## 2. Verifier: nodes per move and the three-way result (264 roots, clock 0.5, equal TOTAL search budgets, d25583c)
| arm | final move improved / worsened / within 30 cp (vs off) | verifier nodes per move | roots losing a completed iteration |
|---|---|---|---|
| triggered 1,500 cold | 2 / 1 / 6 | 858 | 14 |
| triggered 1,500 warm | 1 / 1 / 6 | 803 | 13 |
| triggered 3,000 cold | 4 / 2 / 7 | 1,209 | 18 |
| triggered 3,000 warm | 1 / 3 / 7 | 1,103 | 17 |
| random p250 (run count matched) 1,500 cold / warm | 0 / 1 / 1 ; 0 / 0 / 1 | 505 / 466 | 12 / 11 |
| random p350 3,000 cold / warm | 1 / 2 / 2 ; 1 / 0 / 2 | 861 / 797 | 21 / 14 |
- No switch was reversed by a later iteration. Per move the verifier never exceeded its budget.
- Correction: the random arms spent fewer verification nodes than the triggered arms (each triggered run also pays for
  comparison searches); the random comparison is not exactly cost-matched. The decision rests on the comparison with off.
- Decision (Rishik): R2-1 PARKED - built and replay-tested; Elo effect unknown; off in the finalist; no timed match.

## 3. C1b / Build A: packaged regression + non-regression SPRTs
- tools/regress_qs_cache.py (hardened: depth tag detected by behaviour, Ra8# seeded by a real captures-only search,
  reverse case = a checks-mode EXACT mate must not become an exact captures-only result), 14 cases:
  - main source 4 / 14 FAIL (real-search Ra8#, planted Ra8#, captures-only EXACT <= alpha, reverse case);
  - Build A (sound cross-mode rule, QS_CROSS_HEUR off) 14 / 14 PASS on source (Core and python-chess fallback) AND on
    the exact minified release; tools/regress_c1c2.py 0 failures (Ra8#, -938 at ply 199, quiescence at ply 200 /
    halfmove 100, quiescence stalemate, forced-reply ply).
- SPRTs (non-regression [-10, 0]):
  - Build A on current main (p1/buildA2, bench 90234): 0.25 s and 0.5 s started 9 Dec (first waves running);
  - C1b alone (heuristic cross-mode reuse, pre-C3 base): 0.25 s -4.5 +/- 10.9 (2,604 g, LLR -0.12); 0.5 s +4.3 +/- 21.3
    (720 g, LLR 0.61);
  - C2 all-on (switches USE_C2_CAP / QSLIMIT / QSSTALE / FORCED): 0.25 s -7.8 +/- 8.8 (4,092 g, LLR -1.52); 0.5 s
    +1.1 +/- 15.6 (1,320 g, LLR 0.68).
- C1 strict (no cross-mode cutoffs) was H0 -14.4 +/- 13.0 (1,860 g) at 0.25 s.

## 4. Paired SF2300 breakdown at 0.25 s (Ishan's lane-3 runs 48093100326 -> 48136288982)
- 200 starts, both colours in both builds: 40.6% -> 35.9%; paired change -4.75 points, 95% interval -10.8 .. +1.3;
  20 favourable -> unfavourable flips, 11 reverse; 0 time forfeits in both.
- Recorded: no evidence of regression (interval includes 0); arena fixes kept. Next game review inspects the first
  consequential decision in 5 of the 20 downward flips plus a few upward flips.
