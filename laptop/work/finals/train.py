"""Offline classical calibration. Never upgrades the match bot automatically."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np, chess, json, hashlib
from pathlib import Path
from audit import records
import pilot as p
keys=['MOB_MG[N]','MOB_MG[B]','MOB_MG[R]','MOB_MG[Q]','UNDEVELOPED_MG','SHELTER_PAWN_MG','SHELTER_OPEN_MG','TEMPO','HANGING','THREAT_MINOR','THREAT_MAJOR']
base=np.array([p.W[k] if k in p.W else getattr(p,k) for k in keys])
scale=np.array([2,2,2,2,6,4,6,6,10,10,10])
def set_params(vals):
 for k,v in zip(keys,vals):
  if k in p.W:p.W[k]=int(v)
  else:setattr(p,k,int(v))
 p._build_eval_tables()
def data():
 ladder=set(json.loads(Path('ladder-pilot/protocol.json').read_text())['starts'])
 control={g['position'] for g in json.loads(Path('first200/schedule.json').read_text())['jobs'] if g['group']=='control'}
 reserved=ladder|control|{217,790,144,919,601,472}|set(json.loads(Path('trial1/protocol.json').read_text())['starts'])
 rows=[json.loads(s) for f in ('learn.jsonl','supp.jsonl') for s in Path(f).read_text().splitlines()]
 for r in records('audit.jsonl'):
  if r['key'].startswith('first200-'):rows.extend(r.get('labels',[]))
 seen=set()
 for idx,fen,v in rows:
  prefix=' '.join(fen.split()[:4])
  if idx in reserved or prefix in seen:continue
  b=chess.Board(fen,chess960=True)
  if not b.is_valid() or b.is_check():continue
  seen.add(prefix)
  yield idx,b,v
def run():
 p._use_r2(1.)
 rows=list(data())
 idx=np.array([x for x,b,v in rows])
 train=idx%5!=2
 assert len(set(idx[train]))>=20 and len(set(idx[~train]))>=5
 y=np.array([v for _,b,v in rows])
 def evaluate(vals):
  set_params(vals)
  return np.array([p.evaluate(b)*(1 if b.turn else -1) for i,b,v in rows])
 z=evaluate(base)
 x=np.column_stack([evaluate(base+delta)-z for delta in np.diag(scale)])
 changes=(x!=0).sum(axis=0)
 assert all(changes>0),dict(zip(keys,changes))
 weights=np.array([1/np.count_nonzero(idx==i) for i in idx])
 # Prior around deployed weights, Huber-style pseudo loss on White cp.
 def score(pred,mask):
  d=(pred-y)[mask]
  return np.average(np.hypot(d,75)-75,weights=weights[mask])
 def loss(theta):
  return score(z+x@theta,train)+.06*(theta@theta)
 rng=np.random.default_rng(1512026)
 q=np.zeros(len(keys));trail=[]
 for step in range(400):
  direction=rng.choice([-1.,1.],len(keys))
  c=.3/(step+1)**.101
  gradient=(loss(q+c*direction)-loss(q-c*direction))/(2*c)*direction
  q=np.clip(q-.19/(step+12)**.602*gradient,-1,1)
  if step>=300:trail.append(q.copy())
 target=base+np.rint(np.mean(trail,axis=0)*scale).astype(int)
 pred=evaluate(target)
 set_params(base)
 def metric(mask):
  return dict(rows=int(mask.sum()),starts=len(set(idx[mask])),baseline=float(score(z,mask)),proposal=float(score(pred,mask)),mae=[float(np.average(abs((v-y)[mask]),weights=weights[mask])) for v in (z,pred)])
 res=dict(build=hashlib.sha256(Path('pilot.py').read_bytes()).hexdigest(),train=metric(train),validation=metric(~train),features={k:[int(a),int(b),int(n)] for k,a,b,n in zip(keys,base,target,changes)},excluded_layouts='ladder, paired SF controls, example trial, bench')
 out=Path('fit.json')
 tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(res,indent=2));tmp.replace(out)
 print(res,flush=True)
if __name__=='__main__':run()

