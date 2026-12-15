from bench import *
import pilot as m
def check():
 for v,fen in [('3check','k7/8/8/8/8/8/8/1R5K w - - 1+3 0 1'),('kingofthehill','7k/8/8/8/8/3K4/8/8 w - - 0 1'),('atomic','6rk/8/8/8/8/8/8/K5R1 w - - 0 1')]:
  b=variants.find(v)(fen,chess960=True)
  assert b.is_valid()
  r=test(m,b)
  b.push_uci(r['mv']);o=b.outcome()
  assert o and o.winner==chess.WHITE,(v,r,b)
  print(v,r['mv'],o)
 b=variants.find('example-nocastling')()
 for rep in range(2):
  for u in ['g1f3','g8f6','f3g1','f6g8']:b.push_uci(u)
  m.PATH.clear();m._build_rep(b)
  assert m._repeat(m.KEY(b))==(rep==1)
 print('twofold and threefold distinguished')
 for fen,want in [('7k/6Q1/6K1/8/8/8/8/8 b - - 100 101',-m.MATE),('7k/8/5K2/8/8/8/8/Q7 w - - 0 101',-m.CONTEMPT)]:
  b=variants.find('example-nocastling')(fen,chess960=True);m._build_rep(b)
  assert m.qsearch(b,-m.INF,m.INF,0)==want
 print('mate and draw guards passed')
 for v in variants.available():
  for b in panel(v):
   m.NODE_LIMIT=500;r=test(m,b)
   assert not r['error'] and not r['fallback'],(v,r)
 print('variant legal return and board restoration passed')
if __name__=='__main__':check()
