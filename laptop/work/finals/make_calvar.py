"""Build calvar.py = calconv.py + upgrades to the python-chess (variant) search path.

Why: the finals use a surprise rule, i.e. a chess.Board subclass, so every finals move runs on the
python-chess path, never on the fast standard core. In calconv that path has reverse futility, null move,
futility and SEE pruning all switched off (prune_ok requires STANDARD), so it searches ~1-2 plies shallower.

Scope: only functions used for non-standard boards change (order_moves, negamax, _qs, _iterate, _build_rep).
The standard core (Core, _c_*) is untouched, so on a plain chess.Board calvar plays exactly like calconv.

Every change has a switch so it can be ablated:
  VAR_POLICY / VAR_OTHER  per-variant (pruning, null move, SEE) flags for the python-chess path
  USE_ATOMIC_GAIN         atomic: order and delta-prune captures by the explosion's material swing
  USE_STATIC_SKIP         skip static evals that no rule can read (pure speed-up, same tree)
  FIX_ROOT_STATIC         set STATIC[0] so 'improving' at ply 2 compares with the root, not with 0
The input is pinned by hash; the output is frozen once written (choose a fresh name for a new build).
"""
from pathlib import Path
import hashlib
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
BASE='calconv.py';PIN='86e225d1e1a43d4ca01d98d2111391872b73378e5f6bfab1508461c7d07d165a'
assert sha(BASE)==PIN,BASE+' changed'
src=Path(BASE).read_text()

def sub(text,old,new,count=1):
    assert text.count(old)==count,(old[:70],text.count(old))
    return text.replace(old,new)
def region(text,start,end,fn):
    i=text.index(start);j=text.index(end,i);return text[:i]+fn(text[i:j])+text[j:]

# 0. chess.variant must be importable by name for the isinstance checks.
src=sub(src,'import gc,math,random,time\nfrom operator import itemgetter\nimport chess\n',
            'import gc,math,random,time\nfrom operator import itemgetter\nimport chess,chess.variant\n')

# 1. Policy table and helpers, defined next to the other path globals.
HELPERS='''STANDARD=True
# Variant-path pruning policy: (reverse futility + futility, null move, SEE) per rule family.
# Unlisted rules (3check, kingofthehill, custom finals subclasses) use VAR_OTHER. Edit after reading the finals rule.
VAR_POLICY={'suicide':(0,0,0),'atomic':(1,0,0),'crazyhouse':(1,1,0)}
VAR_OTHER=(1,1,1)
VF=[1,1,1]
ATOMIC=False
USE_ATOMIC_GAIN=True
USE_STATIC_SKIP=True
FIX_ROOT_STATIC=True
_AV=(0,100,153,192,272,557,0)
def _var_flags(board):
\tif type(board)is chess.Board:return(1,1,1)
\tfor cls,name in((chess.variant.SuicideBoard,'suicide'),(chess.variant.AtomicBoard,'atomic'),(chess.variant.CrazyhouseBoard,'crazyhouse')):
\t\tif isinstance(board,cls):return VAR_POLICY.get(name,VAR_OTHER)
\treturn VAR_POLICY.get(board.uci_variant,VAR_OTHER)
def _var_danger(board,m):
\t# Rule-agnostic: does the move give check or end the game under this board's own rules?
\tboard.push(m)
\ttry:return board.is_check()or board.is_variant_end()
\tfinally:board.pop()
def _atomic_gain(board,m):
\t# Material swing for the mover after an atomic capture: victim + exploded enemy non-pawns
\t# - capturer - exploded own non-pawns. MATE_BOUND when the enemy king is in the blast.
\tto=m.to_square;them=board.occupied_co[not board.turn];ring=chess.BB_KING_ATTACKS[to]&board.occupied&~board.pawns
\tif ring&board.kings&them:return MATE_BOUND
\tg=_AV[1]if board.is_en_passant(m)else _AV[board.piece_type_at(to)or 0]
\tg-=_AV[m.promotion or board.piece_type_at(m.from_square)]
\tfor sq in chess.scan_forward(ring&~board.kings):
\t\tv=_AV[board.piece_type_at(sq)];g+=v if them>>sq&1 else-v
\treturn g
'''
src=sub(src,'STANDARD=True\n',HELPERS)

# 2. Flags are set once per search, where STANDARD and KEY are chosen.
src=sub(src,'def _build_rep(board):\n\tglobal KEY,STANDARD;STANDARD=type(board)is chess.Board;KEY=_key_std if STANDARD else _key_any;',
            'def _build_rep(board):\n\tglobal KEY,STANDARD,ATOMIC;STANDARD=type(board)is chess.Board;KEY=_key_std if STANDARD else _key_any;VF[:]=_var_flags(board);ATOMIC=USE_ATOMIC_GAIN and isinstance(board,chess.variant.AtomicBoard);')

