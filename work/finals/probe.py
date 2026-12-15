"""Compare two forced moves without mistaking PVS bounds for exact root scores."""
from replay import *
import pilot as p
def exact(b,u,depth,ablate):
 m=chess.Move.from_uci(u)
 assert m in b.legal_moves
 p._use_r2(1.)
 p._c_setup(b)
 p.TT[:]=[None]*p.TT_SIZE
 p.STATIC[:]=[0]*len(p.STATIC)
 for t in p.HISTORY:
  for row in t:row[:]=[0]*64
 for k in p.KILLERS:k[:]=[0,0]
 p.PATH[:]=[p.C.key];p.NODES=p._CHK=0;p._CAP=80000;p.HARD=time.perf_counter()+5
 p.C.make(p._c_int(p.C,m))
 for key in ablate:setattr(p,key,False)
 try:
  v=-p._c_negamax(depth-1,-p.INF,p.INF,1,True)
  return [v,p.NODES]
 except p.OutOfTime:return [None,p.NODES]
 finally:
  for key in ablate:setattr(p,key,True)
def main():
 seen={r['id'] for r in records('probe.jsonl')}
 swings=[(r,z) for r in records('audit.jsonl') for z in r.get('swings',[]) if z['bot']=='pilot']
 swings.sort(key=lambda t:('ladder' not in t[0]['key'],-t[1]['regret']))
 with open('probe.jsonl','a') as log:
  for r,z in swings[:10]:
   if Path('RND-HOLD').exists():break
   uid=r['key']+'-'+str(z['ply'])
   if uid in seen:continue
   b=board_at(r,z)
   moves=[z['move'],z['better']]
   row=dict(id=uid,moves=moves)
   for d in (3,5):
    for kind,off in [('normal',()),('safer',('USE_RFP','USE_FUT','USE_NMP','USE_LMR'))]:
     row[kind+str(d)]=[exact(b,u,d,off) for u in moves]
   print(json.dumps(row),file=log,flush=True)
   print(uid,moves,*[str([a[0] for a in row[k]]) for k in ('normal3','safer3','normal5','safer5')],flush=True)
if __name__=='__main__':main()
