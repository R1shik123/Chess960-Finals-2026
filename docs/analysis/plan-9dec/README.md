# Codex plan 9 Dec: candidate-pair pilot, quiet-SEE audit, Chess960 parity (bot 3b7b848 = Build A3)

## Candidate-pair pilot (tools/candidate_pairs.py)
600 random positions of our moves per clock from the Build A3 SPRT games (wins, draws, losses), replayed cold
at 12.6k and 29.8k nodes under the game clock; every candidate priced by root-restricted Stockfish 100k (4x when
closer than 30 cp), mate transitions flagged.

| clock | kept (budget / iteration / control) | 29.8k move worse by >= 50 cp | reply-first recovers (search) | eval, quiet | eval, tactical |
|---|---|---|---|---|---|
| 0.25 s | 143 / 17 / 47 | 25 | 9 (8 quiet) | 8 | 8 |
| 0.5 s | 163 / 25 / 42 | 37 | 15 (8 quiet) | 13 | 11 |

On budget pairs the 29.8k move is better by Stockfish 55 / 73 times, the 12.6k move 30 / 44 times.
Reading: about 40% of real disagreements are search (Stockfish's refutation, searched first, fixes our ranking),
60% evaluation; only 21 of 1,200 positions (1.75%) give QUIET evaluation pairs. Fitting one residual family needs
thousands of such pairs, i.e. ~100k+ positions: a GitHub matrix job over the 807k archive (pilot ~0.6 s/position/core).

## Quiet-SEE audit (tools/see_audit.py; search unchanged, flagged moves searched normally)
300 positions, 29.8k nodes, 0.25 s policy; 8.66M nodes; 5.65M pruning-eligible quiet moves (depth 1-2, non-PV,
not first). Unflagged eligible quiets raise alpha 4.04% of the time.

| SEE < -m x depth | flagged | subtree node share | raised alpha | cutoff | rate | rate, pinned attacker | rate, gives check |
|---|---|---|---|---|---|---|---|
| m = 0 | 640,786 | 18.4% | 1,877 | 1,269 | 0.29% | 2.22% (13,526) | 0.50% (139,559) |
| m = 50 | 602,633 | 16.8% | 1,564 | 1,043 | 0.26% | 2.21% | 0.47% |
| m = 100 | 535,226 | 14.5% | 852 | 620 | 0.16% | 2.07% | 0.38% |

SEE cost: 13.3 s of 161 s searching (8%) when computed for every eligible quiet move.
Reading: false discards are rare (0.16-0.29%, 14-25x below unflagged moves) and the flagged subtrees are 15-18% of
nodes, so a timed 0.25 s test of pruning is justified. Pinned-attacker cases raise alpha ~8x more often: exclude
them (or use SEE for ordering only there); exclude checking moves. The SEE call must be cheaper than in the audit
(only after futility, only when the destination is attacked) or it eats half the saving.

## Chess960 parity (tools/regress_parity.py)
Stationary king, stationary rook, king/rook swap, horizontally pinned castling rook, castling through check,
same/opposite-colour (promoted) bishops, pinned SEE attacker, x-ray, en passant, 8 Chess960 starts; perft depth 3
with legal-set, incremental-key, unmake, castling-SEE, SEE and insufficient-material checks against python-chess.
0 failures on the source (119,091 nodes, 32,778 SEE comparisons) and on both release builds (main 5c895d5,
Build A3). No discrepancy reproduced: castling code unchanged.
