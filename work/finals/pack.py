import zipfile,ast
from pathlib import Path
p=Path('pilot.py').read_bytes()
assert len(p)<100000
mods={n.module for n in ast.walk(ast.parse(p)) if isinstance(n,ast.ImportFrom)}|{a.name for n in ast.walk(ast.parse(p)) if isinstance(n,ast.Import) for a in n.names}
assert mods=={'chess','random','math','time','gc','operator'}
readme="""# YSL TWIZZY

Rishik Siripurapu and Ishan

## One-second practice build

The program uses an iterative deepening negamax search with alpha-beta bounds, principal variation search, transposition caching, and late move reductions. Checks and tactical exchanges can extend the search. It uses a classical evaluation with piece-square tables, material, mobility, pawn structure and pressure near the kings. It stops about 18 ms before the nominal deadline and adjusts the safety margin for delays.

The ordinary Chess960 path uses a bitboard search board and verifies the final choice with python-chess. Board subclasses use their own legal moves, win conditions and position state. That search checks for immediate variant wins, tests late alternatives with a narrow window and searches a challenger again when needed. It tracks prior occurrences so a second visit alone does not automatically count as a threefold draw.

## Testing and assistance

We test with local color-reversed matches on common starts. This build predates the official finals rule announcement. Claude, OpenAI Codex and Devin assisted with development, analysis and testing.
"""
with zipfile.ZipFile('../../outputs/Finals/pilot-practice.zip','w',zipfile.ZIP_DEFLATED) as z:
 z.writestr('bot.py',p);z.writestr('README.md',readme)
print(len(p),mods)
