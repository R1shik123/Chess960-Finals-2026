# B2 loop v2: make the evaluation stronger without fooling ourselves (Wed 9 Dec -> Thursday freeze)

Supersedes docs/prompts/B2-loop.md (keep its commands; this file changes the rules around them).

**Goal.** Raise main's strength through evaluation weights, measured only on games the tuning never saw,
at the tournament clocks.
**A W merge passes only if ALL hold:**
`tune.py --check my_bot` 2000/2000 on the rebased main; timed farm SPRT on HOLDOUT starts at 0.25 s
[0, 20] H1; non-regression SPRT at 0.5 s [-10, 0] H1; 0 time losses, illegal moves and crashes;
audit-set loss lower than the incumbent's.
**Allowed inputs:** our own self-play from TUNING starts, our own search labels, game results.
**Never:** Stockfish or any external labels (D-001); holdout or scoreboard games as training data;
edits outside EVALUATION / CONSTANTS: EVAL / tools; data or artifacts in git; printed CSV rows.

## Step 0: unblock (the loop is stopped on parity 944/2000 since Stack-1)
1. features.py traces `USE_PASSER_KING` (E2) as a tunable linear EG term and `USE_MOPUP2` as an offset,
   including its "no 50-move fade with a lone king" rule, exactly as bot.py computes them.
   Pass: `tune.py --check my_bot` 2000/2000, mirror test 0, `tune.py --selftest` and `eval_bias.py --selftest` pass.
2. Stable game id: `datagen.py extract` writes `gid` = first 12 hex of sha1(start FEN + " " + UCI moves).
   Re-extract existing PGNs. tune.py splits by `gid` into train 80% / validation 10% (early stopping only) /
   audit 10% (gate only; never fitted or used for stopping). The same gid lands in the same split in every
   round, so audit games are never trained on, now or later.
3. Freeze the reference R0 = the first main commit with restored parity. Record its SHA in p2-loop.md.

## The overfitting rules
1. Three separate pools. Data comes only from tuning starts (datagen.yml already builds books from
   `chess960_tune.epd`). Decisions use only holdout starts (`chess960_holdout.epd`). The final confirmation
   (rule 6) uses fresh seeds on holdout starts and is run once per candidate shortlist, never to choose among variants.
2. Pre-register every round BEFORE fitting: append to p2-loop.md the window, both candidates' exact arguments,
   the gates and the SPRT bounds. No third candidate after seeing results. At most one merge per round.
3. The SPRT's Elo at stopping is inflated (it stops when lucky). Record it; never add these numbers up.
   Progress is measured only by the checkpoints in rule 6.
4. Every trial is logged, including gate drops and H0s: CHANGELOG line plus p2-loop.md, with SHAs, run ids, seeds.
5. Trust region: per round, no weight moves more than 60 cp (`--max-change 60`), no non-material weight beyond
   +/-250. Report the train - audit loss gap; if it is more than twice round 2's gap, stop.
6. Checkpoints, fixed length (`farm.py --no-sprt --max-games N`), holdout starts, pre-set N:
   after every merge, main vs R0 at 0.25 s and at 0.5 s, 800 games each; before the freeze also 1.0 s, 400 games.
   Report Elo with its 95% interval and W/D/L by colour. If a checkpoint vs R0 is <= 0, or lower than the
   previous checkpoint by more than its interval, revert W to the last checkpointed W and stop.
7. Transfer: after the last merge, one Stockfish scoreboard pass as in p2-scoreboard.md (2100 and 2300,
   0.25 s and 0.5 s, 200 holdout starts). If any row's score is below the latest scoreboard's row (main 1130e73)
   by more than 3 percentage points, revert to the last W that met this.
8. Drift monitor: after each merge, eval_bias on the newest moves.csv. Flag (do not act) if the global scale
   or any family multiplier moves by more than 0.2 from the previous round.
9. Finals mix: tuned W is for standard Chess960 only; variant boards keep their presets (p2-04, A3's playbook).

## Each round k (unchanged parts: see B2-loop.md steps 1-3 and 6-9)
Window = two newest game sets, relabelled by current main at 16,000 nodes (one teacher per window).
Candidates: A `--lam 0.25` (won rounds 2, 4, 5), B `--lam 0.15`, both `--init my_bot --max-change 60`.
Gate on the AUDIT split. Test both on holdout starts in parallel, merge the larger H1, then rule 6.
A round that cannot finish its SPRTs and checkpoint before the freeze is not started.
Time: step 0 about 3 h (relabel the window again: Stack-1 changed the teacher), a round 6-8 h. Expect one
round before the freeze, two at most; the 1.0 s checkpoint and the scoreboard pass come last.

## Stop and report (in p2-loop.md, then wait for A2)
Parity below 2000/2000; any time loss, illegal move or crash; a failed checkpoint or transfer check; two rounds
without H1; the freeze (Thursday, 12:00 IST per PLAN.md unless A1's LOG says otherwise).
Report per round, max 10 lines: pre-registration line, data counts, both gates (audit before -> after, gap),
SPRT lines, checkpoint line, decision.
