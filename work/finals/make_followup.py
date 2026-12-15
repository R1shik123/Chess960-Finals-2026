from pathlib import Path
src=Path('screen.py').read_text()
src=src.replace("'pilot','calibrated','anchor_ep','protect','history'","'pilot','protect','history'")
src=src.replace('screen.jsonl','followup.jsonl').replace('screen-set.json','followup-set.json').replace('SCREEN-HOLD','FOLLOWUP-HOLD')
src=src.replace('nodes=15000,judge=48000','nodes=36000,judge=90000')
src=src.replace('rng=random.Random(260012)',"""rng=random.Random(36121)
 old={fen for _,fen in json.loads(Path('screen-set.json').read_text())['rows']}""")
src=src.replace('if i%5!=2','if b.shredder_fen() in old or i%5!=2').replace('ls[:4]','ls[:7]').replace('return rows','return rows[:120]')
src=src.replace("if Path('FOLLOWUP-HOLD').exists():break","""if Path('FOLLOWUP-HOLD').exists():break
   while Path('replay-cycle.log').exists() and time.time()-Path('replay-cycle.log').stat().st_mtime<15:
    if Path('FOLLOWUP-HOLD').exists():return
    time.sleep(5)""")
Path('followup.py').write_text(src)
