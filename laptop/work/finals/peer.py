"""Paired peer match between two fixed builds on start layouts no other test or training data uses.
Usage: python -u peer.py [--a BUILD] [--b BUILD] [--report]. Defaults: calibrated vs pilot. Pause with an empty HOLD in the output folder.
Starts exclude the 480 ladder layouts, all run200 layouts, trial and bench layouts, and every layout in learn/supp.
The unused remainder (168 layouts) is kept for one later confirmation run."""
from match8 import kit,match,sha,Path,sys,json,random,ThreadPoolExecutor,as_completed
import os,time
root=Path(__file__).resolve().parent
A,B='calibrated','pilot'
if '--a' in sys.argv:A=sys.argv[sys.argv.index('--a')+1]
if '--b' in sys.argv:B=sys.argv[sys.argv.index('--b')+1]
assert A.isidentifier() and B.isidentifier() and A!=B
out=root/('peer-'+A);log=out/'games.jsonl'
def read():return [json.loads(l) for l in log.read_text().splitlines() if l.endswith('}')] if log.exists() else []
def free_layouts():
 used={json.loads(l)[0] for f in ('learn.jsonl','supp.jsonl') for l in (root/f).read_text().splitlines()}
 used|=set(json.loads((root/'ladder-pilot/protocol.json').read_text())['starts'])
 used|={j['position'] for j in json.loads((root/'first200/schedule.json').read_text())['jobs']}
 used|=set(json.loads((root/'trial1/protocol.json').read_text())['starts'])|{217,790,144,919,601,472}
 return sorted(set(range(960))-used)
def protocol():
 free=free_layouts();assert len(free)==288,len(free)
 rng=random.Random(260215);rng.shuffle(free)
 files={n:root/(n+'.py') for n in (A,B)}
 return dict(a=A,b=B,hashes={n:sha(p) for n,p in files.items()},referee=sha(kit/'core/referee.py'),rules=sha(kit/'core/variants.py'),runner=sha(kit/'tools/match.py'),
  starts=free[:120],confirmation_reserve=sorted(free[120:]),seed=260215,clock=1.,variant='standard',max_plies=200)
def summary():
 g=read();proto=json.loads((out/'protocol.json').read_text())
 s=[x['a_score'] for x in g]
 print(f"{A} vs {B}: {len(g)} of {2*len(proto['starts'])} games, W/D/L {s.count(1)}/{s.count(.5)}/{s.count(0)}, score {sum(s)}/{len(s)} = {sum(s)/max(1,len(s)):.1%}")
 print('flags',sum(bool(x['error']) for x in g),'reasons',{r:sum(x['reason']==r for x in g) for r in sorted({x['reason'] for x in g})})
 for side,n in (('a',A),('b',B)):
  t=sorted(x[side+'_max_think'] for x in g)
  if t:print(n,'median game max',round(t[len(t)//2],3),'slowest',round(t[-1],3))
 by={}
 for x in g:by.setdefault(x['position'],[]).append(x['a_score'])
 pairs=[sum(v)/2 for v in by.values() if len(v)==2]
 if len(pairs)>=5:
  rng=random.Random(1);m=sum(pairs)/len(pairs)
  boot=sorted(sum(rng.choice(pairs) for _ in pairs)/len(pairs) for _ in range(4000))
  print(f"{A} minus 50% over {len(pairs)} complete mirrored starts: {100*(m-.5):+.1f} points, 95% interval {100*(boot[100]-.5):+.1f} to {100*(boot[3899]-.5):+.1f}")
def main():
 out.mkdir(exist_ok=True)
 meta=protocol();pin=out/'protocol.json'
 if pin.exists():assert json.loads(pin.read_text())==meta,'Builds, rules or layouts changed: use a new output folder'
 else:pin.write_text(json.dumps(meta,indent=1))
 done={x['game'] for x in read()}
 jobs=[dict(game=2*i+k+1,position=p,a_white=k==0,a=A,b=B,a_path=str(root/(A+'.py')),b_path=str(root/(B+'.py')),time=1.,variant='standard',max_plies=200,seed=meta['seed']) for i,p in enumerate(meta['starts']) for k in (0,1)]
 def worker(j):
  if (out/'HOLD').exists():return None
  for n in (A,B):assert sha(root/(n+'.py'))==meta['hashes'][n]
  assert sha(kit/'core/variants.py')==meta['rules'] and sha(kit/'core/referee.py')==meta['referee']
  return match.play_one(j)
 workers=int(os.environ.get('PEER_WORKERS','1'));assert 1<=workers<=16
 print('workers',workers,'pending',sum(j['game'] not in done for j in jobs),time.strftime('%T'),flush=True)
 with ThreadPoolExecutor(workers) as pool,log.open('a') as f:
  for fut in as_completed([pool.submit(worker,j) for j in jobs if j['game'] not in done]):
   r=fut.result()
   if r is None:continue
   print(json.dumps(r),file=f,flush=True)
   print('done',r['game'],r['position'],r['a_score'],r['reason'],r['error'],flush=True)
   if r['plies']==0 and r['error']:(out/'HOLD').touch()
 g=sorted(read(),key=lambda x:x['game'])
 (out/'games.pgn').write_text('\n\n'.join(x['pgn'] for x in g))
 summary()
if __name__=='__main__':
 summary() if '--report' in sys.argv else main()
