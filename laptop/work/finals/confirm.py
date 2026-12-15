"""One-shot confirmation: calconv vs time10 (the submitted baseline) on the 168 reserved layouts that no
training data, ladder, run200, trial run or screening match has used. Both colors per layout, 336 games.
Decision rule, fixed before any game: recommend calconv over time10 only if the paired 95% interval
(resampling layouts) lies entirely above 0. Otherwise keep time10. Flags count as losses for the flagged bot.
Usage: python -u confirm.py | --report. CONFIRM_WORKERS sets concurrency. Pause with an empty HOLD in the folder."""
import os,time,json,random
from pathlib import Path
import peer
from peer import kit,match,sha,sys,ThreadPoolExecutor,as_completed
A,B='calconv','time10'
root=peer.root;out=root/'confirm-calconv';log=out/'games.jsonl'
RULE='Recommend calconv only if the paired 95% interval over layouts lies entirely above 0. Otherwise keep time10.'
def read():return [json.loads(l) for l in log.read_text().splitlines() if l.endswith('}')] if log.exists() else []
def protocol():
 starts=json.loads((root/'peer-calibrated/protocol.json').read_text())['confirmation_reserve']
 assert len(starts)==168
 used=set()
 for d in root.glob('peer-*/protocol.json'):used|=set(json.loads(d.read_text())['starts'])
 assert not used&set(starts),'reserved layouts were used by a screening match'
 return dict(a=A,b=B,hashes={n:sha(root/(n+'.py')) for n in (A,B)},referee=sha(kit/'core/referee.py'),rules=sha(kit/'core/variants.py'),runner=sha(kit/'tools/match.py'),
  starts=starts,seed=151227,clock=1.,variant='standard',max_plies=200,rule=RULE)
def summary():
 g=read();n=2*len(json.loads((out/'protocol.json').read_text())['starts'])
 s=[x['a_score'] for x in g]
 print(f"{A} vs {B}: {len(g)} of {n} games, W/D/L {s.count(1)}/{s.count(.5)}/{s.count(0)}, score {sum(s)}/{len(s)} = {sum(s)/max(1,len(s)):.1%}")
 print('flags',sum(bool(x['error']) for x in g),'reasons',{r:sum(x['reason']==r for x in g) for r in sorted({x['reason'] for x in g})})
 for side,name in (('a',A),('b',B)):
  t=sorted(x[side+'_max_think'] for x in g)
  if t:print(name,'median game max',round(t[len(t)//2],3),'slowest',round(t[-1],3))
 by={}
 for x in g:by.setdefault(x['position'],[]).append(x['a_score'])
 pairs=[sum(v)/2 for v in by.values() if len(v)==2]
 if len(pairs)>=5:
  rng=random.Random(1);m=sum(pairs)/len(pairs)
  boot=sorted(sum(rng.choice(pairs) for _ in pairs)/len(pairs) for _ in range(4000))
  lo,hi=100*(boot[100]-.5),100*(boot[3899]-.5)
  print(f"{A} minus 50% over {len(pairs)} complete layouts: {100*(m-.5):+.1f} points, 95% interval {lo:+.1f} to {hi:+.1f}")
  if len(g)==n:print('DECISION:','recommend calconv' if lo>0 else 'keep time10','|',RULE)
def main():
 out.mkdir(exist_ok=True);meta=protocol();pin=out/'protocol.json'
 if pin.exists():assert json.loads(pin.read_text())==meta,'builds, rules or layouts changed'
 else:pin.write_text(json.dumps(meta,indent=1))
 done={x['game'] for x in read()}
 jobs=[dict(game=2*i+k+1,position=p,a_white=k==0,a=A,b=B,a_path=str(root/(A+'.py')),b_path=str(root/(B+'.py')),time=1.,variant='standard',max_plies=200,seed=meta['seed']) for i,p in enumerate(meta['starts']) for k in (0,1)]
 def worker(j):
  if (out/'HOLD').exists():return None
  for n in (A,B):assert sha(root/(n+'.py'))==meta['hashes'][n]
  assert sha(kit/'core/variants.py')==meta['rules'] and sha(kit/'core/referee.py')==meta['referee']
  return match.play_one(j)
 workers=int(os.environ.get('CONFIRM_WORKERS','1'));assert 1<=workers<=16
 print('workers',workers,'pending',sum(j['game'] not in done for j in jobs),time.strftime('%T'),flush=True)
 with ThreadPoolExecutor(workers) as pool,log.open('a') as f:
  for fut in as_completed([pool.submit(worker,j) for j in jobs if j['game'] not in done]):
   r=fut.result()
   if r is None:continue
   print(json.dumps(r),file=f,flush=True)
   print('done',r['game'],r['position'],r['a_score'],r['reason'],r['error'],flush=True)
   if r['plies']==0 and r['error']:(out/'HOLD').touch()
 g=sorted(read(),key=lambda x:x['game']);(out/'games.pgn').write_text('\n\n'.join(x['pgn'] for x in g))
 summary()
if __name__=='__main__':
 summary() if '--report' in sys.argv else main()
