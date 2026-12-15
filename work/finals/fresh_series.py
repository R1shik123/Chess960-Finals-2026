"""Prepare a NEW folder for a clean laptop run. The extracted handoff remains intact."""
from pathlib import Path
import shutil,sys
dev=Path(__file__).resolve().parent
old=dev.parents[1]
def fresh(dest):
 dest=dest.resolve()
 if dest==old or old in dest.parents:raise ValueError('Choose a new sibling of the extracted archive directory')
 dest.mkdir(exist_ok=False)
 d=dest/'work/finals';d.mkdir(parents=True)
 kit='work/YSL-TWIZZY-IITB-CHESSBOT-EDITION'
 shutil.copytree(old/kit,dest/kit,ignore=shutil.ignore_patterns('__pycache__','.git'))
 for pat in ('*.py','*.md','learn.jsonl','supp.jsonl','fit-frozen.json','*.bench.jsonl'):
  for p in dev.glob(pat):shutil.copy2(p,d/p.name)
 shutil.copytree(dev/'trial1',d/'trial1')
 sf=dest/'work/sf-audit/stockfish';sf.mkdir(parents=True)
 for e in (old/'work/sf-audit/stockfish').glob('*.exe'):shutil.copy2(e,sf/e.name)
 (dest/'outputs/Finals').mkdir(parents=True)
 for f in ('outputs/Chessbot-handover.zip','outputs/Finals/pilot-practice.zip'):
  if (old/f).exists():shutil.copy2(old/f,dest/f)
 for f in ('audit.py','dashboard.py'):(d/f).touch()
 print('Clean series directory',d)
 print('Use the same Python environment. Launch run200.py first. Once first200/schedule.json exists launch ladder.py.')
if __name__=='__main__':fresh(Path(sys.argv[1]))
