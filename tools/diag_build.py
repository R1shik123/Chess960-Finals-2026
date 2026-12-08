"""Diagnostic build (A1, Codex step 1): turn every '# DIAG: <statement>' comment in my_bot/bot.py into code and write
diag/bot.py. The release build strips comments, so the shipped bot never runs any of it. Counters live in
DIAG_STATS / DIAG_NAMES; root iteration records in DIAG_ROOT (completed) and DIAG_NOW (in progress at interruption)."""
import re, sys
from pathlib import Path
src = Path(sys.argv[1] if len(sys.argv) > 1 else "my_bot/bot.py").read_text()
out = re.sub(r"^(\s*)# DIAG: ", r"\1", src, flags=re.M)
Path("diag").mkdir(exist_ok=True)
Path("diag/bot.py").write_text(out)
compile(out, "diag/bot.py", "exec")
print(f"diag/bot.py written: {src.count('# DIAG: ')} diagnostic statements enabled")
