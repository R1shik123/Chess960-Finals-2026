"""One worker. A fixed build must clear each complete rung on outright wins."""
from run200 import *
def main(bot='pilot'):
 assert Path(bot).name==bot and bot.isidentifier()
 folder=root/('ladder-'+bot);folder.mkdir(exist_ok=True)
 sf=next((root.parent/'sf-audit/stockfish').glob('*.exe'))
 os.environ['STOCKFISH_PATH']=str(sf)
 with chess.engine.SimpleEngine.popen_uci(str(sf)) as e:
  hi=e.options['UCI_Elo'].max
  assert e.options['UCI_Elo'].min<=2600<=hi
  print(e.id['name'],hi)
 levels=list(range(2600,hi,100))+[hi,None]
 blocked={j['position'] for j in json.loads((root/'first200/schedule.json').read_text())['jobs']}
 blocked.update(json.loads((root/'trial1/protocol.json').read_text())['starts'])
 blocked.update([217,790,144,919,601,472])
 starts=random.Random(151222).sample(sorted(set(range(960))-blocked),60*len(levels))
 path=root/(bot+'.py')
 files=[path,kit/'core/referee.py',kit/'core/variants.py',kit/'practice/_stockfish.py',kit/'tools/match.py',root/'sf2600.py']
 protocol=dict(bot=bot,hashes=[sha(p) for p in files],sf=sha(sf),levels=levels,starts=starts,gate=68,clock=1,variant='standard')
 pin=folder/'protocol.json'
 if pin.exists():assert json.loads(pin.read_text())==protocol
 else:pin.write_text(json.dumps(protocol,indent=1))
 log=folder/'games.jsonl'
 for k,elo in enumerate(levels):
  n='sf'+str(elo or 'full')
  src=(root/'sf2600.py').read_text().replace('elo=2600','elo='+str(elo))
  opp=root/(n+'.py')
  if not opp.exists():opp.write_text(src,encoding='ascii')
  assert opp.read_text()==src
  games=[g for g in read(log) if g['b']==n]
  done={g['game'] for g in games}
  assert len(done)==len(games)
  for i in range(120):
   if (folder/'HOLD').exists():return
   num=k*120+i+1
   if num in done:continue
   assert [sha(p) for p in files]==protocol['hashes'] and opp.read_text()==src
   j=dict(game=num,position=starts[k*60+i//2],a_white=i%2==0,a=bot,b=n,a_path=str(path),b_path=str(opp),time=1.,variant='standard',max_plies=200,seed=151222)
   print('start',n,i+1,j['position'],time.strftime('%T'),flush=True)
   r=match.play_one(j)
   if not r['plies'] and r['error']:
    (folder/'HOLD').touch()
    raise RuntimeError(str(r['error']))
   with log.open('a') as f:print(json.dumps(r),file=f)
   games.append(r)
   print(n,len(games),'WDL',*[sum(g['a_score']==v for g in games) for v in (1,.5,0)],'flags',sum(bool(g['error']) for g in games),flush=True)
  wins=sum(g['a_score']==1 for g in games)
  clean=sum(g['a_score']==1 and not g['error'] for g in games)
  assert len(games)==120
  if wins<68:print('Below gate. Review losses and test new build.');return
  if clean<68:print('Threshold depends on opponent errors. Verify before claiming improvement.')
if __name__=='__main__':main(*sys.argv[1:])
