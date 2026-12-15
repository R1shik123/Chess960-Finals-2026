from replay import *
import statistics,random,os
from train import data
names=['pilot','calibrated','anchor_ep','protect','history']
def panel():
 # Start-grouped validation from historical games. No rung or control layouts.
 rng=random.Random(260012)
 buckets={}
 for i,b,v in data():
  if i%5!=2 or abs(v)>300 or len(b.move_stack) or b.legal_moves.count()<4:continue
  buckets.setdefault(i,[]).append(b.shredder_fen())
 rows=[]
 for i,ls in sorted(buckets.items()):
  rng.shuffle(ls)
  for fen in ls[:4]:rows.append([i,fen])
 rng.shuffle(rows)
 return rows
def summary():
 rows=records('screen.jsonl')
 for name in names:
  z=[r['runs'][name] for r in rows]
  if not z:continue
  d=[v['cp']-r['runs']['pilot']['cp'] for v,r in zip(z,rows)]
  print(name,len(z),'changed',sum(v['move']!=r['runs']['pilot']['move'] for v,r in zip(z,rows)),'better/worse',sum(n>0 for n in d),sum(n<0 for n in d),'mean capped delta',round(statistics.mean(d),1),'mean depth',round(statistics.mean(v['depth'] or 0 for v in z),2),flush=True)
def main():
 import hashlib
 pin=Path('screen-set.json')
 meta=dict(nodes=15000,judge=48000,hashes={n:hashlib.sha256(Path(n+'.py').read_bytes()).hexdigest() for n in names})
 if pin.exists():
  cfg=json.loads(pin.read_text());assert cfg['settings']==meta
 else:
  cfg=dict(settings=meta,rows=panel());pin.write_text(json.dumps(cfg,indent=1))
 seen={r['fen'] for r in records('screen.jsonl')}
 with chess.engine.SimpleEngine.popen_uci(str(next(Path('../sf-audit/stockfish').resolve().glob('*.exe')))) as e,open('screen.jsonl','a') as f:
  e.configure({'Threads':1,'Hash':16})
  for pos,fen in cfg['rows']:
   if Path('SCREEN-HOLD').exists():break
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
