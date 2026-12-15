from pathlib import Path
p=Path('pilot.py').read_text()
assert p.count('RFP_IMPROVING=40')==1
s=p.replace('RFP_IMPROVING=40','RFP_IMPROVING=0')
if Path('cautious.py').exists():assert Path('cautious.py').read_text()==s
else:Path('cautious.py').write_text(s)
t=Path('followup.py').read_text().replace("names=['pilot','protect','history']","names=['pilot','cautious']")
t=t.replace('followup.jsonl','caution.jsonl').replace('followup-set.json','caution-set.json').replace('FOLLOWUP-HOLD','CAUTION-HOLD')
t=t.replace('def main():',"""def main():
 while len(records('followup.jsonl'))<len(json.loads(Path('followup-set.json').read_text())['rows']):
  if Path('CAUTION-HOLD').exists() or Path('FOLLOWUP-HOLD').exists():return
  time.sleep(30)""")
t=t.replace('rows=panel()',"""rows=json.loads(Path('followup-set.json').read_text())['rows']""")
Path('caution.py').write_text(t)
