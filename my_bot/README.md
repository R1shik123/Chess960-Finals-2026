# Team name: YSL TWIZZY

**Members:** Rishik Siripurapu, Ishan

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
  positions from our own self-play games, labelled by the game results and by our own engine's deeper search. Stockfish
  was used only on our own machines to test and analyse the bot, never inside bot.py and never as training labels.
- **Time.** The search aims to finish 20 ms past the nominal limit in round one and 10 ms past it in round two. The arena allows 50 ms for overhead. The bot checks the clock every 256 nodes and at every node near its deadline. A per-game guard widens the safety margin after a late return.

## AI tools used
Claude (chat and Claude Code) and OpenAI Codex helped us write and review code, build our testing tools (game
matches, statistics, release checks) and analyse games. All design decisions were ours, and we understand and can
explain every part of the bot.

## About bot.py
bot.py is an automatically compacted copy of our readable source (formatting, comments and docstrings removed; names
unchanged); it plays identically (same node counts on our benchmark). The organisers approved this on 8 Dec 2026.