# 3. Move ordering: SEE per policy; atomic captures by explosion gain (king blasts first, losing blasts last).
def patch_order(t):
    old=('\t\tif is_capture(m):\n\t\t\tvictim=piece_type_at(m.to_square)or chess.PAWN;attacker=m.drop or piece_type_at(m.from_square);s=10*SEE_VAL[victim]-SEE_VAL[attacker]\n'
         '\t\t\tif USE_SEE and STANDARD and SEE_VAL[attacker]>SEE_VAL[victim]and see(board,m)<0:s-=1000000\n\t\t\telse:s+=2000000\n')
    new=('\t\tif is_capture(m):\n\t\t\tif ATOMIC:g=_atomic_gain(board,m);s=3000000 if g>=MATE_BOUND else 2000000+g if g>=0 else g-1000000\n'
         '\t\t\telse:\n\t\t\t\tvictim=piece_type_at(m.to_square)or chess.PAWN;attacker=m.drop or piece_type_at(m.from_square);s=10*SEE_VAL[victim]-SEE_VAL[attacker]\n'
         '\t\t\t\tif USE_SEE and(STANDARD or VF[2])and SEE_VAL[attacker]>SEE_VAL[victim]and see(board,m)<0:s-=1000000\n\t\t\t\telse:s+=2000000\n')
    return sub(t,old,new)
src=region(src,'def order_moves(board,moves,ply):','def qsearch(',patch_order)

# 4. Quiescence: SEE pruning per policy; atomic delta pruning uses the explosion gain and never drops a king blast.
def patch_qs(t):
    old='\t\tif ttm and enc(m)==ttm:s+=100000\n\t\tscored.append((s,victim,attacker,capture,m))\n'
    new=('\t\tif ATOMIC and capture:\n\t\t\tvictim=_atomic_gain(board,m);attacker=0\n\t\t\tif victim>=MATE_BOUND:victim=INF\n'
         '\t\t\ts=10*victim+(9000 if m.promotion else 0)\n'+old)
    t=sub(t,old,new)
    return sub(t,'\t\tif USE_SEE and STANDARD and capture and attacker>victim and see(board,m)<0:',
                 '\t\tif USE_SEE and(STANDARD or VF[2])and capture and attacker>victim and see(board,m)<0:')
src=region(src,'def _qs(board,alpha,beta,ply,qply=0,info=None,ttm=0):','def negamax(',patch_qs)

# 5. Main search: pruning per policy, rule-agnostic futility guard, null move per policy, skip unread evals.
def patch_negamax(t):
    t=sub(t,'\telse:static=evaluate(board)\n\tSTATIC[ply]=static;improving=not in_check and ply>=2 and static>STATIC[ply-2];prune_ok=not pv and not in_check and STANDARD\n',
            '\telif USE_STATIC_SKIP and not(STANDARD or VF[0])and depth<LMR_MIN_DEPTH:static=None\n'
            '\telse:static=evaluate(board)\n'
            '\tSTATIC[ply]=static;improving=not in_check and ply>=2 and static is not None and STATIC[ply-2]is not None and static>STATIC[ply-2];prune_ok=not pv and not in_check and(STANDARD or VF[0])\n')
    t=sub(t,'\t\tif USE_NMP and depth>=NMP_MIN_DEPTH and static>=beta and',
            '\t\tif USE_NMP and(STANDARD or VF[1])and depth>=NMP_MIN_DEPTH and static>=beta and')
    t=sub(t,'\t\t\t\tif USE_FUT and prune_ok and quiet and depth<=FUT_DEPTH and best>-MATE_BOUND and static+FUT_MARGIN*depth<=alpha:\n'
            '\t\t\t\t\tif cinfo is None:cinfo=check_info(board)\n\t\t\t\t\tchecks=gives_check(board,m,cinfo)\n\t\t\t\t\tif not checks:continue\n',
            '\t\t\t\tif USE_FUT and prune_ok and quiet and depth<=FUT_DEPTH and best>-MATE_BOUND and static+FUT_MARGIN*depth<=alpha:\n'
            '\t\t\t\t\tif STANDARD:\n\t\t\t\t\t\tif cinfo is None:cinfo=check_info(board)\n\t\t\t\t\t\tchecks=gives_check(board,m,cinfo)\n'
            '\t\t\t\t\telse:checks=_var_danger(board,m)\n\t\t\t\t\tif not checks:continue\n')
    return t
src=region(src,'def negamax(board,depth,alpha,beta,ply,pv):','def _root(',patch_negamax)

# 6. Root static eval for 'improving' at ply 2 (python-chess path only).
def patch_iterate(t):
    old='\t\troot_moves[:]=order_moves(board,root_moves,0);m=dec(ttm)\n'
    return sub(t,old,old+'\t\tif FIX_ROOT_STATIC:STATIC[0]=-INF if board.is_check()else evaluate(board)\n')
src=region(src,'def _iterate(board,root_moves,result,max_depth):','def search(',patch_iterate)

path=Path('calvar.py')
if path.exists():assert path.read_text()==src,'calvar.py is frozen. Choose a fresh build name.'
else:path.write_text(src)
print('input calconv',PIN[:16])
print('calvar.py',sha('calvar.py'),len(src.encode()),'bytes')
