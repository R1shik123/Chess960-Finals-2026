"""Snapshot only fully flushed records. Keep the old archive intact."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED
import json,os,hashlib,datetime,tempfile
root=Path(__file__).resolve().parents[2]
kit=root/'work/YSL-TWIZZY-IITB-CHESSBOT-EDITION'
dev=root/'work/finals'
dest=root/'outputs/Finals';dest.mkdir(exist_ok=True,parents=True)
def main():
 out=dest/'Finals-handover.zip'
 files=[f for f in dev.rglob('*') if f.is_file() and '__pycache__' not in f.parts and f.suffix in {'.log','.err','.jsonl','.json','.py','.md','.pgn'} and f.name not in ('train.err','train.log','transfer.py')]
 for folder in ['core','house_bots','practice']:
  files.extend((kit/folder).rglob('*.py'))
 files.extend(kit/p for p in ('README.md','validate.py','play_local.py','make_submission.py','problem_statement.pdf','requirements.txt','tools/_common.py','tools/match.py'))
 files.extend([dest/'pilot-practice.zip',root/'outputs/Chessbot-handover.zip'])
 for name in ('START-HERE.md','PROMPT.md','RESEARCH.md'):
  (dest/name).write_bytes((dev/name).read_bytes())
 with tempfile.NamedTemporaryFile(dir=dest,delete=False) as tf:tmp=Path(tf.name)
 manifest={}
 try:
  with ZipFile(tmp,'w',ZIP_DEFLATED,compresslevel=3) as z:
   def add(name,b):
    z.writestr(name,b,compress_type=ZIP_STORED if name.endswith('.zip') else ZIP_DEFLATED)
    manifest[name]=hashlib.sha256(b).hexdigest()
   for name in ['START-HERE.md','PROMPT.md','RESEARCH.md','progress.md']:
    add(name,(dest/name).read_bytes())
   for f in files:
    b=f.read_bytes()
    if f.suffix=='.jsonl':
     if b and not b.endswith(b'\n'):b=b[:b.rfind(b'\n')+1]
     for line in b.splitlines():json.loads(line)
    if f.name.endswith('.err') and not b:continue
    add(f.relative_to(root).as_posix(),b)
   z.writestr('work/sf-audit/stockfish/','')
   z.writestr('SHA256.json',json.dumps(manifest,indent=1))
  with ZipFile(tmp) as z:
   assert z.testzip() is None
   for name in ('work/finals/pilot.py','work/finals/time10.py'):
    assert hashlib.sha256(z.read(name)).hexdigest()==json.loads(z.read('work/finals/first200/schedule.json'))['hashes'][Path(name).stem]
  os.replace(tmp,out)
  print(datetime.datetime.now(),out.name,len(manifest),out.stat().st_size)
 finally:tmp.unlink(missing_ok=True)
if __name__=='__main__':main()


