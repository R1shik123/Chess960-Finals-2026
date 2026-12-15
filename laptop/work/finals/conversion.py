"""Paired endgame conversion test. Stockfish-verified winning positions; each build plays the strong side at
1 s per move against a full-strength Stockfish defender (0.1 s per move) and must mate within 80 plies.
Usage: python -u conversion.py BUILD [BUILD ...] [--workers N] | --report. Writes conversion/positions.json and results.jsonl."""
import json,sys,random,time,hashlib,importlib,multiprocessing as mp
from pathlib import Path
import chess,chess.engine
SF=str(next(Path('../sf-audit/stockfish').resolve().glob('*.exe')))
out=Path('conversion');out.mkdir(exist_ok=True)
SETS={'KQkn':60,'KQkb':60,'KRBkn':40,'KRNkb':20,'KQk':20,'KRk':20}
BUDGET=80
def make_positions():
 rng=random.Random(151226);rows=[]
 with chess.engine.SimpleEngine.popen_uci(SF) as e:
  e.configure({'Threads':1,'Hash':32})
  for pcs,count in SETS.items():
   got=0
   while got<count:
    b=chess.Board(None,chess960=True)
    for s,pc in zip(rng.sample(range(64),len(pcs)),pcs):b.set_piece_at(s,chess.Piece.from_symbol(pc))
    b.turn=chess.WHITE
    if rng.random()<.5:b=b.mirror()
    if not b.is_valid() or b.is_check() or b.is_game_over():continue
    s=e.analyse(b,chess.engine.Limit(nodes=300000))['score'].pov(b.turn)
    # must be a genuine win that still needs work: mate found or >= +6, and no mate in 3 or less
    if not (s.is_mate() and s.mate()>3 or not s.is_mate() and s.score()>=600):continue
    rows.append(dict(id=len(rows),set=pcs,fen=b.fen()));got+=1
 return rows
def play(job):
 name,row=job
 bot=importlib.import_module(name)
 b=chess.Board(row['fen'],chess960=True);strong=b.turn;slow=0.;plies=0
 with chess.engine.SimpleEngine.popen_uci(SF) as e:
  e.configure({'Threads':1,'Hash':16})
  while plies<BUDGET and not b.is_game_over(claim_draw=True):
   if b.turn==strong:
    t=time.perf_counter();m=bot.get_move(b.copy(),1.0);slow=max(slow,time.perf_counter()-t)
    if m not in b.legal_moves:return dict(build=name,id=row['id'],set=row['set'],result='illegal',plies=plies,slowest=slow)
   else:m=e.play(b,chess.engine.Limit(time=.1)).move
   b.push(m);plies+=1
 o=b.outcome(claim_draw=True)
 res='mate' if o and o.winner==strong else 'lost' if o and o.winner is not None else 'draw' if o else 'budget'
 return dict(build=name,id=row['id'],set=row['set'],result=res,plies=plies,slowest=round(slow,3),reason=o.termination.name if o else 'budget')
def report():
 rows=[json.loads(l) for l in (out/'results.jsonl').read_text().splitlines()]
 builds=list(dict.fromkeys(r['build'] for r in rows))
 for s in list(SETS)+['all']:
  line=[]
  for bname in builds:
   z=[r for r in rows if r['build']==bname and (s=='all' or r['set']==s)]
   if z:
    m=[r['plies'] for r in z if r['result']=='mate']
    line.append(f"{bname} {len(m)}/{len(z)} mated, mean plies {sum(m)/max(1,len(m)):.1f}")
  print(f'{s:6s}',' | '.join(line))
 if len(builds)==2:
  a={r['id']:r['result']=='mate' for r in rows if r['build']==builds[0]};b={r['id']:r['result']=='mate' for r in rows if r['build']==builds[1]}
  both=set(a)&set(b);print('paired:',builds[0],'only',sum(a[i] and not b[i] for i in both),'|',builds[1],'only',sum(b[i] and not a[i] for i in both),'| both',sum(a[i] and b[i] for i in both),'| neither',sum(not a[i] and not b[i] for i in both))
 print('slowest move',max(r['slowest'] for r in rows),'illegal',sum(r['result']=='illegal' for r in rows))
if __name__=='__main__':
 if '--report' in sys.argv:report();sys.exit()
 args=[a for a in sys.argv[1:] if not a.startswith('--')]
 workers=int(sys.argv[sys.argv.index('--workers')+1]) if '--workers' in sys.argv else 4
 builds=[a for a in args if not a.isdigit()]
 pin=out/'positions.json'
 if not pin.exists():pin.write_text(json.dumps(dict(budget=BUDGET,sets=SETS,rows=make_positions()),indent=1))
 rows=json.loads(pin.read_text())['rows']
 log=out/'results.jsonl';done={(r['build'],r['id']) for r in map(json.loads,log.read_text().splitlines())} if log.exists() else set()
 meta=out/'builds.json';hashes=json.loads(meta.read_text()) if meta.exists() else {}
 for bname in builds:
  h=hashlib.sha256(Path(bname+'.py').read_bytes()).hexdigest()
  assert hashes.setdefault(bname,h)==h,bname+' changed since its results were recorded'
 meta.write_text(json.dumps(hashes,indent=1))
 jobs=[(bname,r) for r in rows for bname in builds if (bname,r['id']) not in done]
 print('positions',len(rows),'jobs',len(jobs),flush=True)
 with mp.get_context('spawn').Pool(workers,maxtasksperchild=1) as pool,log.open('a') as f:
  for r in pool.imap_unordered(play,jobs):
   print(json.dumps(r),file=f,flush=True)
 report()
