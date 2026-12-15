import probe as f
r=next(x for x in f.records('audit.jsonl') if x['key']=='ladder-pilot-3')
z=next(x for x in r['swings'] if x['ply']==19)
b=f.board_at(r,z)
f.p._use_r2(1.)
for margin in [107,115,123,135,150,180]:
 for improve in [40,0]:
  f.p.RFP_MARGIN=margin;f.p.RFP_IMPROVING=improve
  print(margin,improve,[f.exact(b,u,5,()) for u in [z['move'],z['better']]],flush=True)
