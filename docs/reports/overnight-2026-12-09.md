# B1 overnight report, Wed 9 Dec 2026 (to 15:58 IST)

Main is now **dc49c41** (Stack-1). Release e02cce6b..., 63,463 bytes; kit `dist/ysl_twizzy_dc49c41_kit.zip` sha256
28bfcc8ccecfe2d27aba41701eaafcfa6d832a862c4ad0fb35a5cab4b2dd155e, validate.py PASSED (Python 3.11.9).
Older fallback kept: main 5c895d5, release 696d99f7..., ZIP 799a1481...

## Merges (2)
| Merge | 0.25 s | 0.5 s | Timing |
|---|---|---|---|
| CLOP Round-2 values -> R2_PARAMS (7a3ae1e) | untouched (40/40 identical) | H1 +21.6 +/- 13.6 (1920 g) | mirror 104 + 104 g, 0 TL |
| STACK-1 = evasion port + mop-up 1-2 + passer-king (dc49c41) | H1 +56.5 +/- 20.8 (744 g) | H1 +49.9 +/- 19.1 (960 g, tune) and H1 +42.4 +/- 19.5 (840 g, holdout) | mirror 304 + 200 g, 0 TL |

## Components (each vs its parent)
| Candidate | Clock | Games | Elo | LLR | Decision |
|---|---|---|---|---|---|
| Evasion (Codex) vs Build A3 | 0.25 | 1488 | +29.0 +/- 15.3 | 3.50 | H1 |
| Evasion port on main | 0.25 | 1116 | +31.8 +/- 17.5 | 2.96 | H1 (in Stack-1) |
| Evasion port on main | 0.5 | 1320 | +24.0 +/- 15.0 | 2.72 | paused (superseded by Stack-1) |
| Passer-king E2, PASSER_KING 1 | 0.25 | 2604 | +18.3 +/- 11.0 | 3.69 | H1 (in Stack-1) |
| Passer-king | 0.5 [-10,0] | 960 | +28.7 +/- 18.0 | 3.16 | H1 |
| Passer-king screen 12.6k nodes | n | 1560 | +27.9 +/- 11.9 | 4.55 | H1 |
| Mop-up a04b961 (mate test 13/13) | 0.25 [-10,0] | 4836 | +3.5 +/- 7.9 | 3.75 | H1 (in Stack-1) |
| CLOP R2 values | 0.5 | 1920 | +21.6 +/- 13.6 | 3.11 | H1, merged |
| CLOP path-A winner | 0.25 | 4092 | -5.5 +/- 9.1 | -3.88 | H0 |
| Corner bishop screen | n | 5460 | +6.6 +/- 4.8 | 3.49 | H1 -> timed on Stack-1 running |
| Evalpack (safe checks 45 + low mob 24) screen | n | 1560 | -15.6 +/- 14.1 | -3.10 | H0 |
| Safe checks alone screen | n | 3120 | -5.6 +/- 10.2 | -3.01 | H0 |
| Early queen screen | n | 5460 | -4.3 +/- 7.6 | -4.60 | H0 |
| Texel W1 (807k SF labels, lam .3, cap 40) screen | n | 780 | -86.8 +/- 21.2 | -6.41 | H0 |
| Texel W1c (cap 15) screen | n | 780 | -33.5 +/- 19.8 | -2.96 | H0 |
| Texel W1d (lam .7, cap 10) screen | n | 3900 | +1.6 +/- 8.9 | -0.98 | running (flat) |
| Build A3 (terminal-cache fix) | 0.25 [-10,0] | 6324 | -4.2 +/- 7.1 | -0.03 | undecided at cap |
| Build A3 | 0.5 [-10,0] | 2400 | -7.8 +/- 11.6 | -0.87 | running |
| Quiet SEE (cheap form) | 0.25 | 5580 | -0.2 +/- 7.7 | -2.45 | running, near H0 |
| S11 v2 mode 2 / mode 3 | 0.25 | 6324 / 6324 | +4.9 +/- 7.1 / 0.0 +/- 7.1 | 0.49 / -2.62 | undecided at cap (out) |
| Time push +5 ms (HARD_MARGIN -0.005, HARD_STOP 1.1) | 0.25 / 0.5 | 1536 / 3120 | H1 / +11.3 +/- 10.1 | - / 2.21 | 0.5 running; needs timing gate |

Contempt (Lane 4, main 5c895d5, 1116 g per cell): SF1800 c10 69.3%, c50 68.8%; SF2100 c10 50.7%, c50 53.1%.
c50 does not raise SF1800 points (rule) -> CONTEMPT stays 10.

## Running now
- Stack-2 inputs: corner bishop on Stack-1 (0.25 [0,10], 744 g +5.6 +/- 20.3); A1 C3 part 2 USE_QCHECK_EXTRA on main
  (c3b-025); A1 mop-up part 3 on main 2d423ac vs Stack-1 release (m3-025 / m3-05 [-10,0]); TEMPO 14 vs 7 on main.
- Time-push mirror ladders, Docker, 2000 g each: p1/a1-time0 (deadline = limit) and p1/a1-time10 (limit + 10 ms) at
  0.25 and 0.5 s. Adoption needs Rishik's call after the ladder.
- CLOPs: t0_qs 334/480, r2_qs 308/480, lazy M025 177/300 (lazyqs05 done: LAZY_MARGIN 254).

## Notes / problems
- Mac rebooted ~01:27 GMT: all orchestrators died; 21 tests resumed from state, nothing lost.
- W1 first screen played 0 games (control file absent on main-based branch) - fixed and re-run.
- First paired-oracle run never ran (no `__main__` guard, spawn loop) - fixed. The oracle is not predictive for W
  (W1 neutral on oracle, -86.8 in games).
