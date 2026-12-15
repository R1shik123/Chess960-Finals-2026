import probe as f
if __name__=='__main__':
 for r in f.records('audit.jsonl'):
  if r['key']!='ladder-pilot-3':continue
  z=next(x for x in r['swings'] if x['ply']==19)
  b=f.board_at(r,z)
  for d in [4,5]:
   for off in [(),('USE_RFP',),('USE_FUT',),('USE_NMP',),('USE_LMR',),('USE_FUT','USE_RFP','USE_NMP','USE_LMR')]:
    print(d,off,[f.exact(b,u,d,off) for u in [z['move'],z['better']]],flush=True)
