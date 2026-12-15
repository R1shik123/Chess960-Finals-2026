"""Build convert.py from pinned pilot.py. Only change: mop-up also applies when the defender has no pawns,
no rook or queen and exactly one minor piece, while the attacker has a rook or queen and at least 8 points
of non-pawn material (for example K+Q vs K+N, K+R+B vs K+N). Pilot's mop-up only covered a lone king.
Motivation: drawleak.py found won K+Q vs K+minor endings drawn by the 200-ply limit in laptop games."""
from pathlib import Path
import hashlib
src=Path('pilot.py').read_text()
assert hashlib.sha256(Path('pilot.py').read_bytes()).hexdigest()=='a8f81058c48b2ddb2e92c7f91a750f33eed84a438000a7da8bbafe59cbd97c7d'
old='\tif clock>20 and not(mop and USE_MOPUP2):'
new='''\tif not mop and wk is not None and bk is not None:
\t\tfor strong,weak,sk,lk,sign in((white,black,wk,bk,1),(black,white,bk,wk,-1)):
\t\t\tif weak&(pawns|rooks|queens) or ((knights|bishops)&weak).bit_count()!=1 or not strong&(rooks|queens):continue
\t\t\tif 3*((knights|bishops)&strong).bit_count()+5*(rooks&strong).bit_count()+9*(queens&strong).bit_count()<8:continue
\t\t\tfile,rank=lk&7,lk>>3;edge=max(3-file,file-4)+max(3-rank,rank-4)
\t\t\tscore+=sign*(MOPUP_EDGE*edge-MOPUP_DIST*chess.square_distance(sk,lk));mop=True;break
'''+old
assert src.count(old)==1
out=src.replace(old,new)
path=Path('convert.py')
if path.exists():assert path.read_text()==out,'convert.py is frozen. Choose a fresh build name.'
else:path.write_text(out)
print('convert.py',hashlib.sha256(path.read_bytes()).hexdigest(),len(path.read_bytes()),'bytes')
