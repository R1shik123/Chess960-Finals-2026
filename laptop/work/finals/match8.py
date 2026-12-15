"""Play paired Chess960 sets through the league referee. Supply a name registered by the kit."""
from bench import kit,variants,Path,sys,json
from concurrent.futures import ThreadPoolExecutor,as_completed
import argparse,hashlib,random
sys.path.insert(0,str(kit/'tools'))
import match
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def play():
 p=argparse.ArgumentParser()
 p.add_argument('variant',choices=variants.available())
 p.add_argument('--a',default='pilot.py');p.add_argument('--b',default='time10.py')
 p.add_argument('--sets',type=int,default=1);p.add_argument('--seed',type=int,default=571113)
 p.add_argument('--workers',type=int,default=3);p.add_argument('--clock',type=float,default=1.)
 p.add_argument('--out',required=True)
 a=p.parse_args()
 out=Path(a.out);out.mkdir(exist_ok=True)
 assert 0<a.sets<=240 and a.workers in (1,2,3,4)
 starts=random.Random(a.seed).sample(range(960),a.sets*4)
 cfg=dict(variant=a.variant,clock=a.clock,seed=a.seed,starts=starts,kit=sha(kit/'core/variants.py'),a=sha(a.a),b=sha(a.b))
 pin=out/'protocol.json'
 if pin.exists() and json.loads(pin.read_text())!=cfg:raise ValueError('Use another output directory when changing builds or rules')
 pin.write_text(json.dumps(cfg,indent=2))
 log=out/'games.jsonl'
 done={json.loads(l)['game'] for l in log.read_text().splitlines()} if log.exists() else set()
 def worker(i):
  for k in ('a','b'):assert sha(getattr(a,k))==cfg[k]
  assert sha(kit/'core/variants.py')==cfg['kit']
  job=dict(game=i+1,position=starts[i//2],a_white=i%2==0,a=Path(a.a).stem,b=Path(a.b).stem,a_path=str(Path(a.a).resolve()),b_path=str(Path(a.b).resolve()),time=a.clock,variant=a.variant,max_plies=200,seed=a.seed)
  return match.play_one(job)
 with ThreadPoolExecutor(a.workers) as pool,log.open('a') as f:
  for future in as_completed([pool.submit(worker,i) for i in range(a.sets*8) if i+1 not in done]):
   g=future.result();print(json.dumps(g),file=f,flush=True)
   print(g['game'],g['a_white'],g['a_score'],g['reason'],g['plies'],g['error'],flush=True)
 games=sorted(map(json.loads,log.read_text().splitlines()),key=lambda g:g['game'])
 (out/'games.pgn').write_text('\n\n'.join(g['pgn'] for g in games))
 scores=[g['a_score'] for g in games];print('WDL',*[scores.count(s) for s in (1,.5,0)],'points',sum(scores),'/',len(games))
if __name__=='__main__':play()
