# Chess960 finals handoff

Read PROMPT.md for the operating loop, progress.md for the latest recorded totals, and RESEARCH.md for the experiments and selection rules. This is a private development archive. Do not submit it. The historical qualifiers archive lives at outputs/Chessbot-handover.zip. Extract it separately only for older research. All active scripts are under work/finals and all commands below run from there unless specified. The kit is included next to finals. No repository, GitHub sign-in or remote compute is needed.

## Laptop takeover

The previous PC is paused. You own both match queues. You are explicitly authorised to resume or restart them on the faster laptop. No need to ask again. Use local free compute and keep the machine awake. The old PC recorded two simultaneous flags at 11:05:50 on 15 December. For the cleanest hardware comparison, prefer a fresh series if the deadline permits. Keep all old data for diagnosis.

- Resume in the extracted work/finals folder with run200.py and ladder.py if the pinned hashes match. The scripts skip completed IDs. TRANSFER.json records which games came from the previous PC. The local stop markers are excluded from the archive.
- For a clean restart use the installed environment from work/finals to run python fresh_series.py C:/ChessFinalsFresh with a new writable sibling path of your choice. Keep the old extraction intact. Use the same environment interpreter by absolute path in the new work/finals. Start run200.py first. Once first200/schedule.json exists start ladder.py. Start audit.py --loop and dashboard.py there. For cycle.py run screen.py first to create the new screen manifest. Keep old and new cohorts separate.
- Set the FINALS_WORKERS environment variable in the run200 terminal to choose concurrent head-to-head and control games. The default is one. Start at two on a faster laptop. Allow one further core for ladder.py and headroom for analysis and OS. Increase after testing clock tails, memory and thermal stability. Drain with HOLD before changing concurrency. Use one ladder process only. Do not shorten the one-second game clock.
- The 120-position followup and caution screens finished on the old PC. Relative to Pilot, Protect changed eight choices with two better and six worse. History changed twenty with seven better and thirteen worse. Cautious changed twelve with six better and six worse. No clear winner. Prioritise alternative improvements.

## Critical facts

- The organisers confirmed an eight-game round robin per pair at one second per move. The final surprise variant and final submission cutoff were unknown at this snapshot. Four paired starts are our test design. The kit example is for smoke tests. Keep the competition update in a separate copy of the kit and make a new match manifest.
- Python 3.11, chess 1.11.2 and numpy 2.4.4. One core. 256 MB. Five-second import. Single bot.py up to 102400 bytes and the required README. Use get_move(board, time_limit). Avoid timeouts. The 50 ms tolerance covers worker overhead. The current referee stops after 200 plies, threefold repetition or the fifty-move rule as well as automatic outcomes. Read the kit and new rules before packaging.
- Organiser clarification bans all neural networks including self-trained networks. Classical material, own tuned coefficients and piece-square tables are allowed. Keep AI use truthful. No engine, chess.engine, copies of other engines, network, code loaders, opening books or external resources in the entry. The local analysis engine is for testing only.
- time10.py is the submitted baseline. pilot.py is a frozen practice challenger. The other builds are experiments. No finals winner yet. outputs/Finals/pilot-practice.zip passed quick validation on the example only. Full games were skipped and Windows could not measure memory. Do not submit this unchanged without checking the actual rule.

## Resume or inspect

On the original PC first check running processes, log timestamps and game counts. Leave healthy jobs alone. The apps named below run as Python processes. Never run a second writer to the same experiment, including from another machine. On another laptop use new experiment directories or first arrange a clean switch from the old PC. Avoid a partial copy of a game log. The archived JSONL rows are completed games only. Every game contains the full PGN.

On a clean Windows machine extract the entire outer archive to a short path. Install Python 3.11 and create the environment from the extraction root in PowerShell.

    py -3.11 -m venv work/arena311
    work/arena311/Scripts/python.exe -m pip install -r work/YSL-TWIZZY-IITB-CHESSBOT-EDITION/requirements.txt
    Set-Location work/finals
    ../arena311/Scripts/python.exe verify.py
    ../arena311/Scripts/python.exe run200.py --report
    ../arena311/Scripts/python.exe screen.py --report
    ../arena311/Scripts/python.exe dashboard.py --once

