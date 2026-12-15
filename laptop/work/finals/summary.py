import statistics,json,collections
for name in ['time10','tempo','pilot']:
 a=collections.defaultdict(list)
 for line in open(name+'.bench.jsonl'):
  r=json.loads(line);a[r['variant']].append(r)
  if r['error'] or r.get('fallback'):print(r)
 for v in ['standard','example-nocastling','3check','kingofthehill','atomic','crazyhouse']:
  print(name,v,round(statistics.mean(r['n'] for r in a[v])),round(statistics.mean(r['d'] for r in a[v]),2),round(max(r['seconds'] for r in a[v]),3))
