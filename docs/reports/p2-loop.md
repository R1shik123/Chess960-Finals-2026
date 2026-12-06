# P2 Texel loop

## Round 0
- `bf100c6`: warm-start tuning, partial steps and per-weight change caps. Self-test correlation 0.979.
- Current main 2000/2000 parity. Driver smoke test relabelled 120 D2 rows and rejected both small-sample fits at the results gate.
## Finals tools (p2-04)
- D1-A fit used 4,881 games and 95,456 positions. Pawn=100 gives N=300, B=322, R=450, Q=984.
- At K=0.00510563, P/N/B/R/Q were 107/321/345/482/1053 cp. 95% game bootstrap intervals were [98,115], [301,342], [328,364], [458,506], [1003,1112]. Tempo was 18 [15,20].
- Atomic 200-game smoke and standard 2-game smoke had zero forfeits. Atomic full check at 1.0 s had 0 FAIL and one Windows memory-measurement warning.
- All six variants passed 500/500 mirrored evaluations. Standard parity 2000/2000. Paired eval benchmark cold/warm changed from 21.625/15.619 to 21.432/15.817 µs/call.

## Round 2
- D2 + r2: 12,000 games, 57,987 + 58,280 quiet positions (0 duplicates in r2), 116,267 relabelled at 8,000 nodes, 75,334 rows/hour.
- A (lambda .5, K=.00586021): holdout .03400533 -> .03400533, vs result .11314190 -> .11314190, max non-material 122 cp, all changes 0 cp. Dropped at offline gate.
- B (lambda .25, K=.00586021): holdout .01395467 -> .01392339, vs result .11314190 -> .11301273, max non-material 125 cp. Largest changes (cp): PST_EG[Q][c5] +44, PST_EG[Q][f5] +44, PST_EG[K][a6] +44, PST_MG[K][h3] -42, PST_MG[K][b4] -39.
- B vs main, timed Actions ts2 st=0.25 [0, 20]: H1, Elo +58.8 +/- 18.5, 1,116 games, LLR +10.08, zero time losses. [Run](https://github.com/R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/47679816645)
- Merged B weights. Parity 2000/2000, check_bot 0 FAIL, depth-5 bench 127,912 nodes.

## Round 3
- r2 + r3: 12,000 games, 58,280 + 58,057 quiet positions (0 duplicates in r3), 116,337 relabelled at 8,000 nodes, 77,201 rows/hour.
- A (lambda .5, K=.00592399): holdout .03504111 -> .03504111, vs result .11790049 -> .11790049, max non-material 125 cp, all changes 0 cp. Dropped at offline gate.
- B (lambda .25, K=.00592399): holdout .01404329 -> .01404329, vs result .11790049 -> .11790049, max non-material 125 cp, all changes 0 cp. Dropped at offline gate.
- No SPRTs dispatched. Main passed 2000/2000 parity. First consecutive round without H1. Round 4 keeps the two-generation window.