Use [Stockfish 17.1 official release](https://github.com/official-stockfish/Stockfish/releases/tag/sf_17.1) locally. The executable is not distributed. Place the single compatible executable directly under work/sf-audit/stockfish. The original Windows x86-64 AVX2 executable SHA-256 is 5f95eaea0d4eb697381989187ce6eb4d6ad59283c34421765ecc73cdb09ba766. Match launchers check this automatically. For a new machine with matching hashes, record the transfer boundary and report results separately by machine as well as in total. For changed binaries or rules start fresh. Never edit stored hashes to force a continuation. File line endings matter.

Use separate terminals only for inactive jobs. Run each command with the environment Python from work/finals. The two match jobs use one game each. Do not oversubscribe the computer.

    ../arena311/Scripts/python.exe -u run200.py
    ../arena311/Scripts/python.exe -u ladder.py
    ../arena311/Scripts/python.exe -u audit.py --loop
    ../arena311/Scripts/python.exe -u dashboard.py
    ../arena311/Scripts/python.exe -u cycle.py

- run200.py resumes first200/games.jsonl. There are 100 Pilot vs time10 games and 100 common-control games against SF2300, 2500 or 2600, 50 per bot. The first nine games ran with three workers before reducing concurrency due to timeouts. Use JSONL over console logs as concurrent messages can interleave.
- ladder.py resumes ladder-pilot/games.jsonl. Each rung has 60 distinct Chess960 layouts, both colors, 120 games. Require 68 or more outright wins. Advance 2600, 2700, 2800, 2900, 3000, 3100, 3190 then unrestricted for this engine. Stop at the first failed rung. Report opponent errors separately. Never claim the unrestricted engine has a particular rating. These UCI settings are approximate practice opponents. New candidates require a new name and clean confirmation layouts. The same schedule on a new build is a paired comparison only.
- For a controlled pause create an empty HOLD in first200 or ladder-pilot. Let the current game finish. Remove only the relevant marker before resuming. Check the original PC logs resume.err, ladder.err, audit.err, dashboard.err, cycle.err and corresponding .log files. Check new sessions in their own terminal logs. Stop analysis via AUDIT-HOLD, DASH-HOLD, SCREEN-HOLD or RND-HOLD in work/finals. A new session should check for deliberate pauses.
- audit.py annotates completed games. dashboard.py refreshes outputs/Finals/progress.md every 30 seconds. These loops run for up to 24 hours per launch. cycle.py runs up to eight hours per launch. It waits for screen.py to complete, runs timing once, updates the offline fit after twelve new clean duels, replays new mistakes and refreshes the handoff about every 15 minutes. It does not change pinned bots. If screen.jsonl is incomplete, resume screen.py first. Run probe.py manually for the most important forced-line comparisons. The scripts continue only while the machine stays awake. Agent research is separate from the scheduled local computations.
- Run handover.py for an updated archive. Use match8.py --help for new rule sets. Pin a unique output directory and seed. Use --workers 1 when clocks are tight. Run verify.py, test_finals.py, bench.py and the official validator on a clean copy. Check that the generator targets the intended build before packaging. build.py and pack.py target Pilot, so do not run them against live pinned files.

## Selection

Use actual-variant peer results to choose the finalist. The SF ladder is separate. Treat history.py as a lead for study. Guard against promotion from tiny samples. The current training proposal failed to improve the paired move screen. The pilot replay timing median was 0.9822 s across 16 positions, max 0.9857 s, mean depth 7.25 at about 44.6k nodes/s. Anchor_ep had similar speed and mean depth 7.31. Those replays omit full worker overhead. Keep the 18 ms internal margin until wall-clock game tails justify changing it. See progress.md and timing-cycle.log.

The previous GitHub project was blocked. No Actions or paid services. The separate public project contains no working code. Keep this archive private.

## New follow-up

followup.py is a prescheduled development screen of 120 other historical validation positions from the same layout split, excluding the initial 84 FENs. Compare Pilot, Protect and History at 36,000 nodes. Grade changed moves with 90,000 nodes per forced root move. Check followup.log, followup.err and followup.jsonl. Use followup.py --report for a summary. Pause with FOLLOWUP-HOLD. If interrupted, resume followup.py once. The screen is separate from ladder games and confirmation. Current machine uses one worker each for the controls and ladder, plus intermittent analysis. Monitor late results. Pause secondary work first if timing degrades.

A second queued screen, caution.py, waits for all 120 followup rows and compares Pilot vs cautious.py on exactly those positions. This tests the RFP improving bonus independently. See isolate.py, margin.py, their logs and RESEARCH.md. Monitor caution.log, caution.err and caution.jsonl. CAUTION-HOLD stops this job. A paused followup job may also stop the waiting job. Resume with the same interpreter and command if inactive. Both screens are diagnostic. The only play matches at this snapshot are run200 and ladder. There are zero GitHub runners.

