from live import *
def update():
 report()
 table=out/'live-match.md'
 text=[table.read_text(encoding='utf8'),'## Pilot strength ladder','Each rung needs 68 outright wins from 120 games. Strength settings are practice labels. The score includes draws.']
 ladder=read('ladder-pilot/games.jsonl')
 for name in dict.fromkeys(g['b'] for g in ladder):
  a=[g for g in ladder if g['b']==name]
  w,d,l=[sum(g['a_score']==s for g in a) for s in (1,.5,0)]
  text.append(f"{name} after {len(a)} games, {w} W / {d} D / {l} L. Wins {w/len(a):.1%}, score {(w+d*.5)/len(a):.1%}. Opponent errors contributing wins {sum(bool(g['error']) and g['a_score']==1 for g in a)}.")
 games=read('first200/games.jsonl')+ladder
 text.append('## Timing by player across standard games')
 for n in ['pilot','time10']:
  a=[(g,s) for g in games for s in ('a','b') if g[s]==n]
  t=sorted(g[s+'_max_think'] for g,s in a)
  flags=sum('timeout' in g['reason'] and g['a_score']==(0 if s=='a' else 1) for g,s in a)
  if t:text.append(f"{n} across {len(t)} games. Median game maximum {statistics.median(t):.3f} s, highest {max(t):.3f} s, own timeouts {flags}. Measurements cover returned moves only.")
 ann=read('audit.jsonl')
 mistakes=[z for r in ann for z in r.get('swings',[]) if z['bot']=='pilot']
 text.extend(['## Offline diagnostics',f"{sum(not r['error'] for r in ann)} games reviewed. {len(mistakes)} Pilot choices lost at least 60 capped centipawns on recheck. The screen selects up to three suspect moves per player per game."])
 for r in ann[-6:]:
  for z in r.get('swings',[]):
   if z['bot']=='pilot':text.append(f"- {r['key']} ply {z['ply']}, {z['move']} vs {z['better']}, estimated loss {z['regret']} cp. Line after played move {z['reply']}")
 replay=read('replay.jsonl')
 if replay:
  text.append(f"Reference move matches in {len(replay)} selected positions, cold start. This diagnostic cannot measure Elo.")
  for j,label in enumerate(('Pilot 36k','No LMR 36k','No futility, reverse futility or null move 36k','Pilot 80k','Calibrated 36k','Anchor 36k')):
   text.append(f"- {label} matched {sum(r['trials'][j]['move']==r['target'] for r in replay)}")
 dest=out/'progress.md';tmp=dest.with_suffix('.tmp');tmp.write_text('\n\n'.join(text)+'\n',encoding='utf8');os.replace(tmp,dest)
if __name__=='__main__':
 job_start=time.monotonic()
 while True:
  update()
  if Path('DASH-HOLD').exists() or '--once' in __import__('sys').argv:break
  if time.monotonic()-job_start>24*3600:break
  time.sleep(30)
