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

## Round 4
- r3 + r4: 12,000 games, 58,057 + 58,166 quiet positions. Relabelled 116,223 at 8,000 nodes, about 59,500 rows/hour including the interruption. Reused 109,029 labels on resume.
- A (lambda .5, K=.00592316): holdout .03381914 -> .03374411, vs result .11292917 -> .11276323, max non-material 126 cp. Five largest (cp): PST_MG[P][a2] -1, [b2] -1, [c2] +1, [d2] -1, [e2] -1.
- B (lambda .25, K=.00592316): holdout .01360393 -> .01356859, vs result .11292917 -> .11272002, max non-material 130 cp. Five largest (cp): PST_MG[P][d2] -5, [e2] -5, [d3] -5, [e3] -5, [c5] +5.
- A, timed Actions ts2 st=0.25 [0, 20]: H0, Elo -31.6 +/- 26.3, 496 games, LLR -3.79, 0 time losses. [Run](https://github.com/R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/47821619396)
- B, timed Actions ts2 st=0.25 [0, 20]: H1, Elo +16.5 +/- 12.0, 2,480 games, LLR +3.62, 0 time losses. [Final wave](https://github.com/R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/47839742724)
- Initial farm launches were cancelled after a run-ID collision. The scored trials used separate refs. All 2,976 scored PGNs parsed without illegal moves or forfeits.
- Merged B weights. Parity 2000/2000, check_bot 0 FAIL, depth-5 bench 128,796 nodes.

## Round 5
- r4 + r5: 12,000 games, 58,166 + 58,186 quiet positions. Relabelled 116,352 at 8,000 nodes, 39,821 rows/hour.
- A (lambda .5, K=.00607425): holdout .03565026 -> .03565026, vs result .11807567 -> .11807567, max non-material 130 cp, all changes 0 cp. Dropped at offline gate.
- B (lambda .25, K=.00607425, cap 60): holdout .01467882 -> .01459084, vs result .11807567 -> .11769949, max non-material 153 cp. Five largest (cp): PST_MG[N][d8] +60, PST_MG[N][e8] +60, PST_MG[B][b8] -60, PST_MG[B][c8] -60, PST_MG[B][d8] -60.
- B, timed Actions ts2 st=0.25 [0, 20]: H1, Elo +13.4 +/- 9.5, 3,968 games, LLR +3.44, 0 time losses. [Wave 1](https://github.com/R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/47882407954) · [Wave 2](https://github.com/R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/47887956862)
- Merged B weights. Parity 2000/2000, check_bot 0 FAIL, depth-5 bench 126,577 nodes. All scored PGNs parsed without illegal moves or forfeits.

## Round 6 parity stop (8 Dec)
- r5 + r6: 12,000 games, 58,186 + 58,087 quiet positions. The new 16,000-node Core relabel ran at about 51,800 rows/hour at 20,000 rows. Preserved 25,989 complete labels at the stop.
- Rebased main aa70377 enabled E1 (USE_THREATS). tune.py --check matched 1450/2000. A diagnostic copy with only E1 disabled matched 2000/2000.
- Stopped round 6 before fitting or timed gates. The next W merge requires parity plus the existing 0.25 s H1 and the new 0.5 s [-10, 0] H1. The standalone I1 trials use their pinned pre-E1 Core baseline.
- E1 trace support restored 2000/2000 parity with E1 on, E1 off, and A5 off. Tune self-test correlation 0.979. Eval-bias self-test passed and E1 contributions matched the bot in the mirror checks.
- Restarted the 16,000-node fit window with the E1 teacher. Archived the 25,989 pre-E1 labels separately so the training window uses one teacher.

## I1 weights at 0.50 s (8 Dec)

- Same pinned Core/QS_STATIC search before E1 and the margin changes, ref 1ffd423. Only W differs. Both directions use timed holdout self-play and bounds [-10, 0].
- Post-5B W versus 8503149 W reached H1 with +38.2 ± 20.7 Elo over 840 games, LLR +3.33, 0 time losses. [Final wave](https://github.com/R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48090883164)
- Reverse orientation was undecided after 1,080 games at -14.2 ± 18.4 Elo, LLR -0.98, with 0 time losses. This includes the recovered 30-game shard. Later waves reuse starts on the 240-position holdout.
- The result so far favors the post-5B weights on this pinned search. The reverse direction continues on the public fork. [Resumed wave](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48125013368)

- The reverse orientation subsequently reached H0 at -22.4 ± 13.0 Elo in 2,160 games, LLR -3.63, with zero time losses. Both results apply to the pinned pre-E1 search.

## Round 7 data and relabeling (8 Dec)

- r10 + r11: 12,000 games and 116,419 quiet positions (58,216 + 58,203). The r11 run used our engine at 3,000 nodes, recovered three failed runner jobs, skipped zero duplicates, and deleted all 20 artifacts after local verification. [r11 Actions](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48124481094)
- Teacher 55c7221 passed 2,000/2,000 parity. Relabeling r10 at 16,000 nodes finished before r11 landed. C3 also passed parity and reproduced all 48 sampled labels and depths.
- The next self-play batch uses only tuning starts. Replaced the four-game-per-runner attempt after runner shutdowns left it with zero artifacts. The replacement uses 20 shards of 300 games and two games per runner. [First attempt](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48150825801) · [Replacement](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48156397435)
- Round 7 relabeled 116,419 positions and both fits passed their offline gates. Round 6 A was undecided at +5.1 ± 9.7 Elo after 3,720 scored games on the older baseline.
- Texel stopped before Round 7 timed testing on Stack-1 (9e9def2). Parity matched 944/2,000 on main, 1,735/2,000 with passer-king disabled, and 2,000/2,000 with passer-king and mop-up both disabled in diagnostic copies.

## Round 8 resumed on Stack-1 (9 Dec)

- Stack-1 and the current time10 base matched 2,000/2,000 after tracing passer-king and mop-up. Checked 300 mirrors. R0 is f26e24c135c9ec10159b0ddc34f8ae6a0405cd5c, the first parity-restored main.
- The r12 + r13 window contains 12,000 games and 116,057 quiet positions (58,008 + 58,049). Fresh Stack-1 self-play had zero duplicates. Verified and deleted all 20 r13 artifacts. The window uses e1d9807 at 16,000 nodes. [r13 Actions](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48283476414)
- Pre-registration: r12 + r13 at 16,000 nodes. A uses lambda 0.25 and B uses 0.15. Both use Stack-1 e1d9807 initialization, seed 8, step 1, cap 60, frozen material, symmetric PSTs and the permanent 80/10/10 game-ID split.
- Both fits must improve audit MSE, keep audit result MSE at or below the incumbent, and keep non-material weights within 250 cp. Stop if audit minus train MSE exceeds 0.00071827, twice the magnitude of Round 2's historical validation-minus-train gap. The historical validation set was used for early stopping.
- Timed gates use holdout starts and require H1 at 0.25 s under both [0, 10] and [0, 20], plus H1 at 0.50 s under [-10, 0], with zero game failures and B1's R4 release and Stockfish 2400 checks. Checkpoints vs R0 cover 0.25 s and 0.50 s, 800 games each, with a final Stockfish transfer check.
- A passed offline: audit 0.01594206 -> 0.01591212, result MSE 0.11970074 -> 0.11953620, audit gap +0.00029859, largest change 6 cp, max non-material weight 159 cp. B passed offline: audit 0.01128903 -> 0.01110346, result MSE 0.11970074 -> 0.11923763, audit gap +0.00033865, largest change 60 cp, max non-material weight 213 cp. Both matched 2,000/2,000 and passed local release checks. All 116,057 rows were relabelled, with 107,687 recovered and 8,370 finished at 38,399 rows/hour.
- Both passed hosted Python 3.11 release checks. A eccabbd and B ac59d25 started parallel 0.25 s Docker holdout SPRTs on c697e80. Merge cutoff Thu 12:00 IST. [A](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48352732780) · [B](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48352732820)
- A undecided at 0.25 s: +25.3 ± 18.1 Elo, 992 games, LLR +2.07 and zero time losses. B stopped at 0.25 s after a 101 ms overrun in wave 2 (100 ms of CPU throttling logged). Stopped Round 8 under its zero-time-loss rule. Neither candidate qualified for merge. [A](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48357904210) · [B](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48357275858)

## Round 8 fresh trial (9 Dec)

- Rishik authorized a fresh trial after the runner-throttling stop. The original results stay closed. Reuse the same registered A and B fits, with published refs eccabbd and ac59d25, since current main has the same engine source as c697e80.
- Start both timed tests from zero games on the public fork with 18 standard jobs each. Use the same holdout book, Docker clock protocol, SPRT bounds, zero-time-loss gate, release and transfer checks. Every gate must finish by Thu 12:00 IST (06:30 UTC).
- The two 18-shard trials started with no carried-over games. [A](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48405581815) · [B](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48405581300)
- A's 0.25 s trial stopped after main forfeited on move 73 in shard 2. The referee measured 303 ms (53 ms over); Docker logged 100 ms of CPU throttling and a 104 ms gap on the same move. [A timing artifacts](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48405581815)
- B was undecided at 0.25 s after 504 games (+206 =141 -157), +33.9 ± 25.5 Elo and LLR +1.47 under [0, 10]. Cancelled wave 2 under the round's zero-time-loss rule. Neither candidate reached 0.50 s or the Stockfish transfer check. No weights qualified for merge. [B first wave](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48405581300) · [B cancelled wave](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48408044184)

## Round 8 dedicated-CPU trial (9 Dec)

- Restart authorized after the two quota-related stops. Reuse registered candidates eccabbd and ac59d25 (r12 + r13, 16,000-node own-engine labels, lambda 0.25 / 0.15). Current main's engine source is identical to c697e80; parity is 2,000/2,000.
- Reset both tests to zero games. Run 18 standard jobs per lane on the public fork using the existing `--docker-pin` mode, which gives each engine container a dedicated CPU without Docker's CFS quota. Keep the holdout starts, both clocks, SPRT bounds, zero-time-loss gate and remaining checks. Merge cutoff Thu 12:00 IST (06:30 UTC).
- Paused at Rishik's request and resumed on 10 Dec at 00:33 UTC after main rechecked at 2,000/2,000 parity. A advanced to 0.50 s. B retained 1,008 completed games at 0.25 s and restarted the cancelled third wave from the same opening. Partial games were excluded. [A at 0.50 s](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48440702684) · [B at 0.25 s](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48440705485)
- Both passed the timed gates with zero time losses in 4,284 games. A finished at +46.5 ± 17.9 Elo (1,008 games, 0.25 s) and +34.9 ± 18.0 (1,008, 0.50 s). B finished at +30.9 ± 15.3 (1,512, 0.25 s) and +45.3 ± 21.3 (756, 0.50 s). The 0.25 s [0, 20] LLRs were +7.60 and +6.38. [A 0.50 s final wave](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48446225824) · [B 0.50 s final wave](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48446268625) · [Stockfish 2400 control](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48448073711)
- A passed Stockfish 2400 at both clocks, 400 games each with zero time losses. Score rose from 28.50% to 32.75% at 0.25 s (+4.25 points, paired SE 2.78) and from 33.75% to 37.63% at 0.50 s (+3.88 points, paired SE 2.82). B also passed, with paired changes of -0.38 and +5.63 points. A advanced as the higher eligible 0.25 s result. [A 0.25 s](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48449843887) · [A 0.50 s](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48454455341)
- A vs R0 at 0.25 s: +75.9 ± 20.5 Elo across 800 games with zero time losses (white +191 =103 -106, black +198 =91 -111). At 0.50 s A scored +30.9 ± 20.8 over 800 games with zero time losses (white +179 =111 -110, black +145 =112 -143). [0.25 s](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48461920949) · [0.50 s](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48461921009)
- A passed the final 400-game transfer rows with no time losses. Stockfish 2100 scored 57.75% / 61.13%, and Stockfish 2300 scored 41.13% / 51.00%, at 0.25 s / 0.50 s. [2100 at 0.25 s](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48466320262) · [2100 at 0.50 s](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48466319981) · [2300 at 0.25 s](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48466320316) · [2300 at 0.50 s](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48466320344)
- The A weights are staged on p2/round8-a for B1. The branch changes only W and matches the tested source. The 63,466-byte release and exact ZIP passed Python 3.11 validation with timing warnings under main's margin. Release mirrors using the exact ZIP's bot passed by 04:57 UTC with zero time losses in 200 games per clock (max 272 / 517 ms). Bot SHA-256 2ec84722f95da9860440f4a86a2ab30de1a071551c3814647bfb78dad2038d3c. Ready for B1's R4 decision before 06:30 UTC. No weights merged. [W-only commit](https://github.com/R1shik123/YSL-TWIZZY-IITB-CHESSBOT-EDITION/commit/6d70a6641505d50b5ad60b26e06e15f4a218c8ea) · [0.25 s release mirror](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48474095142) · [0.50 s release mirror](https://github.com/ishanp765/YSL-TWIZZY-IITB-CHESSBOT-EDITION/actions/runs/48474095279)
