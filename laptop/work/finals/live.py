from pathlib import Path
import time,json,random,statistics,collections,os
out=Path('../../outputs/Finals');out.mkdir(exist_ok=True)
def read(p):
 p=Path(p)
 return [json.loads(l) for l in p.read_text().splitlines() if l.endswith('}')] if p.is_file() else []
def calc(a):
 s=[r['a_score'] for r in a]
 if not s:return '0 | — | — | — | — | —'
 return f"{len(s)} | {s.count(1)} | {s.count(.5)} | {s.count(0)} | {100*sum(s)/len(s):.1f}% | {sum(bool(r['error']) for r in a)}"
def report():
 games=read('first200/games.jsonl');pilot=read('trial1/games.jsonl')
 assert len({g['game'] for g in games})==len(games)
 duel=[g for g in games if g['group']=='duel'];control=[g for g in games if g['group']=='control']
 text=['# Chess960 finals practice',time.strftime('Local snapshot %Y-%m-%d %H:%M:%S'),f'{len(games)} of 200 standard Chess960 games recorded. The example rule test is separate. The official rule is pending.','All games use 1 s per move with 50 ms tolerance and a 200-ply limit. The same openings are played with reversed colors. Score includes half a point for a draw. Flags include errors by either player.','| Test | Games | W | D | L | Score | Flags |\n|---|---:|---:|---:|---:|---:|---:|']
 def line(label,a):text[-1]+='\n| '+label+' | '+calc(a)+' |'
 line('Pilot vs time10',duel)
 for n in ['time10','pilot']:
  a=[g for g in control if g['a']==n]
  line(n+' vs Stockfish',a)
  for sf in ['sf2300','sf2500','sf2600']:line(n+' vs '+sf,[g for g in a if g['b']==sf])
 line('No-castling example, pilot vs time10',pilot)
 for group in ('duel','control'):
  for clean in (False,True):
   by=collections.defaultdict(list)
   for g in games:
    if g['group']==group:by[g['position']].append(g)
   deltas=[]
   for a in by.values():
    if clean and any(g['error'] for g in a):continue
    if group=='duel' and len(a)==2:deltas.append(statistics.mean(g['a_score'] for g in a)-.5)
    if group=='control' and len(a)==4:deltas.append(sum(g['a_score']*(1 if g['a']=='pilot' else -1) for g in a)/2)
   if len(deltas)>=4:
    rng=random.Random(718)
    res=sorted(statistics.fmean(rng.choices(deltas,k=len(deltas))) for _ in range(2000))
    label='excluding flagged layouts' if clean else 'all complete layouts'
    what='Pilot score minus 50%' if group=='duel' else 'Pilot minus time10 score vs Stockfish'
    text.append(f'{what}, {label} ({len(deltas)} starts) is {100*statistics.mean(deltas):+.1f} percentage points. Approximate 95% interval from resampling starts is {100*res[50]:+.1f} to {100*res[-51]:+.1f}.')
 dest=out/'live-match.md';tmp=dest.with_suffix('.tmp');tmp.write_text('\n\n'.join(text)+'\n',encoding='utf8');os.replace(tmp,dest)
 return len(games)
if __name__=='__main__':
 while report()<200:
  if Path('first200/HOLD').exists() or Path('run200.err').stat().st_size:break
  time.sleep(30)
