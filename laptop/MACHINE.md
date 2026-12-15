# Laptop clean series

Started 2026-12-15 on the laptop: Intel Core Ultra 7 255HX (8P+12E, 20 threads), 30 GiB RAM, Linux (CachyOS).
Python 3.11.18, chess 1.11.2, numpy 2.4.4 (env: /home/om/Projects/chessbot/finals/work/arena311).
Stockfish 17.1 official Linux x86-64 AVX2 build, SHA-256 7fecbc0b26454b62be5e3b237b58dc5666401b56e520aeb1b0bf8f53fa8f2ef3,
stored as sf-audit/stockfish/stockfish.exe so the unchanged launchers find it. It differs from the Windows binary
(5f95eaea...), so this is a fresh series, not a continuation. Old PC data stays intact in /home/om/Projects/chessbot/finals.
Report old-PC and laptop cohorts separately.
2026-12-15 11:43:30 run200 drained at 13 games; restarted with FINALS_WORKERS=12 (on battery at restart)
2026-12-15 11:47:41 on AC, power profile set to performance. 12 workers: 30 games, 0 flags, slowest move 1.015 s. CPU package 103 C, cores 4.3-4.6 GHz (heat-limited), so concurrency was not raised further.
2026-12-15 12:24:53 run200 complete: 200 of 200, 0 errors, slowest returned move 1.026 s. Ladder continues alone.
2026-12-15 12:50:37 started peer.py: calibrated vs pilot, 120 unused layouts (240 games), PEER_WORKERS=12, alongside the ladder. 168 more unused layouts reserved for confirmation.
2026-12-15 13:37:42 peer.py complete: calibrated vs pilot 240 games 87/77/76, 52.3%, +2.3 points (95% -2.9 to +7.3), 0 flags. Inconclusive; confirmation layouts left unused.
2026-12-15 13:47:38 convert build (wider mop-up) mated 220/220 vs pilot 215/220 in conversion/. Started peer.py --a cautious --b pilot on the same 120 screening layouts, 10 workers.
2026-12-15 14:44:25 cautious vs pilot complete: 240 games 73/94/73, 50.0%, paired +0.0 (95% -4.8 to +4.8), 0 flags. Not promoted. Started confirm.py: calconv vs time10 on the 168 reserved layouts (336 games), 12 workers, decision rule fixed in confirm-calconv/protocol.json.
2026-12-15 15:38:48 all jobs stopped on request with HOLD markers (confirm 267/336, ladder 118/120); audit, dashboard and cycle stopped via AUDIT-HOLD, DASH-HOLD, RND-HOLD; sleep inhibitor ended.
