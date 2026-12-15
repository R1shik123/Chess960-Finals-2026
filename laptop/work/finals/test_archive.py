"""Smoke-test the portable pack in a separate directory with the installed interpreter."""
import zipfile,json,hashlib,subprocess,sys,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory(dir='..') as temp:
 root=Path(temp).resolve()
 with zipfile.ZipFile('../../outputs/Finals/Finals-handover.zip') as z:
  checks=json.loads(z.read('SHA256.json'))
  for path,sha in checks.items():
   assert hashlib.sha256(z.read(path)).hexdigest()==sha
   if path!='outputs/Chessbot-handover.zip':z.extract(path,root)
  print('Verified all',len(checks),'file hashes')
 cwd=root/'work/finals'
 for args in [['run200.py','--report'],['dashboard.py','--once'],['screen.py','--report'],['test_finals.py'],['-c',"""from match8 import *
r=match.play_one(dict(game=1,position=518,a_white=True,a='pilot',b='time10',a_path=str(Path('pilot.py').resolve()),b_path=str(Path('time10.py').resolve()),time=.25,variant='standard',max_plies=4,seed=1))
assert not r['error'] and r['plies']==4,r
print('Archive referee smoke test passed')"""]]:
  subprocess.run([sys.executable]+args,cwd=cwd,check=True)
