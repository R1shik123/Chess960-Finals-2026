"""Serial low-priority analysis queue. The two time-critical games run separately."""
from audit import records,Path,time,sys,json
import subprocess,os
def run(job):
 print(time.strftime('%H:%M:%S'),job,flush=True)
 with open(job+'-cycle.log','a') as log:
  result=subprocess.run([sys.executable,'-u',job+'.py'],stdout=log,stderr=subprocess.STDOUT)
 if result.returncode:raise RuntimeError('Review '+job+'-cycle.log')
def main():
 deadline=time.monotonic()+8*3600
 while time.monotonic()<deadline and not Path('RND-HOLD').exists():
  if not Path('SCREEN-HOLD').exists() and len(records('screen.jsonl'))<len(json.loads(Path('screen-set.json').read_text())['rows']):
   time.sleep(20);continue
  if not Path('timing.done').exists():
   run('timing')
   if Path('RND-HOLD').exists():return
   Path('timing.done').touch()
  rows=records('audit.jsonl')
  duels=sum(g['key'].startswith('first200-') and g.get('opponent')=='time10' and not g['error'] for g in rows)
  done=records('training-history.jsonl')
  if not done or duels>=done[-1]['duels']+12:
   run('train')
   with open('training-history.jsonl','a') as f:
    print(json.dumps(dict(duels=duels,fit=json.loads(Path('fit.json').read_text()))),file=f)
  seen={r['id'] for r in records('replay.jsonl')}
  pending=sum(r['key']+'-'+str(z['ply']) not in seen for r in rows for z in r.get('swings',[]) if z['bot']=='pilot')
  if pending:run('replay')
  if Path('handover.py').exists():
   dest=Path('../../outputs/Finals/Finals-handover.zip')
   if not dest.exists() or time.time()-dest.stat().st_mtime>900:run('handover')
  time.sleep(60)
if __name__=='__main__':main()
