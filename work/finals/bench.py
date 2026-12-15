import sys,random,time,json,importlib,chess
from pathlib import Path
kit=Path('../YSL-TWIZZY-IITB-CHESSBOT-EDITION').resolve()
sys.path.insert(0,str(kit))
from core import variants
def panel(variant):
 cls=variants.find(variant);rng=random.Random(86423)
 for num,ply in [(217,0),(790,10),(144,18),(919,26),(601,34),(472,55)]:
  b=cls.from_chess960_pos(num)
  for _ in range(ply):
   if b.is_game_over():break
   b.push(rng.choice(list(b.legal_moves)))
  if not b.is_game_over():yield b
def test(m,b):
 before=(b.fen(),len(b.move_stack))
 start=time.perf_counter();mv=m.get_move(b,1.0);secs=time.perf_counter()-start
 assert before==(b.fen(),len(b.move_stack)) and mv in b.legal_moves
 return dict(fen=b.shredder_fen(),mv=mv.uci(),seconds=secs,n=m.LAST_INFO.get('nodes',0),d=m.LAST_INFO.get('depth',0),error=m.LAST_INFO.get('error'),fallback=m.LAST_INFO.get('fast_fallback'))
if __name__=='__main__':
 for name in sys.argv[1:]:
  m=importlib.import_module(name)
  with open(name+'.bench.jsonl','w') as f:
   for v in variants.available():
    for i,b in enumerate(panel(v)):
     if i>=2 and v not in ['standard','example-nocastling']:break
     try:r=test(m,b)
     except Exception as e:r=dict(error=repr(e))
     print(json.dumps(dict(variant=v,**r)),file=f,flush=True)
     print(name,v,i,r.get('n'),r.get('d'),round(r.get('seconds',0),3),r.get('error'),flush=True)
