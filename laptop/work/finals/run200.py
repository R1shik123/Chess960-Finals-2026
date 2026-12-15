from match8 import *
import os,time,chess.engine,collections,statistics
root=Path(__file__).resolve().parent
out=root/'first200';out.mkdir(exist_ok=True)
log=out/'games.jsonl'
def read(p):return [json.loads(l) for l in p.read_text().splitlines() if l.endswith('}')] if p.exists() else []
def summary():
 data=read(log)
 print(len(data),'of 200, errors',sum(bool(g['error']) for g in data))
 for t in ['duel','control']:
  for n in (['pilot'] if t=='duel' else ['time10','pilot']):
   a=[g['a_score'] for g in data if g['group']==t and g['a']==n]
   if a:print(t,n,len(a),[a.count(k) for k in (1,.5,0)],sum(a),flush=True)
def launch():
 sf=next((root.parent/'sf-audit/stockfish').glob('*.exe'))
 os.environ['STOCKFISH_PATH']=str(sf)
 with chess.engine.SimpleEngine.popen_uci(str(sf)) as e:
  print(e.id['name'],flush=True);assert e.options['UCI_Elo'].min<=2300<=2600<=e.options['UCI_Elo'].max
 paths={n:root/(n+'.py') for n in ('time10','pilot')}
 for elo in (2300,2500,2600):
  n='sf'+str(elo);paths[n]=root/(n+'.py')
  source='''import sys,chess.engine
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'YSL-TWIZZY-IITB-CHESSBOT-EDITION/practice'))
from _stockfish import StockfishBot
sf=StockfishBot(elo=ELO)
def get_move(board,time_limit):
 return sf.engine.play(board,chess.engine.Limit(time=time_limit)).move
'''.replace('ELO',str(elo))
  if not paths[n].exists():paths[n].write_text(source)
  assert paths[n].read_text()==source
 seed=151201;blocked=set(random.Random(571113).sample(range(960),4))|{217,790,144,919,601,472}
 positions=random.Random(seed).sample(sorted(set(range(960))-blocked),75)
 jobs=[]
 def add(kind,p,w,a,b):
  jobs.append(dict(game=len(jobs)+1,position=p,a_white=w,a=a,b=b,time=1.,variant='standard',max_plies=200,seed=seed,group=kind))
 for i in range(25):
  sfname=('sf2500','sf2300','sf2600')[i%3]
  for j in range(2):
   for w in [True,False]:add('duel',positions[2*i+j],w,'pilot','time10')
   for n in ['pilot','time10'][::(-1)**(i+j)]:add('control',positions[50+i],j==0,n,sfname)
 assert len(jobs)==200
 pin=out/'schedule.json';meta=dict(hashes={k:sha(v) for k,v in paths.items()},referee=sha(kit/'core/referee.py'),rules=sha(kit/'core/variants.py'),sf=sha(sf),jobs=jobs)
 if pin.exists():assert json.loads(pin.read_text())==meta
 else:pin.write_text(json.dumps(meta,indent=1))
 done={g['game'] for g in read(log)}
 def worker(j):
  if (out/'HOLD').exists():return
  for side in ('a','b'):assert sha(paths[j[side]])==meta['hashes'][j[side]]
  assert sha(kit/'core/variants.py')==meta['rules']
  print('start',j['game'],j['a'],j['b'],time.strftime('%T'),flush=True)
  r=match.play_one(dict(j,a_path=str(paths[j['a']]),b_path=str(paths[j['b']])))
  r['group']=j['group'];return r
 workers=int(os.environ.get('FINALS_WORKERS','1'))
 if not 1<=workers<=32:raise ValueError('Use 1 to 32 simultaneous control games')
 print('Concurrent controls and duels',workers,flush=True)
 with ThreadPoolExecutor(workers) as pool,log.open('a') as f:
  futures=[]
  for j in jobs:
   if j['game'] in done:continue
   if j['game']<=3:
    while len(read(root/'trial1/games.jsonl'))<5+j['game']:
     if (out/'HOLD').exists():return
     time.sleep(2)
   futures.append(pool.submit(worker,j))
  for fut in as_completed(futures):
   r=fut.result()
   if r is None:continue
   print(json.dumps(r),file=f,flush=True)
   print('done',r['game'],r['a_score'],r['reason'],r['error'],flush=True)
   if r['plies']==0 and r['error']:(out/'HOLD').touch()
 games=sorted(read(log),key=lambda g:g['game'])
 for t in ('duel','control'):(out/(t+'.pgn')).write_text('\n\n'.join(g['pgn'] for g in games if g['group']==t))
 summary()
if __name__=='__main__':
 if '--report' in sys.argv:summary()
 else:launch()

