"""Offline search ablations with complete game history, empty tables and equal node caps."""
from audit import *
import importlib
def board_at(r,z):
 data=next(g for g in records(r['key'].rsplit('-',1)[0]+'/games.jsonl') if g['game']==int(r['key'].rsplit('-',1)[1]))
 g=chess.pgn.read_game(io.StringIO(data['pgn']));b=g.board()
 for i,m in enumerate(g.mainline_moves()):
  if i+1==z['ply']:break
  b.push(m)
 assert b.shredder_fen()==z['fen']
 return b
def solve(p,b,cap):
 p._use_r2(1.);p.NODE_LIMIT=cap;p.POLICY_CLOCK=1.
 p.TT[:]=[None]*p.TT_SIZE;p.STATIC[:]=[0]*len(p.STATIC)
 for table in p.HISTORY:
  for row in table:row[:]=[0]*64
 p.LAST_INFO.clear()
 t=time.perf_counter();m=p.get_move(b,15.)
 assert m in b.legal_moves and 'fast_fallback' not in p.LAST_INFO and 'error' not in p.LAST_INFO
 return dict(move=m.uci(),depth=p.LAST_INFO.get('depth'),nodes=p.NODES,elapsed=round(time.perf_counter()-t,4))
def main():
 variants=[('pilot',36000,()),('pilot',36000,('USE_LMR',)),('pilot',36000,('USE_FUT','USE_RFP','USE_NMP')),('pilot',80000,()),('calibrated',36000,()),('anchor',36000,())]
 seen={r['id'] for r in records('replay.jsonl')}
 with open('replay.jsonl','a') as f:
  for r in sorted(records('audit.jsonl'),key=lambda r:('ladder' not in r['key'],r['key'])):
   for z in r.get('swings',[]):
    if Path('RND-HOLD').exists():return
    uid=r['key']+'-'+str(z['ply'])
    if z['bot']!='pilot' or uid in seen:continue
    b=board_at(r,z)
    trials=[]
    for name,cap,off in variants:
     p=importlib.import_module(name)
     for k in off:setattr(p,k,False)
     run=solve(p,b,cap)
     for k in off:setattr(p,k,True)
     trials.append(dict(name=name,cap=cap,off=off,**run))
    print(json.dumps(dict(id=uid,position=r['position'],played=z['move'],target=z['better'],trials=trials)),file=f,flush=True)
    print(uid,z['move'],z['better'],[x['move'] for x in trials],flush=True)
if __name__=='__main__':main()