- A1's mate_technique KBNK start was illegal (fixed on main by A1). Stack-1 mates 12/13 (KBNK from b1 at 99 plies);
  mop-up part 3 (m3) fixes it, under test.
- A1's S5 runs were invalid (USE_S5=2 parsed as bool); not re-run, quiet SEE tested via p1/qsee instead.
- Old S11 34c1ae2 run paused (A1 request).

## Needs Rishik
1. README on main is the kit template (A1 draft p1/a1-readme needs roll numbers + approval) - release blocker.
2. Time push: after the ladders, approve time0 (deadline = limit) or time10, or neither.
3. Build A3: formally undecided; A1's depth-7 check says identical moves. Keep out of the finalist unless you want the
   correctness fix in (cost appears ~0).

## 17:00 IST update (B1)
- Evasion confirmed separately at 0.5 s: H1 +23.0 +/- 13.8 (1560 g). Stack-1 0.5 s second start set: H1 +42.4.
- Running (games, Elo): mop-up part 3 m3 vs Stack-1 0.25 372 g -1.9 +/- 28.9, 0.5 180 g +15.5 +/- 43.3; TEMPO 14
  372 g +7.5 +/- 31.9; QCHECK_EXTRA 372 g -6.5 +/- 28.9; corner bishop on Stack-1 1116 g +6.5 +/- 16.5; time push +5
  at 0.5 3360 g +10.0 +/- 9.7 (LLR 1.98); W1d screen 4680 g +1.0 +/- 8.2 (flat); Build A3 0.5 2520 g -5.5 +/- 11.3;
  quiet SEE 5952 g +0.1 +/- 7.4 (near H0); lazy qsearch ported to main (p1/main-lazy), 0.5 s A/B started.
- Stockfish scoreboard of the best bot started: Stack-1 release vs SF2300 at 0.25 (600 g) / 0.5 (360 g), paired with
  the old main 696d99f7 on the same holdout starts; Stack-1 vs SF2100 at 0.25 (600 g).
- Time-push mirror ladders (Docker, 2000 g each): time0 / time10 at 0.25 at 1008 g; 0.5 s running. Rishik's rule:
  time10 if its timeout probability is very small, else time0. Archived ladders (push05-p010 etc.): forfeits track
  the CPU-freeze rate (~2-4e-5 / move) at every setting; time10 3 / 81,636 moves.
- Finalist candidate now: main dc49c41 (release e02cce6b, ZIP 28bfcc8c). Fallback 696d99f7 / ZIP 799a1481.
- Still needs Rishik: README (p1/a1-readme) roll numbers + approval.

## FINALIST RULES (B1 decision, D1-088; adopted from A1 round 27, Wed 9 Dec)
Base = current main (dc49c41 lineage). Nothing undecided at Fri 06:00 IST ships.
- Speed bundle (gen-loops + make-locals + attacked-filter): IN unless its non-regression is H0.
- Time: time10 (HARD_MARGIN -0.010, HARD_STOP 1.1) IN if the 2,000-game ladders show forfeits <= the freeze rate and
  no non-freeze return > limit + 35 ms at both clocks; else time0. Release with ALLOW_PAST_LIMIT_MS=15. Rishik's rule:
  time10 if the timeout probability is very small.
  - 0.25 s ladder: time10 3 forfeits / 270,486 moves (1.1e-5, <= freeze rate), max non-freeze +12.8 ms -> pass;
    time0 1 / 275,522, max +3.2 ms. 0.5 s ladders pending.
- Mop-up part 3 (m3): IN unless H0.
- Pack / early queen / TEMPO 14 / corner bishop / NMP_EVAL_DIV / lazy qsearch / eval cache / contempt: H1 only
  (a 0.5 s-only winner goes through R2_PARAMS).
- Confirmation: FINAL=1 build + T1 suites + A/B vs main release e02cce6b at both clocks, >= 3,000 games each, lower 95%
  bound > -10 Elo, 0 extra time losses. On failure drop the newest non-exact item and re-confirm.
  Fallback: main release e02cce6b (kit 89463e3d with README).

## Hand-off (Wed 9 Dec ~20:00 IST, laptop closed)
- Main 926fa97 = Stack-1 + README + time10. Release 860f90cb (63,464 B, --allow-past-limit-ms 15); kit
  dist/ysl_twizzy_926fa97_kit.zip sha256 d35d1c343e011464... (validate PASSED). Not yet confirmed by the final A/B.
- Confirmed fallback: main e716f0c release e02cce6b, kit ysl_twizzy_e716f0c_kit.zip sha256 89463e3d...
- Running on GitHub when the laptop closed (results collect on resume): speed bundle sp-025/05, mop-up 3 m3-025/05,
  pack-m3-025, lazy-05, ec-025/05, cbishop-s1-025, tempo14-025, nmpev-025/05, square-025, c20-self, buildA3-05,
  t10main-smoke025/05; CLOPs t0_qs, r2_qs, lazyM025.
- Resume everything: bash ~/bc/RESUME-B1.sh (copy: docs/reports/b1-resume-2026-12-09.sh). Farm state is saved per
  wave; no games are lost.
- Next steps: merge speed bundle + m3 on non-regression pass; H1-only extras; final A/B of the finalist build vs
  e02cce6b at both clocks (>= 3,000 g, lower bound > -10, 0 extra time losses) before Fri 06:00 IST.
