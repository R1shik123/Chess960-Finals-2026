from bench import *
import test_finals as tests
import pilot,anchor_ep,calibrated
p=anchor_ep
def checkboard(c,b):
 ref=p.Core(b)
 for field in ('bb','t','occ','box','side','castle','ep','half','mg','eg','key'):
  assert getattr(c,field)==getattr(ref,field),(b.shredder_fen(),field,getattr(c,field),getattr(ref,field))
 assert p.evaluate(c)==p.evaluate(b)
def rules():
 b=chess.Board('7k/8/8/8/R3p2k/8/3P4/1K6 w - - 0 1'.replace('7k/','8/'),chess960=True)
 assert b.is_valid()
 for m in (pilot,anchor_ep):
  c=m.Core(b);c.make(m._c_int(c,chess.Move.from_uci('d2d4')))
  after=b.copy();after.push_uci('d2d4')
  assert not after.has_legal_en_passant() and after.has_pseudo_legal_en_passant()
  print(m.__name__,'pinned EP key agrees with rebuilt key',c.key==m.Core(after).key)
  if m is p:checkboard(c,after)
 b=chess.Board(chess960=True)
 for n in [1,2]:
  for u in ['g1f3','g8f6','f3g1','f6g8']:b.push_uci(u)
  p._c_setup(b);p.PATH.clear();assert p._repeat(p.C.key)==(n==2)
  p.HARD=float('inf');p._CAP=9999999;p._CHK=9999999
  print('visits',n+1,'search',p._c_negamax(1,-p.INF,p.INF,0,True),'draw',p.draw_score(0))
 for v in ('standard','example-nocastling'):
  b=variants.find(v)('7k/5Q2/6K1/8/8/8/p7/N7 b - - 0 1',chess960=True)
  assert b.is_stalemate()
  if v=='standard':
   p._c_setup(b);s=p._c_qsearch(-p.INF,p.INF,0)
  else:p._build_rep(b);s=p.qsearch(b,-p.INF,p.INF,0)
  assert s==p.draw_score(0)
 print('repetition, pinned en passant and low material stalemate passed')
def sweep():
 rng=random.Random(255);p._switch_eval(chess.Board());p._use_r2(1.)
 count=castles=0
 for i in range(960):
  b=chess.Board.from_chess960_pos(i);c=p.Core(b)
  for ply in range(12):
   a={p._c_move(m):m for m in c.legal()};expected=list(b.legal_moves)
   assert set(a)==set(expected),(b.shredder_fen(),set(a)^set(expected))
   count+=1
   if not expected:break
   mv=rng.choice(expected);c.make(a[mv]);b.push(mv);checkboard(c,b)
  while b.move_stack:b.pop();c.unmake();checkboard(c,b)
  b=chess.Board.from_chess960_pos(i)
  for sq,piece in list(b.piece_map().items()):
   if piece.piece_type!=chess.KING and not(piece.color and piece.piece_type==chess.ROOK):b.remove_piece_at(sq)
  b.castling_rights=b.rooks
  for sq in chess.SquareSet(chess.BB_RANK_8):
   b.remove_piece_at(b.king(False));b.set_piece_at(sq,chess.Piece(chess.KING,False))
   if b.is_valid():break
  c=p.Core(b);moves={p._c_move(m):m for m in c.legal()}
  assert set(moves)==set(b.legal_moves)
  for mv in list(b.generate_castling_moves()):
   castles+=1;c.make(moves[mv]);b.push(mv);checkboard(c,b);b.pop();c.unmake();checkboard(c,b)
 print('random positions',count,'castles',castles)
if __name__=='__main__':
 rules();sweep()
 for mod in [anchor_ep,calibrated]:
  tests.m=mod;tests.check()
