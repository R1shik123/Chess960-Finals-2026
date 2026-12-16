# calvar: calconv with a stronger variant search path

Prepared 2026-12-16 with Claude (Anthropic's AI assistant), working with Ishan. calvar is a candidate. It has not been packaged or submitted. Read this before deciding anything.

## Why this exists

The finals rule arrives as a `chess.Board` subclass in the organisers' `variants.py`. `get_move` only uses the fast standard core when `type(board) is chess.Board`. That means every finals move runs on the python-chess path: `negamax`, `_qs` and `order_moves`.

In calconv that path sets `prune_ok = ... and STANDARD`. As a result, reverse futility, null move, futility and SEE pruning are never active on it.

Measured on one core of the Linux sandbox at 1 s per move:

| Path | Nodes per second | Depth |
|---|---|---|
| Standard core | 50k–60k | 7–8 |
| Variant path (chess-like rules) | 26k–28k | 5–6 |
| Variant path (atomic) | 15k–17k | 4–5 |

## What changed

`make_calvar.py` builds `calvar.py` from calconv. The input is pinned by SHA-256 `86e225d1…`.

The output is `calvar.py`, SHA-256 `c64f18c9709322935fe456870bd34ac06380da7f3197225f8c3eabbe223e452a`, 70,515 bytes, LF line endings.

Only functions used for non-standard boards change. The core (`Core`, `_c_*`) is untouched, so standard Chess960 play is identical to calconv. Every change has a switch.

| Switch | What it does |
|---|---|
| `VAR_POLICY`, `VAR_OTHER` | Turns pruning on for the variant path. Each tuple is (reverse futility + futility, null move, SEE). |
| `USE_ATOMIC_GAIN` | **Bug fix.** Scores atomic captures by the material the explosion actually wins or loses. |
| `USE_STATIC_SKIP` | Skips static evaluations that nothing reads when pruning is off. |
| `FIX_ROOT_STATIC` | Sets `STATIC[0]` to the root's static eval. |

### `VAR_POLICY`, `VAR_OTHER`

Default tuples:

| Rule family | Tuple | Meaning |
|---|---|---|
| Antichess, giveaway, suicide | (0,0,0) | No pruning, unchanged from calconv |
| Atomic | (1,0,0) | Pruning, but no null move and no SEE |
| Crazyhouse | (1,1,0) | Pruning and null move, but no SEE |
| Everything else, including 3check, king of the hill and custom finals rules (`VAR_OTHER`) | (1,1,1) | All pruning on |

The futility check doesn't rely on standard-chess check rules. On non-standard boards it pushes the move and only prunes it if it neither gives check nor ends the game under that board's own rules.

### `USE_ATOMIC_GAIN`

calconv's quiescence delta pruning compared against the captured piece alone. It therefore threw away captures that explode the enemy king whenever it was behind on material.

In a test position, calconv's `qsearch` returned **−1042** where the true result is a win. calvar returns **99999**.

Atomic captures are now ordered as follows:
1. king blasts;
2. captures that win material;
3. quiet moves;
4. captures that lose material.

### `USE_STATIC_SKIP`

This is a same-tree speed-up, verified identical (move, score, nodes) on five variants. The measured gain was between 0.98× and 1.16× across runs, which is about noise level. It only matters where pruning stays off.

### `FIX_ROOT_STATIC`

Nothing ever wrote `STATIC[0]`, so the "improving" check two plies in compared against 0. This is fixed on the variant path only. **The same quirk exists in `_c_negamax`.** I left it alone so the standard path stays identical; consider it separately.

## Evidence

### Tests

`test_calvar.py` passes:
- the standard core gives results identical to calconv;
- the same-tree mode is identical on plain, atomic, antichess, 3check and crazyhouse;
- legality fuzzing passes on all 9 kit variants: legal move returned, board restored, no error or fallback;
- calvar took a one-move atomic win in 88 of 88 random positions.

### Time to a fixed depth

Measured with `ttd`, 10 random positions each:

| Rule | Depth | calconv | calvar | Speed-up | Same move |
|---|---:|---:|---:|---:|---:|
| plain (subclass) | 5 | 7.55 s | 2.59 s | 2.9× | 10/10 |
| 3check | 5 | 7.16 s | 2.46 s | 2.9× | 10/10 |
| kingofthehill | 5 | 7.19 s | 2.22 s | 3.2× | 9/10 |
| atomic | 4 | 3.81 s | 1.17 s | 3.3× | 10/10 |
| crazyhouse | 4 | 4.48 s | 1.90 s | 2.4× | 9/10 |
| example-nocastling | 4 | 3.98 s | 1.23 s | 3.2× | 7/10 |

### At the real clock

Both builds searched the same 50 positions at 1 s per move:

| Rule | Mean depth, calconv | Mean depth, calvar |
|---|---:|---:|
| no-castling | 5.4 | 6.8 |
| atomic | 5.7 | 6.5 |
| 3check | 5.4 | 6.9 |
| king of the hill | 5.7 | 6.9 |
| crazyhouse | 4.8 | 5.8 |

calvar's median move time was 0.982 s and its maximum 1.003 s. calconv's maximum was 1.010 s.

### Paired games

These were played with `ab.py` at 0.2 s per move with `POLICY_CLOCK=1.0`, so both builds used their finals parameters. Logs are in `calvar-ab/`.

| Rule | Games | calvar W–D–L | Score | Mean per pair (of 2) |
|---|---:|---:|---:|---:|
| example-nocastling | 28 | 19–5–4 | 76.8% | 1.54 (se 0.16) |
| atomic | 81 | 53–3–25 | 67.3% | 1.34 (se 0.10) |

There were 0 illegal moves, errors or timeouts.

**Caveats:**
- The clock was short.
- Games ran on one core, in one process, without the worker.
- The sample is small.
- Score-based adjudication was used. It only applied when both bots agreed, and it only saved time.

This is screening evidence, not a confirmation.

## How to validate on the laptop

From `laptop/work/finals`:

    python make_calvar.py          # rebuilds calvar.py; refuses if calconv.py changed
    python test_calvar.py          # full checks, a few minutes on one core
    python ab.py calvar calconv NAME 1.0 calvar-ab/NAME-1s.jsonl --budget 3000

Use the real finals rule `NAME` once `variants.py` is updated. For the decision, prefer the team's own peer and confirmation protocol under the real rule: mirrored starts, a fixed decision rule, and one writer.

## Finals-day checklist (24 hours)

1. Drop the organisers' `variants.py` into a separate kit copy. Read what the rule changes.
2. Set the policy tuple for that rule in `VAR_POLICY`. The key is its `uci_variant` name; unlisted names use `VAR_OTHER`. Three questions decide the tuple:
   - **Null move:** turn it off if passing is meaningless or zugzwang is common, for example forced captures.
   - **SEE:** turn it off if captures don't simply swap material, for example explosions, captured pieces going into a pocket, or captures that are forbidden or compulsory.
   - **Pruning:** keep it on unless quiet moves can win instantly in ways the futility check misses. That check already catches checks and game-ending moves.
3. Run `test_calvar.py`, then `python play_local.py --variant NAME --time 1.0`, then `make_submission.py --round 3 --variant NAME` on calvar renamed to `bot.py`.
4. Play a 1 s A/B against calconv under the rule, with as many mirrored starts as time allows. Keep calconv if the result is unclear.
5. Validate the exact zip with the full kit (this copy still lacks `examples/random_bot.py`). Upload once.

## Time allocation review

There's no change here. calconv's scheme is sound for per-move clocks:
- It stops hard at the limit minus 18 ms.
- `SOFT_STOP` is unused. That's correct, because unused time doesn't carry over to the next move.
- On variant boards the clock is checked every 32 nodes, and every node near the deadline.
- An adaptive guard widens the margin after a late move.
- Results from a partial iteration are kept when a root move raises alpha.

The measured 1 s maximums are above: 1.003 s for calvar and 1.010 s for calconv. Recheck timing in the arena-mirror Docker setup (1 CPU, 256 MB) under the real rule, because a slower rule means fewer nodes between clock checks.

## Open questions and next experiments

- **Atomic ablation:** how much of the atomic gain comes from pruning, and how much from the blast fix? Test with `VAR_POLICY['atomic']=(0,0,0)` against calconv.
- **Null move in atomic:** currently off. Untested either way.
- **Confirmation at 1 s** under the real rule.
- **Core `STATIC[0]` quirk:** affects standard play only.

## References

These concepts were reimplemented here, not copied:
- Null move and its zugzwang caveat: https://www.chessprogramming.org/Null_Move_Pruning
- Reverse futility: https://www.chessprogramming.org/Reverse_Futility_Pruning
- Futility: https://www.chessprogramming.org/Futility_Pruning
- Delta pruning: https://www.chessprogramming.org/Delta_Pruning
- SEE: https://www.chessprogramming.org/Static_Exchange_Evaluation
- Atomic explosion mechanics were checked against python-chess 1.11.2 `chess/variant.py` (`AtomicBoard._push_capture`). The blast is centred on the destination square, and pawns in the ring survive.
