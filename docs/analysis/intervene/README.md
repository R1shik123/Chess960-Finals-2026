# Review classifier fix and intervention study (Codex review 9 Dec, items 2-3)

## Item 2: tools/review_steps.py
Each replay now records separately the RETURNED move, the LAST COMPLETED (in-window) iteration and the
INTERRUPTED attempt (cut depth, move adopted mid-iteration). Stockfish also scores every other move the replays
returned or completed with ("third"). "EVALUATION" is renamed PERSISTENT-DISAGREEMENT (both replays' last completed
iterations still prefer the game move) and a new INTERRUPT class catches returned != last completed.

| set | DEPTH | BOTH-FIND | PERSISTENT-DISAGREEMENT | INTERRUPT | OTHER |
|---|---|---|---|---|---|
| review-025 (main, SF2100 0.25 s) | 2 | 1 | 1 | 2 | 4 |
| review-05 (main, SF2100 0.5 s) | 0 | 0 | 6 | 1 | 3 |
| flips-fix (bot 1130e73) | 1 | 1 | 4 | 2 | 0 |

Files: steps2-*.json.

## Item 3: tools/intervene.py (root forced to each candidate, Stockfish's line walked, cold 29.8k replays)
At every ply: Stockfish 100k score, our search FREE and FORCED to Stockfish's next move, our static eval by family.
Scores from our side.

| decision | game / SF | ours at ply 1 (free / forced) | where it diverges | verdict |
|---|---|---|---|---|
| flips-fix #9 gxf6 vs Qxf6 | -169 vs +122 | +160 / +90 (SF -199); Qxf6 +139 / +164 | ply 1, static +231 vs SF -199; gap stays 200-300 for 6 plies | EVALUATION gap: our eval rates gxf6 = Qxf6 (+3 net: structure -41, shelter only -16, rook semi-open +23, threats +28) while SF puts it 290 cp worse (exposed king on f8 vs Nf5/Qh4) |
| review-05 #9 Bd7 vs Bf7 | -374 vs -119 | -3 / -105 | ply 1: FREE misses the reply Nd5 (wins a pawn); forced to it we score -105, below Bf7's -41 | SEARCH (reply ordering/depth): with SF's reply first we would have chosen Bf7; remaining ~270 cp is evaluation |
| review-025 #1 Nb3 vs Nf5 | -543 vs +42 | +198 / +198 | forced score falls 198 -> 161 -> 80 -> 15 -> -29 along the line; a piece is lost at ply 6 | HORIZON: a 6-ply tactic, not the evaluation |
| flips-fix #1 Be3 vs Nc3 | -312 vs +33 | +21 / +31 | ply 1, material level along the line, ours ~0 vs SF -300 to the end | EVALUATION gap (positional: bishop pair -44, queen activity), no tactic |

Reading: of 4 persistent disagreements, 2 are evaluation gaps (king exposure / positional), 1 is a missed reply
that ordering would fix, 1 is a horizon tactic. "Persistent disagreement" is therefore not one cause; the
FORCED-vs-FREE column separates search from evaluation. Diagnostic only; nothing in the bot changes.
