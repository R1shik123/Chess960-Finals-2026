"""Fixed-node speed harness. For each build: cold search of 40 screen positions at a node cap, recording
move, depth, node count and wall time. Two builds with identical (move, depth, nodes) on every position
search identically; then only the wall time differs. Usage: python speed.py BUILD [BUILD ...] [--profile]"""
import sys,json,time,importlib,cProfile,pstats
from pathlib import Path
import chess
from replay import solve
CAP=30000
def positions():
 return [chess.Board(fen,chess960=True) for _,fen in json.loads(Path('screen-set.json').read_text())['rows'][:40]]
def run(name):
 p=importlib.import_module(name);sig=[];t0=time.perf_counter()
 for b in positions():
  r=solve(p,b,CAP);sig.append((r['move'],r['depth'],r['nodes']))
 return sig,time.perf_counter()-t0
if __name__=='__main__':
 names=[a for a in sys.argv[1:] if not a.startswith('--')]
 if '--profile' in sys.argv:
  pr=cProfile.Profile();pr.enable();run(names[0]);pr.disable()
  pstats.Stats(pr).sort_stats('tottime').print_stats(25);sys.exit()
 base=None
 for n in names:
  sig,secs=run(n);nodes=sum(s[2] for s in sig)
  print(f"{n:12s} {secs:7.2f} s  nodes {nodes}  nodes/s {nodes/secs:,.0f}  identical-to-first {base is None or sig==base}",flush=True)
  if base is None:base=sig
