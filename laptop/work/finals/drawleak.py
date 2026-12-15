"""Offline diagnostic: were drawn games actually won positions our bot failed to convert?
For every drawn laptop game, Stockfish scores the position at ply 120, ply 160 and the final position
from each non-engine bot's side. Never import into a bot. Writes drawleak.jsonl and prints a summary."""
import json,io,sys,chess,chess.pgn,chess.engine
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
SF=str(next(Path('../sf-audit/stockfish').resolve().glob('*.exe')))
NODES=400000
def games():
 for f in ('first200/games.jsonl','peer-calibrated/games.jsonl','ladder-pilot/games.jsonl'):
  for l in Path(f).read_text().splitlines():
   if l.endswith('}'):
    g=json.loads(l)
    if g['a_score']==.5 and not g['error']:yield f.split('/')[0],g
def judge(item):
 suite,g=item
 game=chess.pgn.read_game(io.StringIO(g['pgn']));b=game.board();moves=list(game.mainline_moves())
 out=dict(suite=suite,game=g['game'],reason=g['reason'],plies=len(moves),a=g['a'],b=g['b'],a_white=g['a_white'],evals={})
 with chess.engine.SimpleEngine.popen_uci(SF) as e:
  e.configure({'Threads':1,'Hash':32})
  for i,m in enumerate(moves+[None]):
   if i in (120,160) or m is None:
    if not b.is_game_over(claim_draw=False) or m is not None:
     s=e.analyse(b,chess.engine.Limit(nodes=NODES),game=object())['score'].white().score(mate_score=10000)
    else:s=0
    out['evals'][str(i)]=s
   if m is not None:b.push(m)
  w=b.occupied_co[chess.WHITE];k=b.occupied_co[chess.BLACK]
  val={1:1,2:3,3:3,4:5,5:9,6:0}
  out['material']=sum(val[p.piece_type]*(1 if p.color else -1) for p in b.piece_map().values())
  out['final_fen']=b.fen()
 return out
def summary(rows):
 for side in ('pilot','calibrated','time10'):
  for reason in sorted({r['reason'] for r in rows}):
   z=[(r,1 if (r['a']==side)==r['a_white'] else -1) for r in rows if side in (r['a'],r['b']) and r['reason']==reason and not (r['a'].startswith('sf') and r['a']==side)]
   if not z:continue
   win=[r for r,sgn in z if sgn*r['evals'][max(r['evals'],key=int)]>=300 or sgn*r['evals'].get('160',0)>=300]
   lose=[r for r,sgn in z if sgn*r['evals'][max(r['evals'],key=int)]<=-300]
   print(f"{side:10s} {reason:22s} drawn {len(z):3d}  stood >=+3 at 160 or end {len(win):3d}  stood <=-3 at end {len(lose):3d}")
if __name__=='__main__':
 path=Path('drawleak.jsonl')
 if '--report' not in sys.argv:
  items=list(games())
  print('drawn games',len(items),flush=True)
  with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv)>1 else 4) as pool,path.open('w') as f:
   for r in pool.map(judge,items):print(json.dumps(r),file=f,flush=True)
 summary([json.loads(l) for l in path.read_text().splitlines()])
