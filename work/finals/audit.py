"""Offline Stockfish annotation. Never import into a bot."""
from pathlib import Path
import json,chess,chess.engine,chess.pgn,io,sys,time
def records(p):
 p=Path(p)
 return [json.loads(l) for l in p.read_text().splitlines() if l.endswith('}')] if p.exists() else []
def audit(e,r):
 g=chess.pgn.read_game(io.StringIO(r['pgn']));b=g.board()
 assert not g.errors and b.chess960 and b.chess960_pos()==r['position']
 labels=[];pool={};swings=[]
 def judge(b,n,move=None):
  a=e.analyse(b,chess.engine.Limit(nodes=n),root_moves=[move] if move else None,game=object())
  return a['score'].pov(b.turn).score(mate_score=10000),a['pv']
 for i,m in enumerate(g.mainline_moves()):
  name=r['a'] if b.turn==r['a_white'] else r['b']
  if not name.startswith('sf') and b.legal_moves.count()>1:
   v,pv=judge(b,5000)
   if i>4 and abs(v)<550 and not b.is_check() and not b.is_capture(m) and not m.promotion and not b.is_capture(pv[0]) and not pv[0].promotion and i%5==r['position']%5:
    labels.append([r['position'],b.shredder_fen(),v if b.turn else -v])
   if m!=pv[0] and -320<=v<=550:
    w,_=judge(b,5000,m)
    if v-w>50:pool.setdefault(name,[]).append((v-w,i,b.copy(),m))
  b.push(m)
 for name,cases in pool.items():
  for _,i,b,m in sorted(cases,reverse=True)[:3]:
   v,pv=judge(b,65000)
   if pv[0]==m:continue
   w,reply=judge(b,65000,m)
   loss=min(600,v)-max(-600,w)
   if loss<60 or v < -300:continue
   best=pv[0]
   swings.append(dict(bot=name,ply=i+1,fen=b.shredder_fen(),move=m.uci(),better=best.uci(),before=v,after=w,regret=loss,check=b.is_check(),best_capture=b.is_capture(best),best_check=b.gives_check(best),best_castle=b.is_castling(best),reply=b.variation_san(reply[:6]),line=b.variation_san(pv[:6])))
 return dict(labels=labels,swings=swings)
def once():
 seen={r['key'] for r in records('audit.jsonl')}
 jobs=[]
 for folder in ('first200','ladder-pilot'):
  for r in records(folder+'/games.jsonl'):
   key=folder+'-'+str(r['game'])
   if key not in seen:jobs.append((key,r))
 if not jobs:return
 with chess.engine.SimpleEngine.popen_uci(str(next(Path('../sf-audit/stockfish').resolve().glob('*.exe')))) as e,open('audit.jsonl','a') as log:
  e.configure({'Threads':1,'Hash':16})
  for k,r in jobs:
   if Path('AUDIT-HOLD').exists():return
   result=dict(key=k,position=r['position'],opponent=r['b'],error=r['error'])
   if not r['error']:result.update(audit(e,r))
   print(json.dumps(result),file=log,flush=True)
   print(k,'swings',len(result.get('swings',[])),'flags',bool(r['error']),flush=True)
if __name__=='__main__':
 job_start=time.monotonic()
 while not Path('AUDIT-HOLD').exists():
  once()
  if '--loop' not in sys.argv or time.monotonic()-job_start>24*3600:break
  time.sleep(45)
