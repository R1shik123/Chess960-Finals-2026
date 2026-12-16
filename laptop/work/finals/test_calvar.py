"""Regression tests for calvar.py against the pinned calconv.py.

  python test_calvar.py           all checks (about 2-4 minutes on one core)
  python test_calvar.py quick     skip the slower fuzz

1. Standard Chess960 runs on the untouched core: fixed-depth (move, score, nodes) identical to calconv.
2. With every behaviour change switched off, the same-tree speed-up (USE_STATIC_SKIP) searches exactly
   the same tree as calconv on every variant: identical (move, score, nodes), only the time differs.
3. Default calvar on every kit variant: legal move returned, board restored, no error or fallback.
4. Atomic tactics: a capture that explodes the enemy king is found even when far behind in material.
"""
import sys,random,time,importlib,chess,chess.variant
from pathlib import Path
for kit in (Path('../YSL-TWIZZY-IITB-CHESSBOT-EDITION'),):
    if kit.exists():sys.path.insert(0,str(kit.resolve()));break
from core import variants
old=importlib.import_module('calconv');new=importlib.import_module('calvar')
class Plain(chess.Board):pass          # standard rules, but forces the python-chess (finals) path

def positions(cls,n,seed):
    rng=random.Random(seed);out=[]
    while len(out)<n:
        b=cls.from_chess960_pos(rng.randrange(960))
        for _ in range(rng.randrange(4,40)):
            if b.is_game_over():break
            b.push(rng.choice(list(b.legal_moves)))
        if not b.is_game_over():out.append(b)
    return out
def signature(m,boards,depth):
    sig=[];t=time.perf_counter()
    for b in boards:
        mv,sc,n=m.bench_search(b.copy(),depth);sig.append((mv.uci(),sc,n))
    return sig,time.perf_counter()-t

def test_core_identical():
    boards=positions(chess.Board,8,11)
    a,ta=signature(old,boards,6);b,tb=signature(new,boards,6)
    assert a==b,'standard core changed';print(f'1. standard core identical on {len(boards)} positions ({ta:.1f}s vs {tb:.1f}s)')

def configure_same_tree(m):
    m.VAR_POLICY={k:(0,0,0) for k in m.VAR_POLICY};m.VAR_OTHER=(0,0,0);m.USE_ATOMIC_GAIN=False;m.FIX_ROOT_STATIC=False
def restore_defaults(m,saved):
    for k,v in saved.items():setattr(m,k,v)
def test_same_tree():
    saved={k:getattr(new,k) for k in('VAR_POLICY','VAR_OTHER','USE_ATOMIC_GAIN','FIX_ROOT_STATIC','USE_STATIC_SKIP')}
    configure_same_tree(new)
    try:
        for name in('plain','atomic','antichess','3check','crazyhouse'):
            cls=Plain if name=='plain' else variants.find(name);boards=positions(cls,6,23);depth=4 if name in('atomic','crazyhouse')else 5
            a,ta=signature(old,boards,depth);b,tb=signature(new,boards,depth)
            assert a==b,(name,[x for x in zip(a,b) if x[0]!=x[1]][:2])
            print(f'2. {name:10s} same tree, depth {depth}: calconv {ta:5.2f}s  calvar {tb:5.2f}s  ({ta/tb:.2f}x)')
    finally:restore_defaults(new,saved)

def test_legal_fuzz(per_variant=6,node_limit=1500):
    for name in variants.available():
        cls=variants.find(name)
        for b in positions(cls,per_variant,37):
            before=(b.fen(),len(b.move_stack));new.NODE_LIMIT=node_limit
            try:mv=new.get_move(b,1.0)
            finally:new.NODE_LIMIT=None
            assert before==(b.fen(),len(b.move_stack)),(name,'board not restored')
            assert mv in b.legal_moves,(name,b.fen(),mv)
            assert 'error' not in new.LAST_INFO and 'fallback' not in new.LAST_INFO,(name,new.LAST_INFO)
    print(f'3. legal moves, board restored, no errors on all {len(variants.available())} kit variants')

def winning_moves(b):
    out=[]
    for m in b.legal_moves:
        b.push(m);o=b.outcome();b.pop()
        if o is not None and o.winner==b.turn:out.append(m)
    return out
def test_atomic_tactics():
    # White is far behind in material, but Nxf7 explodes the black king on e8.
    fen='r1bqk1r1/pppppppp/8/6N1/8/8/PPPPPPPP/4K3 w - - 0 1'
    b=chess.variant.AtomicBoard(fen,chess960=True);assert b.is_valid() and winning_moves(b)
    # Inside quiescence (alpha well above the stand-pat score) the old delta pruning drops the king blast.
    for m in(old,new):m._build_rep(b);m.TT[:]=[None]*m.TT_SIZE
    so=old.qsearch(b.copy(),-100,100,0);sn=new.qsearch(b.copy(),-100,100,0)
    assert sn>=new.MATE_BOUND,('calvar missed the blast in qsearch',sn)
    print(f'4. atomic qsearch with a king blast available: calconv {so}, calvar {sn}')
    first=new.order_moves(b,list(b.legal_moves),1)[0];b.push(first)
    assert b.is_variant_end() and b.outcome().winner==chess.WHITE,first
    print('   king-blast capture is ordered first')
    # Full move choice on random atomic positions that contain a one-move win.
    found=0
    for b in positions(chess.variant.AtomicBoard,400,41):
        if not winning_moves(b):continue
        new.NODE_LIMIT=3000
        try:mv=new.get_move(b.copy(),1.0)
        finally:new.NODE_LIMIT=None
        b.push(mv);o=b.outcome();assert o is not None and o.winner==(not b.turn),(b.fen(),mv);found+=1
    print(f'   one-move atomic wins taken in {found}/{found} random positions')

if __name__=='__main__':
    test_core_identical();test_same_tree()
    if 'quick' not in sys.argv:test_legal_fuzz()
    test_atomic_tactics();print('all calvar checks passed')
