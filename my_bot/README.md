# Team name: YSL TWIZZY

**Members:** Rishik Siripurapu (<roll number>), <teammate name> (<roll number>)

## Our approach
- **Board and move generation:** our own Chess960 board inside the search (bitboards, integer moves, make / unmake,
  incremental hashing and material / piece-square sums, Chess960 castling). The move we return is always checked
  against `board.legal_moves`; python-chess is kept as a fallback.
- **Search:** iterative deepening alpha-beta (negamax) with aspiration windows, a transposition table, null-move
  pruning, reverse futility and futility pruning, late-move reductions, internal iterative reduction and check
  extensions; move ordering by hash move, captures (MVV-LVA with static exchange evaluation), killers and history. A
  quiescence search covers captures, promotions, check evasions and quiet checks. Some search parameters are tuned
  separately for the 0.5 s clock.
- **Evaluation:** a linear evaluation with tuned weights, blended between middlegame and endgame: material and
  piece-square tables, pawn structure and passed pawns (with king distance), mobility and king-zone attacks, king
  shelter, bishop pair, rooks on open files, threats against pieces, and endgame knowledge (unwinnable material,
  driving a lone king to the edge to mate, the 50-move rule). The weights were fitted offline (Texel-style tuning) on
  positions from our own games, scored by game results, our own search and Stockfish; Stockfish was used only on our
  machines for testing, analysis and those offline labels, never inside bot.py.
- **Time:** each move searches until just before the given limit; the clock is checked every 256 nodes and at every
  node near the deadline, and a per-game guard widens the safety margin if a move ever runs late.

## AI tools used
Claude (chat and Claude Code) and OpenAI Codex helped us write and review code, build our testing tools (game
matches, statistics, release checks) and analyse games. All design decisions were ours, and we understand and can
explain every part of the bot.

## About bot.py
bot.py is an automatically compacted copy of our readable source (formatting, comments and docstrings removed; names
unchanged); it plays identically (same node counts on our benchmark). The organisers approved this on 8 Dec 2026.
