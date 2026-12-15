from replay import *
import statistics,random,os
from train import data
names=['pilot','cautious']
def panel():
 # Start-grouped validation from historical games. No rung or control layouts.
 rng=random.Random(36121)
 old={fen for _,fen in json.loads(Path('screen-set.json').read_text())['rows']}
 buckets={}
 for i,b,v in data():
  if b.shredder_fen() in old or i%5!=2 or abs(v)>300 or len(b.move_stack) or b.legal_moves.count()<4:continue
  buckets.setdefault(i,[]).append(b.shredder_fen())
 rows=[]
 for i,ls in sorted(buckets.items()):
  rng.shuffle(ls)
  for fen in ls[:7]:rows.append([i,fen])
 rng.shuffle(rows)
 return rows[:120]
def summary():
 rows=records('caution.jsonl')
 for name in names:
  z=[r['runs'][name] for r in rows]
  if not z:continue
  d=[v['cp']-r['runs']['pilot']['cp'] for v,r in zip(z,rows)]
  print(name,len(z),'changed',sum(v['move']!=r['runs']['pilot']['move'] for v,r in zip(z,rows)),'better/worse',sum(n>0 for n in d),sum(n<0 for n in d),'mean capped delta',round(statistics.mean(d),1),'mean depth',round(statistics.mean(v['depth'] or 0 for v in z),2),flush=True)
def main():
 while len(records('followup.jsonl'))<len(json.loads(Path('followup-set.json').read_text())['rows']):
  if Path('CAUTION-HOLD').exists() or Path('FOLLOWUP-HOLD').exists():return
  time.sleep(30)
 import hashlib
 pin=Path('caution-set.json')
 meta=dict(nodes=36000,judge=90000,hashes={n:hashlib.sha256(Path(n+'.py').read_bytes()).hexdigest() for n in names})
 if pin.exists():
  cfg=json.loads(pin.read_text());assert cfg['settings']==meta
 else:
  cfg=dict(settings=meta,rows=json.loads(Path('followup-set.json').read_text())['rows']);pin.write_text(json.dumps(cfg,indent=1))
 seen={r['fen'] for r in records('caution.jsonl')}
 with chess.engine.SimpleEngine.popen_uci(str(next(Path('../sf-audit/stockfish').resolve().glob('*.exe')))) as e,open('caution.jsonl','a') as f:
  e.configure({'Threads':1,'Hash':16})
  for pos,fen in cfg['rows']:
   if Path('CAUTION-HOLD').exists():break
   while Path('replay-cycle.log').exists() and time.time()-Path('replay-cycle.log').stat().st_mtime<15:
    if Path('CAUTION-HOLD').exists():return
    time.sleep(5)
   if fen in seen:continue
   b=chess.Board(fen,chess960=True)
   runs={name:solve(importlib.import_module(name),b,meta['nodes']) for name in names}
   moves=set(r['move'] for r in runs.values());scores={}
   for m in sorted(moves):
    if len(moves)==1:scores[m]=None;continue
    a=e.analyse(b,chess.engine.Limit(nodes=meta['judge']),root_moves=[chess.Move.from_uci(m)],game=object())
    scores[m]=a['score'].pov(b.turn).score(mate_score=10000)
   for run in runs.values():
    score=scores[run['move']]
    run['cp']=max(-400,min(400,score)) if score is not None else 0
   print(json.dumps(dict(pos=pos,fen=fen,runs=runs,scores=scores)),file=f,flush=True)
   seen.add(fen)
   if len(seen)%10==0:summary()
 summary()
if __name__=='__main__':
 if '--report' in sys.argv:summary()
 else:main()
