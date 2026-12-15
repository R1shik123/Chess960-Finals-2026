"""Offline one-second replays on full game histories. No time credit from the referee grace."""
from audit import *
import importlib,statistics,random
def main():
 pin=Path('timing-set.json')
 if not pin.exists():
  cases=[]
  for r in sorted(records('first200/games.jsonl'),key=lambda r:r['game']):
   if r['error'] or r['group']!='duel':continue
   for ply in (5,22,45,75):
    if ply<r['plies']:cases.append((r['game'],ply))
  random.Random(4600).shuffle(cases)
  pin.write_text(json.dumps(cases[:16]))
 jobs=json.loads(pin.read_text())
 seen={(g['game'],g['ply'],g['name']) for g in records('timing.jsonl')}
 with open('timing.jsonl','a') as f:
  for i,(game,ply) in enumerate(jobs):
   r=next(g for g in records('first200/games.jsonl') if g['game']==game)
   g=chess.pgn.read_game(io.StringIO(r['pgn']));b=g.board()
   for k,m in enumerate(g.mainline_moves()):
    if k==ply:break
    b.push(m)
   for name in ['pilot','anchor_ep'][::(-1)**i]:
    if (game,ply,name) in seen:continue
    if Path('RND-HOLD').exists():return
    p=importlib.import_module(name);p.NODE_LIMIT=None
    p.TT[:]=[None]*p.TT_SIZE
    for mat in p.HISTORY:
     for row in mat:row[:]=[0]*64
    t=time.perf_counter();move=p.get_move(b,1.);s=time.perf_counter()-t
    assert move in b.legal_moves and 'error' not in p.LAST_INFO
    print(json.dumps(dict(game=game,ply=ply,name=name,elapsed=s,move=move.uci(),info=p.LAST_INFO)),file=f,flush=True)
 for name in ('pilot','anchor_ep'):
  a=[r for r in records('timing.jsonl') if r['name']==name and r['info'].get('depth')]
  if not a:continue
  t=[r['elapsed'] for r in a]
  print(name,len(a),'median',round(statistics.median(t),4),'max',round(max(t),4),'over1',sum(s>1 for s in t),'mean depth',round(statistics.mean(r['info']['depth'] for r in a),2),'nodes/s',int(sum(r['info']['nodes'] for r in a)/sum(t)))
if __name__=='__main__':main()
