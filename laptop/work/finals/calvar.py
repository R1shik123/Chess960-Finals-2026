import gc,math,random,time
from operator import itemgetter
import chess,chess.variant
gc.disable()
HARD_STOP=1.1
SOFT_STOP=.45
WARM_UP=.15
HARD_MARGIN=.018
USE_TIME_GUARD=True
MATE=100000
DRAW=0
MAX_PLY=64
INF=1000000
MATE_BOUND=MATE-1000
CONTEMPT=10
TT_BITS=18
TT_SIZE=1<<TT_BITS
TT_MASK=TT_SIZE-1
EXACT,LOWER,UPPER=0,1,2
SEE_VAL=0,100,320,330,500,900,20000
NODE_LIMIT=None
RFP_DEPTH=6
RFP_MARGIN=90
RFP_IMPROVING=40
NMP_MIN_DEPTH=3
NMP_BASE=2
NMP_DIV=4
LMR_MIN_DEPTH=3
LMR_BASE=.75
LMR_DIV=2.25
LMR_SHALLOW=6
FUT_DEPTH=3
FUT_MARGIN=120
DELTA_MARGIN=200
ASP_WINDOW=81
IIR_DEPTH=4
USE_ASP=True
USE_NMP=True
USE_LMR=True
R2_PARAMS={'LMR_BASE':.8917,'LMR_DIV':2.4876,'LMR_SHALLOW':4,'RFP_MARGIN':107,'FUT_MARGIN':132,'NMP_BASE':3}
POLICY_CLOCK=None
USE_TT_KEEP=True
USE_RFP=True
USE_FUT=True
USE_SEE=True
USE_IIR=True
DEBUG_TT_EVAL=False
USE_QS_CHECKS=True
QS_CHECK_SEE=True
QS_CHECK_MARGIN=453
GUARD_SCORE=800
GUARD_LOSS=250
USE_CLOCK_BATCH=True
CLOCK_BATCH=256
CLOCK_NEAR=.03
USE_QS_TT=True
USE_QS_STATIC=True
USE_QCHECK_GEN=True
DIAG_NAMES='main_nodes','main_tt_hit','main_cut_exact','main_cut_lower','main_cut_upper','main_static_reuse','full_evals','q_calls','q_tt_hit','q_cut_exact','q_cut_lower','q_cut_upper','q_static_reuse','q_expanded','q_see_prunes','q_delta_prunes','quiet_checks_generated','lmr_reduced','lmr_research','nmp_tries','nmp_cuts','rfp_prunes','fut_prunes','beta_cuts'
DIAG_STATS=[0]*len(DIAG_NAMES)
DIAG_ROOT=[]
DIAG_NOW={}
USE_HLMR=False
LMR_HIST_DIV=1024
USE_FSEE=False
FSEE_MARGIN=100
USE_WINCONT=False
USE_PANIC=False
PANIC_DROP=50
USE_MTEXT=False
USE_THREATS=True
THREAT_MINOR=29
THREAT_MAJOR=29
HANGING=28
USE_PASSER_KING=True
PASSER_KING=1
USE_SHELTER960=False
CASTLE_CENTER=10
KFILE_SEMI=10
KFILE_OPEN=20
ROOK_TRAPPED=40
USE_CORRIDOR=False
CORRIDOR_BLOCK=6
USE_MOPUP2=True
MOPUP_EDGE=40
MOPUP_DIST=20
MOPUP_CORNER=60
USE_DEVDEF=False
DEVDEF=3
USE_EVAL_A4=True
USE_EVAL_A5=True
USE_EVAL_A6=True
USE_EVAL_A7=True
USE_EVAL_A8=True
PAWN_HASH_MAX=1<<15
_SYMBOLS='-PNBRQK'
_FULL=chess.BB_ALL
_FILE_A,_FILE_H=chess.BB_FILES[0],chess.BB_FILES[7]
_NA,_KA,_SQ=chess.BB_KNIGHT_ATTACKS,chess.BB_KING_ATTACKS,chess.BB_SQUARES
_DA,_DM=chess.BB_DIAG_ATTACKS,chess.BB_DIAG_MASKS
_RA,_RM=chess.BB_RANK_ATTACKS,chess.BB_RANK_MASKS
_FA,_FM=chess.BB_FILE_ATTACKS,chess.BB_FILE_MASKS
_RQM=[_RM[s]|_FM[s]for s in range(64)]
def _rook_tables():
	out=[]
	for sq in range(64):
		mask,table,sub=_RQM[sq],{},0
		while True:
			table[sub]=_RA[sq][sub&_RM[sq]]|_FA[sq][sub&_FM[sq]];sub=sub-mask&mask
			if not sub:break
		out.append(table)
	return out
_RQA=_rook_tables()
def _weight_names():
	names=[]
	for ph in('MG','EG'):
		names+=[f"MAT_{ph}[{s}]"for s in'PNBRQ'];names+=[f"PST_{ph}[{s}][{sq}]"for s in'PNBRQK'for sq in chess.SQUARE_NAMES];names+=[f"MOB_{ph}[{s}]"for s in'NBRQ'];names+=[f"{n}_{ph}"for n in('DOUBLED','ISOLATED','BISHOP_PAIR','ROOK_OPEN','ROOK_SEMI')];names+=[f"PASSED_{ph}[{r}]"for r in range(1,7)]
		if ph=='MG':names+=['SHELTER_PAWN_MG','SHELTER_OPEN_MG','CASTLE_RIGHTS_MG','UNDEVELOPED_MG']
	return names+['TEMPO']
W=dict(zip(_weight_names(),(90,320,335,470,950,0,0,0,0,0,0,0,0,-29,-20,-6,-16,-16,-6,-20,-29,-22,-11,-4,-8,-8,-4,-11,-22,-22,-16,3,2,2,3,-16,-22,-8,-10,15,21,21,15,-10,-8,1,28,31,44,44,31,28,1,72,106,-12,35,35,-12,106,72,0,0,0,0,0,0,0,0,-21,-16,-7,-8,-8,-7,-16,-21,-19,-12,-11,1,1,-11,-12,-19,-19,-7,-8,2,2,-8,-7,-19,1,0,22,14,14,22,0,1,-1,11,17,31,31,17,11,-1,-13,28,46,64,64,46,28,-13,-33,4,27,14,14,27,4,-33,-97,-30,-4,75,75,-4,-30,-97,6,-6,2,-2,-2,2,-6,6,-5,9,-6,-2,-2,-6,9,-5,1,-8,-5,-2,-2,-5,-8,1,3,-17,0,-6,-6,0,-17,3,-8,4,-1,19,19,-1,4,-8,-23,-5,15,11,11,15,-5,-23,-32,-29,-41,9,9,-41,-29,-32,-63,-52,-91,-75,-75,-91,-52,-63,-37,-19,-14,-5,-6,-14,-10,-30,-46,-41,-23,-20,-17,-13,-18,-51,-17,-20,-41,-28,-44,-40,-22,-30,-34,-44,-38,-52,-62,-43,-40,-19,-22,-19,-23,-8,-13,-14,-72,-40,-20,0,37,37,11,4,1,10,-1,13,8,89,9,6,-16,-3,33,26,25,75,-28,18,-50,-39,40,48,61,57,57,61,48,40,36,50,51,62,62,51,50,36,42,42,36,39,39,36,42,42,40,33,33,26,26,33,33,40,33,39,31,42,42,31,39,33,33,39,76,80,80,76,39,33,24,53,19,47,47,19,53,24,39,50,40,15,15,40,50,39,39,42,32,8,7,26,47,20,15,33,21,-5,3,10,37,34,14,-40,-47,-63,-61,-45,-35,-62,-86,-106,-68,-121,-61,-86,-47,-25,-112,23,-99,-112,-124,-103,-12,-128,-93,5,22,-12,-119,20,5,-107,-144,-17,-145,-114,-110,4,-110,-28,-110,-142,-36,-45,-31,-3,-18,-29,6,7,5,5,-9,-13,43,47,18,6,-2,-3,9,30,23,6,-16,7,-9,115,305,325,520,960,0,0,0,0,0,0,0,0,11,0,-4,0,0,-4,0,11,8,3,-13,-7,-7,-13,3,8,17,0,-8,-13,-13,-8,0,17,31,27,13,-6,-6,13,27,31,55,55,17,-1,-1,17,55,55,104,128,108,84,84,108,128,104,0,0,0,0,0,0,0,0,-23,-7,-9,29,29,-9,-7,-23,12,13,21,6,6,21,13,12,13,9,24,34,34,24,9,13,31,22,23,31,31,23,22,31,-4,33,30,32,32,30,33,-4,-28,8,5,6,6,5,8,-28,47,16,29,33,33,29,16,47,-81,-36,31,-49,-49,31,-36,-81,-23,-7,9,19,19,9,-7,-23,13,-4,14,14,14,14,-4,13,6,44,38,32,32,38,44,6,6,25,39,29,29,39,25,6,37,33,24,29,29,24,33,37,34,33,20,30,30,20,33,34,15,50,38,4,4,38,50,15,33,51,55,50,50,55,51,33,44,32,34,31,34,39,33,32,47,54,61,62,46,50,55,49,51,54,58,60,66,63,56,51,57,67,78,74,76,78,70,73,77,73,85,84,75,54,101,78,90,70,80,41,65,76,58,64,67,68,64,37,64,78,84,64,56,50,53,58,73,61,85,83,-16,13,19,28,28,19,13,-16,72,32,39,40,40,39,32,72,45,66,93,91,91,93,66,45,89,102,99,120,120,99,102,89,91,108,122,115,115,122,108,91,99,103,108,114,114,108,103,99,88,89,88,112,112,88,89,88,92,74,55,84,84,55,74,92,-81,-61,-49,-49,-54,-55,-61,-84,-38,-38,-16,-7,-11,-15,-29,-48,-28,10,8,8,12,-2,5,-31,7,28,27,45,19,20,7,-13,20,14,52,50,56,34,-5,31,53,28,10,46,79,6,29,48,60,24,97,58,58,29,101,23,-33,26,1,-21,10,-19,13,-61,4,5,1,7,-25,-7,55,4,34,12,10,44,64,117,153,7)))
EVAL_SCALE_MOB=100
EVAL_SCALE_KING=100
EVAL_SCALE_PAWNS=100
EVAL_SCALE_PASSED=100
EVAL_SCALE_SHELTER=100
VARIANT_PRESETS={'crazyhouse':(100,173,169,305,394),'atomic':(100,153,192,272,557)}
KOTH_STEP=40
CHECK_BONUS=120
PAWN_HASH={}
_EVAL_TYPE=chess.Board
_EVAL_VARIANT='chess'
_EVAL_EXTRAS=False
_EVAL_POCKETS=_EVAL_KOTH=_EVAL_CHECKS=False
def _build_material_tables(preset=None):
	global MG_W,EG_W,MG_B,EG_B,_POCKET_MG,_POCKET_EG,_PM,_PE
	def material(phase):return preset if preset is not None else tuple(W[f"MAT_{phase}[{s}]"]for s in'PNBRQ')
	def table(values,phase):
		rows=[None]
		for(symbol,material)in zip(_SYMBOLS[1:],(*values,0)):rows.append(tuple(material+W[f"PST_{phase}[{symbol}][{sq}]"]for sq in chess.SQUARE_NAMES))
		return tuple(rows)
	_POCKET_MG,_POCKET_EG=material('MG'),material('EG');MG_W,EG_W=table(_POCKET_MG,'MG'),table(_POCKET_EG,'EG');MG_B=(None,)+tuple(tuple(row[sq^56]for sq in chess.SQUARES)for row in MG_W[1:]);EG_B=(None,)+tuple(tuple(row[sq^56]for sq in chess.SQUARES)for row in EG_W[1:]);_PM=[None if not 0<c&7<7 else MG_W[c]if c<8 else tuple(-v for v in MG_B[c&7])for c in range(15)];_PE=[None if not 0<c&7<7 else EG_W[c]if c<8 else tuple(-v for v in EG_B[c&7])for c in range(15)]
def _build_eval_tables():global TEMPO,_DOUBLED,_ISOLATED,_BISHOP_PAIR;global _ROOK_OPEN,_ROOK_SEMI,_PASSED_MG,_PASSED_EG,_MOB_MG,_MOB_EG;global _SHELTER_PAWN,_SHELTER_OPEN,_CASTLE_RIGHTS,_UNDEVELOPED;_build_material_tables(VARIANT_PRESETS.get(_EVAL_VARIANT));_DOUBLED,_ISOLATED,_BISHOP_PAIR,_ROOK_OPEN,_ROOK_SEMI=((W[f"{name}_MG"],W[f"{name}_EG"])for name in('DOUBLED','ISOLATED','BISHOP_PAIR','ROOK_OPEN','ROOK_SEMI'));_PASSED_MG=(0,)+tuple(W[f"PASSED_MG[{r}]"]for r in range(1,7))+(0,);_PASSED_EG=(0,)+tuple(W[f"PASSED_EG[{r}]"]for r in range(1,7))+(0,);_MOB_MG=(0,0)+tuple(W[f"MOB_MG[{symbol}]"]for symbol in'NBRQ');_MOB_EG=(0,0)+tuple(W[f"MOB_EG[{symbol}]"]for symbol in'NBRQ');_SHELTER_PAWN,_SHELTER_OPEN=W['SHELTER_PAWN_MG'],W['SHELTER_OPEN_MG'];_CASTLE_RIGHTS,_UNDEVELOPED,TEMPO=W['CASTLE_RIGHTS_MG'],W['UNDEVELOPED_MG'],W['TEMPO'];PAWN_HASH.clear()
_build_eval_tables()
def _switch_eval(board):
	global _EVAL_TYPE,_EVAL_VARIANT,_EVAL_EXTRAS,_EVAL_POCKETS,_EVAL_KOTH,_EVAL_CHECKS;variant=board.uci_variant
	if VARIANT_PRESETS.get(variant)!=VARIANT_PRESETS.get(_EVAL_VARIANT):_build_material_tables(VARIANT_PRESETS.get(variant))
	_EVAL_TYPE,_EVAL_VARIANT=type(board),variant;_EVAL_POCKETS=hasattr(board,'pockets');_EVAL_KOTH=variant=='kingofthehill';_EVAL_CHECKS=variant=='3check';_EVAL_EXTRAS=_EVAL_POCKETS or _EVAL_KOTH or _EVAL_CHECKS
_CENTER_DISTANCE=tuple(min(chess.square_distance(sq,center)for center in(chess.D4,chess.E4,chess.D5,chess.E5))for sq in chess.SQUARES)
def _variant_terms(board):
	mg=eg=0
	if _EVAL_POCKETS:
		white,black=board.pockets[chess.WHITE],board.pockets[chess.BLACK]
		for(piece,mid,end)in zip(range(1,6),_POCKET_MG,_POCKET_EG):difference=white.count(piece)-black.count(piece);mg+=difference*mid;eg+=difference*end
	bonus=0
	if _EVAL_KOTH:
		wk,bk=board.king(chess.WHITE),board.king(chess.BLACK)
		if wk is not None and bk is not None:bonus+=KOTH_STEP*(_CENTER_DISTANCE[bk]-_CENTER_DISTANCE[wk])
	if _EVAL_CHECKS:remaining=board.remaining_checks;bonus+=CHECK_BONUS*(remaining[chess.BLACK]-remaining[chess.WHITE])
	return mg+bonus,eg+bonus
def _nfill(bits):bits|=bits<<8;bits|=bits<<16;return(bits|bits<<32)&_FULL
def _sfill(bits):bits|=bits>>8;bits|=bits>>16;return bits|bits>>32
def _adjacent(bits):return(bits&~_FILE_H)<<1|(bits&~_FILE_A)>>1
def _pawn_terms(wp,bp):
	key=wp,bp;saved=PAWN_HASH.get(key)
	if saved is not None:return saved
	wf,bf=_sfill(_nfill(wp)),_sfill(_nfill(bp));wfront,bfront=_nfill(wp<<8),_sfill(bp>>8);doubled=(wp&wfront).bit_count()-(bp&bfront).bit_count();isolated=(wp&~_adjacent(wf)).bit_count()-(bp&~_adjacent(bf)).bit_count();mg=doubled*_DOUBLED[0]+isolated*_ISOLATED[0];eg=doubled*_DOUBLED[1]+isolated*_ISOLATED[1];pmg=peg=0;wpass,bpass=wp&~(bfront|_adjacent(bfront)),bp&~(wfront|_adjacent(wfront))
	for sq in chess.scan_forward(wpass):rank=sq>>3;pmg+=_PASSED_MG[rank];peg+=_PASSED_EG[rank]
	for sq in chess.scan_forward(bpass):rank=7-(sq>>3);pmg-=_PASSED_MG[rank];peg-=_PASSED_EG[rank]
	wa=((wp&~_FILE_A)<<7|(wp&~_FILE_H)<<9)&_FULL;ba=(bp&~_FILE_A)>>9|(bp&~_FILE_H)>>7
	saved=mg,eg,pmg,peg,~(wf|bf)&_FULL,bf&~wf,wf&~bf,wpass,bpass,wa,ba
	if len(PAWN_HASH)>PAWN_HASH_MAX:PAWN_HASH.clear()
	PAWN_HASH[key]=saved;return saved
def _mobility(occupied,knights,bishops,rooks,queens,own,enemy_pawn_attacks,enemy_king):
	safe=~(own|enemy_pawn_attacks);zone=0 if enemy_king is None else _KA[enemy_king]|_SQ[enemy_king];attackers=units=union=0;bb=knights&own;knight=-4*bb.bit_count()
	while bb:
		sq=bb.bit_length()-1;bb^=_SQ[sq];attacks=_NA[sq];union|=attacks;knight+=(attacks&safe).bit_count();hits=attacks&zone
		if hits:attackers+=1;units+=2*hits.bit_count()
	bb=bishops&own;bishop=-6*bb.bit_count()
	while bb:
		sq=bb.bit_length()-1;bb^=_SQ[sq];attacks=_DA[sq][_DM[sq]&occupied];union|=attacks;bishop+=(attacks&safe).bit_count();hits=attacks&zone
		if hits:attackers+=1;units+=2*hits.bit_count()
	bb=rooks&own;rook=-6*bb.bit_count()
	while bb:
		sq=bb.bit_length()-1;bb^=_SQ[sq];attacks=_RQA[sq][occupied&_RQM[sq]];union|=attacks;rook+=(attacks&safe).bit_count();hits=attacks&zone
		if hits:attackers+=1;units+=3*hits.bit_count()
	bb=queens&own;queen=-12*bb.bit_count()
	while bb:
		sq=bb.bit_length()-1;bb^=_SQ[sq];attacks=_DA[sq][_DM[sq]&occupied]|_RQA[sq][occupied&_RQM[sq]];union|=attacks;queen+=(attacks&safe).bit_count();hits=attacks&zone
		if hits:attackers+=1;units+=5*hits.bit_count()
	mg=_MOB_MG[2]*knight+_MOB_MG[3]*bishop+_MOB_MG[4]*rook+_MOB_MG[5]*queen;eg=_MOB_EG[2]*knight+_MOB_EG[3]*bishop+_MOB_EG[4]*rook+_MOB_EG[5]*queen;king=min(500,units*units//4)if attackers>=2 else 0;return mg,eg,king,union
def _shelter_masks(color,sq):
	rank,file=sq>>3,sq&7
	if not(rank<=1 if color else rank>=6):return()
	step=1 if color else-1;front=chess.BB_RANKS[rank+step]|chess.BB_RANKS[rank+2*step];return tuple((front&chess.BB_FILES[f],chess.BB_FILES[f])for f in range(max(0,file-1),min(8,file+2)))
_SHELTER_MASKS=tuple(tuple(_shelter_masks(color,sq)for sq in chess.SQUARES)for color in(chess.BLACK,chess.WHITE))
_SHELTER_CACHE=tuple(tuple({} for _ in range(64)) for _ in range(2))
def _shelter(color,king,pawns):
	if king is None:return 0
	cache=_SHELTER_CACHE[color][king];value=cache.get(pawns)
	if value is not None:return value
	mg=0
	for(front,file)in _SHELTER_MASKS[color][king]:
		if pawns&front:mg+=_SHELTER_PAWN
		elif not pawns&file:mg+=_SHELTER_OPEN
	if len(cache)>128:cache.clear()
	cache[pawns]=mg
	return mg
def _threats(minors,majors,occ_w,occ_b,wa,ba,wu,bu,wk,bk):wka=0 if wk is None else _KA[wk];bka=0 if bk is None else _KA[bk];s=THREAT_MINOR*((minors&occ_b&wa).bit_count()-(minors&occ_w&ba).bit_count())+THREAT_MAJOR*((majors&occ_b&wa).bit_count()-(majors&occ_w&ba).bit_count());hang_w=(minors|majors)&occ_w&(ba|bu|bka)&~wa;hang_b=(minors|majors)&occ_b&(wa|wu|wka)&~ba;return s+HANGING*(hang_b.bit_count()-hang_w.bit_count())
_DIST=tuple(tuple(chess.square_distance(a,b) for b in range(64)) for a in range(64))
def _passer_king(wk,bk,wpass,bpass,occ_w,occ_b):
	if wk is None or bk is None:return 0
	eg=0
	for sq in chess.scan_forward(wpass):
		rank=sq>>3
		if rank<7:
			stop=sq+8
			if rank>2:eg+=(rank-2)*PASSER_KING*(5*_DIST[bk][stop]-3*_DIST[wk][stop])
			if occ_b>>stop&1:eg-=_PASSED_EG[rank]*EVAL_SCALE_PASSED//200
	for sq in chess.scan_forward(bpass):
		rank=7-(sq>>3)
		if rank<7:
			stop=sq-8
			if rank>2:eg-=(rank-2)*PASSER_KING*(5*_DIST[wk][stop]-3*_DIST[bk][stop])
			if occ_w>>stop&1:eg+=_PASSED_EG[rank]*EVAL_SCALE_PASSED//200
	return eg
def _shelter960(color,king,shelter,rights,pawns,own_pawns,enemy_heavy,own_rooks):
	extra=0
	if king is None:return shelter,extra
	file=king&7
	if rights and file in(3,4):shelter=shelter//2 if shelter>=0 else-(-shelter//2);extra+=CASTLE_CENTER*rights
	if enemy_heavy:
		for f in range(max(0,file-1),min(8,file+2)):
			fb=chess.BB_FILES[f]
			if not own_pawns&fb:extra-=KFILE_OPEN if not pawns&fb else KFILE_SEMI
	back=chess.BB_RANK_1 if color else chess.BB_RANK_8
	if not rights and _SQ[king]&back:
		if file in(1,2)and own_rooks&back&_SQ[king]-1&0x303030303030303:extra-=ROOK_TRAPPED
		if file in(5,6)and own_rooks&back&~((_SQ[king]<<1)-1)&0xc0c0c0c0c0c0c0c0:extra-=ROOK_TRAPPED
	return shelter,extra
def _corridor(king,rook):
	base=king&56;left=rook&7<king&7;kdest,rdest=base+(2 if left else 6),base+(3 if left else 5);mask=0
	for(a,b)in((king,kdest),(rook,rdest)):
		for sq in range(min(a,b),max(a,b)+1):mask|=1<<sq
	return mask&~(1<<king)&~(1<<rook)
_CORRIDOR={(k,r):_corridor(k,r)for base in(0,56)for k in range(base,base+8)for r in range(base,base+8)if k!=r}
def _can_win(own,pawns,knights,bishops,rooks,queens):n=(bishops&own).bit_count();return own&(pawns|rooks|queens)or n>=2 or n and knights&own
def _minor_mate(own,bishops,knights):b=bishops&own;return b&chess.BB_LIGHT_SQUARES and b&chess.BB_DARK_SQUARES or b and knights&own
def _mop_up(strong,lone,minor_bishops=0,knights=0):
	file,rank=lone&7,lone>>3;edge=max(3-file,file-4)+max(3-rank,rank-4)
	if USE_MOPUP2:
		if minor_bishops and knights and not(minor_bishops&chess.BB_LIGHT_SQUARES and minor_bishops&chess.BB_DARK_SQUARES):corners=(7,56)if minor_bishops&chess.BB_LIGHT_SQUARES else(0,63);near=min(chess.square_distance(lone,q)for q in corners);return 400+MOPUP_EDGE*edge+MOPUP_CORNER*(7-near)-MOPUP_DIST*chess.square_distance(strong,lone)
		return 400+MOPUP_EDGE*edge-MOPUP_DIST*chess.square_distance(strong,lone)
	return 400+22*edge-14*chess.square_distance(strong,lone)
def _endgame(score,clock,pieces,wk,bk,white,black):
	pawns,knights,bishops,rooks,queens=pieces[:5]
	if clock<=20 and pawns&white and pawns&black:return score
	if score and not _can_win(white if score>0 else black,pawns,knights,bishops,rooks,queens):score=0
	mop=False
	if wk is not None and bk is not None:
		majors=rooks|queens
		if black==chess.BB_SQUARES[bk]and(white&majors or USE_MOPUP2 and _minor_mate(white,bishops,knights)):score+=_mop_up(wk,bk,bishops&white if USE_MOPUP2 and not white&majors else 0,knights&white);mop=True
		if white==chess.BB_SQUARES[wk]and(black&majors or USE_MOPUP2 and _minor_mate(black,bishops,knights)):score-=_mop_up(bk,wk,bishops&black if USE_MOPUP2 and not black&majors else 0,knights&black);mop=True
	if not mop and wk is not None and bk is not None:
		for strong,weak,sk,lk,sign in((white,black,wk,bk,1),(black,white,bk,wk,-1)):
			if weak&(pawns|rooks|queens) or ((knights|bishops)&weak).bit_count()!=1 or not strong&(rooks|queens):continue
			if 3*((knights|bishops)&strong).bit_count()+5*(rooks&strong).bit_count()+9*(queens&strong).bit_count()<8:continue
			file,rank=lk&7,lk>>3;edge=max(3-file,file-4)+max(3-rank,rank-4)
			score+=sign*(MOPUP_EDGE*edge-MOPUP_DIST*chess.square_distance(sk,lk));mop=True;break
	if clock>20 and not(mop and USE_MOPUP2):s=score*(120-clock);score=s//100 if s>=0 else-(-s//100)
	return score
def _psq_sums(pieces,occ_w,occ_b):
	mg=eg=0
	for(pt,bb_all)in enumerate(pieces,1):
		tm,te=MG_W[pt],EG_W[pt];bb=bb_all&occ_w
		while bb:lsb=bb&-bb;sq=lsb.bit_length()-1;mg+=tm[sq];eg+=te[sq];bb^=lsb
		tm,te=MG_B[pt],EG_B[pt];bb=bb_all&occ_b
		while bb:lsb=bb&-bb;sq=lsb.bit_length()-1;mg-=tm[sq];eg-=te[sq];bb^=lsb
	return mg,eg
def evaluate(board):
	if type(board)is Core:occ_w,occ_b=board.occ;pieces=board.t[1:];mg,eg=board.mg,board.eg;rights,clock,white=board.castle,board.half,not board.side
	else:
		if type(board)is not _EVAL_TYPE:_switch_eval(board)
		occ_w=board.occupied_co[chess.WHITE];occ_b=board.occupied_co[chess.BLACK];pieces=board.pawns,board.knights,board.bishops,board.rooks,board.queens,board.kings;rights,clock,white=board.castling_rights,board.halfmove_clock,board.turn;mg,eg=_psq_sums(pieces,occ_w,occ_b)
	pawns,knights,bishops,rooks,queens,kings=pieces;occupied=occ_w|occ_b;wk=(kings&occ_w).bit_length()-1;bk=(kings&occ_b).bit_length()-1
	if wk<0:wk=None
	if bk<0:bk=None
	if USE_EVAL_A4 or USE_EVAL_A5 or USE_EVAL_A6 or USE_EVAL_A7:
		wp,bp=pawns&occ_w,pawns&occ_b
		if USE_EVAL_A4 or USE_EVAL_A7 or USE_EVAL_A5:
			pawn_mg,pawn_eg,pass_mg,pass_eg,open_files,semi_w,semi_b,wpass,bpass,wa,ba=_pawn_terms(wp,bp)
			if USE_EVAL_A4:mg+=pawn_mg+pass_mg;eg+=pawn_eg+pass_eg
			if USE_EVAL_A7:
				pair=((bishops&occ_w).bit_count()>=2)-((bishops&occ_b).bit_count()>=2);rooks_w,rooks_b=rooks&occ_w,rooks&occ_b;open_count=(rooks_w&open_files).bit_count()-(rooks_b&open_files).bit_count();semi_count=(rooks_w&semi_w).bit_count()-(rooks_b&semi_b).bit_count();minors=knights|bishops;back=(minors&occ_w&chess.BB_RANK_1).bit_count()-(minors&occ_b&chess.BB_RANK_8).bit_count();mg+=pair*_BISHOP_PAIR[0]+open_count*_ROOK_OPEN[0]+semi_count*_ROOK_SEMI[0];mg+=back*_UNDEVELOPED
				if USE_DEVDEF:
					ph=knights.bit_count()+bishops.bit_count()+2*rooks.bit_count()+4*queens.bit_count()
					if ph>=16:
						dev_w=(minors&occ_w&~chess.BB_RANK_1).bit_count();dev_b=(minors&occ_b&~chess.BB_RANK_8).bit_count();d=dev_b-dev_w
						if d>=2:mg-=DEVDEF*d*d
						elif d<=-2:mg+=DEVDEF*d*d
				eg+=pair*_BISHOP_PAIR[1]+open_count*_ROOK_OPEN[1]+semi_count*_ROOK_SEMI[1]
		if USE_EVAL_A5 or USE_EVAL_A6:
			if USE_EVAL_A5:
				wm,we,wka,wu=_mobility(occupied,knights,bishops,rooks,queens,occ_w,ba,bk);bm,be,bka,bu=_mobility(occupied,knights,bishops,rooks,queens,occ_b,wa,wk);mg+=(wm-bm)+(wka-bka);eg+=(we-be)
				if USE_THREATS:t=_threats(knights|bishops,rooks|queens,occ_w,occ_b,wa,ba,wu,bu,wk,bk);mg+=t;eg+=t
			if USE_EVAL_A6:
				ws,bs=_shelter(chess.WHITE,wk,wp),_shelter(chess.BLACK,bk,bp);wr,br=((rights&255).bit_count(),(rights>>56).bit_count()) if rights else (0,0)
				if USE_CORRIDOR and rights:
					for r in chess.scan_forward(rights&(chess.BB_RANK_1|chess.BB_RANK_8)):
						k=wk if r<8 else bk
						if k is not None and k>>3==r>>3 and k!=r:n=(occupied&_CORRIDOR[k,r]).bit_count();mg-=CORRIDOR_BLOCK*n if r<8 else-CORRIDOR_BLOCK*n
				if USE_SHELTER960:ws,wr2=_shelter960(chess.WHITE,wk,ws,wr,wp|bp,wp,bool((rooks|queens)&occ_b),rooks&occ_w);bs,br2=_shelter960(chess.BLACK,bk,bs,br,wp|bp,bp,bool((rooks|queens)&occ_w),rooks&occ_b);mg+=wr2-br2
				if _LONG and queens and wk is not None and bk is not None:
					if queens&occ_w:
						mg+=14*(_KA[bk]&wa).bit_count()+4*(_KA[bk]&wu&~ba).bit_count()
						mg+=3*((_DA[bk][occupied&_DM[bk]]|_RQA[bk][occupied&_RQM[bk]]).bit_count()-8)
					if queens&occ_b:
						mg-=14*(_KA[wk]&ba).bit_count()+4*(_KA[wk]&bu&~wa).bit_count()
						mg-=3*((_DA[wk][occupied&_DM[wk]]|_RQA[wk][occupied&_RQM[wk]]).bit_count()-8)
				mg+=(ws-bs);mg+=_CASTLE_RIGHTS*(wr-br)
		if USE_PASSER_KING and USE_EVAL_A4 and(wpass or bpass):eg+=_passer_king(wk,bk,wpass,bpass,occ_w,occ_b)
	phase=knights.bit_count()+bishops.bit_count()+2*rooks.bit_count()+4*queens.bit_count()
	if phase>24:phase=24
	s=mg*phase+eg*(24-phase);score=s//24 if s>=0 else-(-s//24)
	if USE_EVAL_A8 and (clock>20 or not wp or not bp):score=_endgame(score,clock,pieces,wk,bk,occ_w,occ_b)
	if _EVAL_EXTRAS and type(board)is not Core:mg,eg=_variant_terms(board);extra=mg*phase+eg*(24-phase);score+=extra//24 if extra>=0 else-(-extra//24)
	return(score if white else-score)+TEMPO
LAST_INFO={}
class OutOfTime(Exception):0
_clock=time.perf_counter
TT=[None]*TT_SIZE
GEN=0
NODES=0
HARD=.0
_CAP=1<<62
_CHK=0
_SEEN=[.0,.0]
KILLERS=[[0,0]for _ in range(MAX_PLY)]
HISTORY=[[[0]*64 for _ in range(64)]for _ in(0,1)]
REP=set()
_CONT=[CONTEMPT]
LAST_ROOT_SCORE=None
_GUARD=[.0]
_PANIC=[.0,.0,False]
MTP=[0]*(MAX_PLY+2)
MT_FIRES=[0]
PATH=[]
ROOT_SCORES={}
TT_EVAL_CHECKED=[0]
STATIC=[0]*(MAX_PLY+1)
LMR=[]
def _tick():
	global _CHK
	if NODES>=_CAP:raise OutOfTime
	t=_clock()
	if t>HARD:_SEEN[1]=t;raise OutOfTime
	left=HARD-t;batch=USE_CLOCK_BATCH and left>CLOCK_NEAR and left>2*(t-_SEEN[0]);_SEEN[0]=t;_CHK=min(NODES+((CLOCK_BATCH if STANDARD else 32) if batch else 1),_CAP)
def on_options_changed():
	global LMR,TT_SIZE,TT_MASK,TT;LMR=[[int(LMR_BASE+math.log(d)*math.log(m)/LMR_DIV)if d and m else 0 for m in range(64)]for d in range(64)]
	if 1<<TT_BITS!=TT_SIZE:TT_SIZE=1<<TT_BITS;TT_MASK=TT_SIZE-1;TT=[None]*TT_SIZE
on_options_changed()
USE_CORE=True
_PA=chess.BB_PAWN_ATTACKS[chess.WHITE],chess.BB_PAWN_ATTACKS[chess.BLACK]
_BETWEEN=[[chess.between(a,b)for b in range(64)]for a in range(64)]
_R1,_R8=chess.BB_RANK_1,chess.BB_RANK_8
_ZR=random.Random(960)
Z_PC=[[_ZR.getrandbits(64)for _ in range(64)]for _ in range(16)]
Z_CASTLE=[_ZR.getrandbits(64)for _ in range(64)]
Z_EP=[_ZR.getrandbits(64)for _ in range(8)]
Z_SIDE=_ZR.getrandbits(64)
def _batt(s,occ):return _DA[s][occ&_DM[s]]
def _ratt(s,occ):return _RQA[s][occ&_RQM[s]]
class Core:
	__slots__='bb','t','occ','box','side','castle','ep','half','key','mg','eg','stack'
	def __init__(self,board):
		self.bb=[[0]*7,[0]*7];self.t=[0]*7;self.occ=[0,0];self.box=[0]*64
		for(s,p)in board.piece_map().items():c=0 if p.color else 1;self.bb[c][p.piece_type]|=_SQ[s];self.t[p.piece_type]|=_SQ[s];self.occ[c]|=_SQ[s];self.box[s]=c*8+p.piece_type
		self.side=0 if board.turn else 1;self.castle=board.clean_castling_rights();self.ep=board.ep_square if board.ep_square is not None and board.has_legal_en_passant()else-1;self.half=board.halfmove_clock;self.stack=[];self.mg,self.eg=_psq_sums(self.t[1:],self.occ[0],self.occ[1]);k=0
		for s in range(64):
			if self.box[s]:k^=Z_PC[self.box[s]][s]
		for s in chess.scan_forward(self.castle):k^=Z_CASTLE[s]
		if self.ep>=0:k^=Z_EP[self.ep&7]
		self.key=k^(Z_SIDE if self.side else 0)
	def attackers(self,by,s,occ):b=self.bb[by];return(_NA[s]&b[2]|_KA[s]&b[6]|_PA[by^1][s]&b[1]|_DA[s][occ&_DM[s]]&(b[3]|b[5])|_RQA[s][occ&_RQM[s]]&(b[4]|b[5]))&occ
	def attacked(self,s,by):
		b=self.bb[by]
		if _NA[s]&b[2]or _KA[s]&b[6]or _PA[by^1][s]&b[1]:return True
		occ=self.occ[0]|self.occ[1];x=b[3]|b[5]
		if x and _DA[s][occ&_DM[s]]&x:return True
		x=b[4]|b[5];return bool(x and _RQA[s][occ&_RQM[s]]&x)
	def pins(self,side,k):
		ob=self.bb[side^1];sliders=_RQA[k][0]&(ob[4]|ob[5])|_DA[k][0]&(ob[3]|ob[5])
		if not sliders:return 0
		occ=self.occ[0]|self.occ[1];out=0
		while sliders:
			s=sliders.bit_length()-1;sliders^=_SQ[s]
			btw=_BETWEEN[k][s]&occ
			if btw and not btw&btw-1:out|=btw
		return out
	def ksq(self,c):return self.bb[c][6].bit_length()-1
	def in_check(self):c=self.side;return self.attacked(self.bb[c][6].bit_length()-1,c^1)
	def gen(self,captures_only=False,checked_king=None):
		c=self.side;o=c^1;b=self.bb[c];own,opp=self.occ[c],self.occ[o];occ=own|opp;out=[];ap=out.append;tgt=opp if captures_only else~own;piece_targets=tgt
		if checked_king is not None:
			checkers=self.attackers(o,checked_king,occ)
			if checkers&checkers-1:piece_targets=0
			else:checker=checkers.bit_length()-1;piece_targets=(checkers|_BETWEEN[checked_king][checker])&tgt
		pawns=b[1]
		if c==0:one=pawns<<8&~occ;two=(one&chess.BB_RANK_3)<<8&~occ;prom,step=_R8,8
		else:one=pawns>>8&~occ;two=(one&chess.BB_RANK_6)>>8&~occ;prom,step=_R1,-8
		if checked_king is not None:one&=piece_targets;two&=piece_targets;opp&=piece_targets
		for(att,d)in((((pawns&~_FILE_A)<<7 if c==0 else(pawns&~_FILE_A)>>9)&opp,7 if c==0 else-9),(((pawns&~_FILE_H)<<9 if c==0 else(pawns&~_FILE_H)>>7)&opp,9 if c==0 else-7)):
			while att:
				al=att&-att;t=al.bit_length()-1;att^=al;f=t-d
				if al&prom:
					for pr in(5,4,3,2):ap(f|t<<6|pr<<12)
				else:ap(f|t<<6)
		ep=self.ep
		if ep>=0:
			for f in chess.scan_forward(_PA[c^1][ep]&pawns):ap(f|ep<<6|65536)
		m=one&prom if captures_only else one
		while m:
			l=m&-m;t=l.bit_length()-1;m^=l;f=t-step
			if l&prom:
				if captures_only:ap(f|t<<6|20480)
				else:
					for pr in(5,4,3,2):ap(f|t<<6|pr<<12)
			else:ap(f|t<<6)
		if not captures_only:
			while two:l=two&-two;t=l.bit_length()-1;two^=l;ap(t-2*step|t<<6|98304)
		for pt in(2,3,4,5,6):
			pcs=b[pt]
			while pcs:
				l=pcs&-pcs;f=l.bit_length()-1;pcs^=l
				if pt==2:a=_NA[f]
				elif pt==3:a=_DA[f][occ&_DM[f]]
				elif pt==4:a=_RQA[f][occ&_RQM[f]]
				elif pt==5:a=_DA[f][occ&_DM[f]]|_RQA[f][occ&_RQM[f]]
				else:a=_KA[f]
				a&=tgt if pt==6 else piece_targets
				while a:al=a&-a;a^=al;ap(f|al.bit_length()-1<<6)
		if checked_king is None and not captures_only and self.castle&(_R1 if c==0 else _R8):self._castles(ap,c,occ)
		return out
	def _castles(self,ap,c,occ):
		back=_R1 if c==0 else _R8;k=self.ksq(c)
		if not _SQ[k]&back:return
		o=c^1
		if self.attacked(k,o):return
		base=56*c;b=self.bb[o]
		for r in chess.scan_forward(self.castle&back):
			kd,rd=(base+2,base+3)if r<k else(base+6,base+5)
			if(_BETWEEN[k][kd]|_SQ[kd]|_BETWEEN[r][rd]|_SQ[rd])&~(_SQ[k]|_SQ[r])&occ:continue
			occ2=occ&~_SQ[r]&~_SQ[k]
			for s in chess.scan_forward(_BETWEEN[k][kd]|_SQ[kd]):
				if _NA[s]&b[2]or _KA[s]&b[6]or _PA[c][s]&b[1]or _DA[s][occ2&_DM[s]]&(b[3]|b[5])or _RQA[s][occ2&_RQM[s]]&(b[4]|b[5]):break
			else:ap(k|r<<6|32768)
	def make(self,m):
		c=self.side;o=c^1;f=m&63;t=m>>6&63;flag=m>>15;box,bb,occ,tt=self.box,self.bb,self.occ,self.t;key,mg,eg=self.key,self.mg,self.eg;pc=box[f];pt=pc&7;cap=0 if flag==1 else box[t-8 if c==0 else t+8]if flag==2 else box[t];self.stack.append((m,self.castle,self.ep,self.half,key,cap,mg,eg))
		if self.ep>=0:key^=Z_EP[self.ep&7];self.ep=-1
		if flag==1:base=56*c;kd,rd=(base+2,base+3)if t<f else(base+6,base+5);rc=c*8+4;bb[c][6]=bb[c][6]&~_SQ[f]|_SQ[kd];bb[c][4]=bb[c][4]&~_SQ[t]|_SQ[rd];tt[6]=tt[6]&~_SQ[f]|_SQ[kd];tt[4]=tt[4]&~_SQ[t]|_SQ[rd];occ[c]=occ[c]&~(_SQ[f]|_SQ[t])|_SQ[kd]|_SQ[rd];box[f]=box[t]=0;box[kd]=pc;box[rd]=rc;key^=Z_PC[pc][f]^Z_PC[pc][kd]^Z_PC[rc][t]^Z_PC[rc][rd];mg+=_PM[pc][kd]-_PM[pc][f]+_PM[rc][rd]-_PM[rc][t];eg+=_PE[pc][kd]-_PE[pc][f]+_PE[rc][rd]-_PE[rc][t];self.half+=1
		else:
			if cap:cs=t if flag!=2 else t-8 if c==0 else t+8;ct=cap&7;bb[o][ct]^=_SQ[cs];tt[ct]^=_SQ[cs];occ[o]^=_SQ[cs];box[cs]=0;key^=Z_PC[cap][cs];mg-=_PM[cap][cs];eg-=_PE[cap][cs]
			if m&28672:
				bb[c][pt]^=_SQ[f];tt[pt]^=_SQ[f];occ[c]^=_SQ[f]|_SQ[t];box[f]=0;promo=m>>12&7;npc=c*8+promo if promo else pc;np=npc&7;bb[c][np]|=_SQ[t];tt[np]|=_SQ[t];box[t]=npc;key^=Z_PC[pc][f]^Z_PC[npc][t];mg+=_PM[npc][t]-_PM[pc][f];eg+=_PE[npc][t]-_PE[pc][f]
			else:
				mask=_SQ[f]|_SQ[t];bb[c][pt]^=mask;tt[pt]^=mask;occ[c]^=mask;box[f]=0;box[t]=pc
				key^=Z_PC[pc][f]^Z_PC[pc][t];mg+=_PM[pc][t]-_PM[pc][f];eg+=_PE[pc][t]-_PE[pc][f]
			if flag==3:
				es=f+t>>1
				if _PA[c][es]&bb[o][1]:self.ep=es;key^=Z_EP[es&7]
			self.half=0 if pt==1 or cap else self.half+1
		cr=self.castle
		if cr:
			new=cr&~(_SQ[f]|_SQ[t])
			if pt==6:new&=~(_R1 if c==0 else _R8)
			if new!=cr:
				for s in chess.scan_forward(cr^new):key^=Z_CASTLE[s]
				self.castle=new
		self.side=o;self.key=key^Z_SIDE;self.mg,self.eg=mg,eg
	def make_null(self):
		self.stack.append((0,self.castle,self.ep,self.half,self.key,0,self.mg,self.eg))
		if self.ep>=0:self.key^=Z_EP[self.ep&7];self.ep=-1
		self.half+=1;self.side^=1;self.key^=Z_SIDE
	def unmake(self):
		m,castle,ep,half,key,cap,mg,eg=self.stack.pop();self.side^=1;self.castle,self.ep,self.half,self.key,self.mg,self.eg=castle,ep,half,key,mg,eg
		if not m:return
		c=self.side;f=m&63;t=m>>6&63;flag=m>>15;box,bb,occ,tt=self.box,self.bb,self.occ,self.t
		if flag==1:base=56*c;kd,rd=(base+2,base+3)if t<f else(base+6,base+5);bb[c][6]=bb[c][6]&~_SQ[kd]|_SQ[f];bb[c][4]=bb[c][4]&~_SQ[rd]|_SQ[t];tt[6]=tt[6]&~_SQ[kd]|_SQ[f];tt[4]=tt[4]&~_SQ[rd]|_SQ[t];occ[c]=occ[c]&~(_SQ[kd]|_SQ[rd])|_SQ[f]|_SQ[t];box[kd]=box[rd]=0;box[f]=c*8+6;box[t]=c*8+4;return
		np=box[t]&7
		mask=_SQ[t]|_SQ[f]
		if m>>12&7:bb[c][np]^=_SQ[t];tt[np]^=_SQ[t];bb[c][1]|=_SQ[f];tt[1]|=_SQ[f];box[f]=c*8+1
		else:bb[c][np]^=mask;tt[np]^=mask;box[f]=box[t]
		occ[c]^=mask;box[t]=0
		if cap:cs=t if flag!=2 else t-8 if c==0 else t+8;ct=cap&7;bb[c^1][ct]|=_SQ[cs];tt[ct]|=_SQ[cs];occ[c^1]|=_SQ[cs];box[cs]=cap
	def any_legal(self,checked_king=None):
		c=self.side
		for m in self.gen(checked_king=checked_king):
			self.make(m);ok=not self.attacked(self.bb[c][6].bit_length()-1,c^1);self.unmake()
			if ok:return True
		return False
	def legal(self):
		out=[];c=self.side
		for m in self.gen():
			self.make(m)
			if not self.attacked(self.bb[c][6].bit_length()-1,c^1):out.append(m)
			self.unmake()
		return out
def _key_std(b):p,n,bi,r,q,k,w=b.pawns,b.knights,b.bishops,b.rooks,b.queens,b.kings,b.occupied_co[chess.WHITE];top=p>>61|n>>61<<3|bi>>61<<6|r>>61<<9|q>>61<<12|k>>61<<15|w>>61<<18;return hash((p,n,bi,r,q,k,w,top,b.turn,b.clean_castling_rights(),b.ep_square if b.has_legal_en_passant()else 64))
def _key_any(b):
	# Keep variant state, including remaining checks and pocket contents.
	return hash((b._transposition_key(),b.occupied>>60,b.pawns>>60,b.occupied_co[0]>>60))
def _search_key(board,key):
	if board.halfmove_clock>20 or board.ply()>=176:
		return hash((key,board.halfmove_clock,board.ply()))
	return key
_PRIOR={}
def _repeat(key):
	return (key in REP or key in PATH) and _PRIOR.get(key,0)+PATH.count(key)>=2
KEY=_key_std
STANDARD=True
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
	if type(board)is chess.Board:return(1,1,1)
	for cls,name in((chess.variant.SuicideBoard,'suicide'),(chess.variant.AtomicBoard,'atomic'),(chess.variant.CrazyhouseBoard,'crazyhouse')):
		if isinstance(board,cls):return VAR_POLICY.get(name,VAR_OTHER)
	return VAR_POLICY.get(board.uci_variant,VAR_OTHER)
def _var_danger(board,m):
	# Rule-agnostic: does the move give check or end the game under this board's own rules?
	board.push(m)
	try:return board.is_check()or board.is_variant_end()
	finally:board.pop()
def _atomic_gain(board,m):
	# Material swing for the mover after an atomic capture: victim + exploded enemy non-pawns
	# - capturer - exploded own non-pawns. MATE_BOUND when the enemy king is in the blast.
	to=m.to_square;them=board.occupied_co[not board.turn];ring=chess.BB_KING_ATTACKS[to]&board.occupied&~board.pawns
	if ring&board.kings&them:return MATE_BOUND
	g=_AV[1]if board.is_en_passant(m)else _AV[board.piece_type_at(to)or 0]
	g-=_AV[m.promotion or board.piece_type_at(m.from_square)]
	for sq in chess.scan_forward(ring&~board.kings):
		v=_AV[board.piece_type_at(sq)];g+=v if them>>sq&1 else-v
	return g
def enc(m):return m.from_square|m.to_square<<6|(m.promotion or 0)<<12|(m.drop or 0)<<15
def dec(x):return chess.Move(x&63,x>>6&63,x>>12&7 or None,x>>15&7 or None)
def to_tt(s,ply):return s+ply if s>=MATE_BOUND else s-ply if s<=-MATE_BOUND else s
def from_tt(s,ply):return s-ply if s>=MATE_BOUND else s+ply if s<=-MATE_BOUND else s
def draw_score(ply):c=_CONT[0]if USE_WINCONT else CONTEMPT;return-c if ply%2==0 else c
def terminal_score(board,ply):
	outcome=board.outcome()
	if outcome is None or outcome.winner is None:return draw_score(ply)
	return MATE-ply if outcome.winner==board.turn else ply-MATE
def _insufficient(board):
	if STANDARD and board.pawns|board.rooks|board.queens:return False
	return board.is_insufficient_material()
def _hist_add(table,m,bonus):row=table[m.from_square];h=row[m.to_square];row[m.to_square]=h+bonus-h*abs(bonus)//16384
def see(board,m):
	to=m.to_square;occ=board.occupied^chess.BB_SQUARES[m.from_square]
	if board.is_en_passant(m):victim=SEE_VAL[chess.PAWN];occ^=chess.BB_SQUARES[to-8 if board.turn else to+8]
	else:victim=SEE_VAL[board.piece_type_at(to)or 0]
	gain=[victim+(SEE_VAL[m.promotion]-SEE_VAL[chess.PAWN]if m.promotion else 0)];on_square=SEE_VAL[m.promotion or board.piece_type_at(m.from_square)];side=not board.turn
	while True:
		att=board.attackers_mask(side,to,occ)&occ
		if not att:break
		for pt in range(1,7):
			bb=att&board.pieces_mask(pt,side)
			if bb:break
		gain.append(on_square-gain[-1]);on_square=SEE_VAL[pt];occ^=bb&-bb;side=not side
	for i in range(len(gain)-1,0,-1):gain[i-1]=-max(-gain[i-1],gain[i])
	return gain[0]
def check_info(board):
	us=board.turn;ksq=board.king(not us);occ=board.occupied;diag=chess.BB_DIAG_ATTACKS[ksq][chess.BB_DIAG_MASKS[ksq]&occ];orth=chess.BB_RANK_ATTACKS[ksq][chess.BB_RANK_MASKS[ksq]&occ]|chess.BB_FILE_ATTACKS[ksq][chess.BB_FILE_MASKS[ksq]&occ];squares=0,chess.BB_PAWN_ATTACKS[not us][ksq],chess.BB_KNIGHT_ATTACKS[ksq],diag,orth,diag|orth,0;ours=board.occupied_co[us];snipers=ours&((chess.BB_RANK_ATTACKS[ksq][0]|chess.BB_FILE_ATTACKS[ksq][0])&(board.rooks|board.queens)|chess.BB_DIAG_ATTACKS[ksq][0]&(board.bishops|board.queens));blockers=0
	while snipers:
		b=snipers&-snipers;snipers^=b;between=chess.between(ksq,b.bit_length()-1)&occ
		if between and not between&between-1 and between&ours:blockers|=between
	return ksq,squares,blockers
def gives_check(board,m,info):
	ksq,squares,blockers=info;frm,to=m.from_square,m.to_square;pt=board.piece_type_at(frm)
	if m.promotion or pt==chess.KING and board.is_castling(m)or pt==chess.PAWN and to==board.ep_square:return board.gives_check(m)
	if squares[pt]&chess.BB_SQUARES[to]:return True
	return bool(blockers&chess.BB_SQUARES[frm]and not chess.ray(ksq,frm)&chess.BB_SQUARES[to])
def order_moves(board,moves,ply):
	k1,k2=KILLERS[ply];hist=HISTORY[board.turn];piece_type_at=board.piece_type_at;is_capture=board.is_capture;scored=[]
	for m in moves:
		if is_capture(m):
			if ATOMIC:g=_atomic_gain(board,m);s=3000000 if g>=MATE_BOUND else 2000000+g if g>=0 else g-1000000
			else:
				victim=piece_type_at(m.to_square)or chess.PAWN;attacker=m.drop or piece_type_at(m.from_square);s=10*SEE_VAL[victim]-SEE_VAL[attacker]
				if USE_SEE and(STANDARD or VF[2])and SEE_VAL[attacker]>SEE_VAL[victim]and see(board,m)<0:s-=1000000
				else:s+=2000000
		elif m.promotion==chess.QUEEN:s=1900000
		else:
			e=enc(m)
			if e==k1:s=1000000
			elif e==k2:s=990000
			else:s=hist[m.from_square][m.to_square]
		scored.append((s,m))
	scored.sort(key=itemgetter(0),reverse=True);return[m for(_,m)in scored]
def qsearch(board,alpha,beta,ply,qply=0):
	if not STANDARD and board.is_variant_end():return terminal_score(board,ply)
	if board.halfmove_clock>=100 or board.ply()>=200:return terminal_score(board,ply)
	if not USE_QS_TT:return _qs(board,alpha,beta,ply,qply)
	key=_search_key(board,KEY(board));slot=key&TT_MASK;entry=TT[slot];ttm=0
	if entry is not None and entry[0]==key:
		ttm=entry[4];s=from_tt(entry[3],ply);flag=entry[2]
		if flag==EXACT or flag==LOWER and s>=beta or flag==UPPER and s<=alpha:return s
	info=[0,False];best=_qs(board,alpha,beta,ply,qply,info,ttm);flag=LOWER if best>=beta else EXACT if best>alpha else UPPER;score=best
	if info[1]:
		if flag==UPPER:score=alpha
		elif flag==EXACT:flag=LOWER
	old=TT[slot]
	if old is None or old[1]<=0:TT[slot]=key,0,flag,to_tt(score,ply),info[0],GEN,None
	return best
def _qs(board,alpha,beta,ply,qply=0,info=None,ttm=0):
	global NODES;NODES+=1
	if NODES>=_CHK:_tick()
	if _insufficient(board):return draw_score(ply)
	if ply>=MAX_PLY-1:return evaluate(board)
	if board.is_check():
		moves=list(board.legal_moves)
		if not moves:return terminal_score(board,ply)
		best=-INF;moves=order_moves(board,moves,ply)
		if ttm:moves.sort(key=lambda m:enc(m)!=ttm)
		for m in moves:
			board.push(m)
			try:s=-qsearch(board,-beta,-alpha,ply+1,qply+1)
			finally:board.pop()
			if s>best:
				best=s
				if info is not None:info[0]=enc(m)
				if s>alpha:
					alpha=s
					if alpha>=beta:break
		return best
	stand=evaluate(board)
	if stand>=beta:return stand
	if stand>alpha:alpha=stand
	best=stand;turn=board.turn;piece_type_at=board.piece_type_at;moves=list(board.generate_pseudo_legal_captures());promo_from=board.pawns&board.occupied_co[turn]&(chess.BB_RANK_7 if turn else chess.BB_RANK_2)
	if promo_from:
		for m in board.generate_legal_moves(from_mask=promo_from):
			if m.promotion==chess.QUEEN and not board.is_capture(m):moves.append(m)
	if not moves and not(USE_QS_CHECKS and qply==0 and STANDARD):
		if info is not None and USE_QS_CHECKS and STANDARD:info[1]=True
		return best
	scored=[]
	for m in moves:
		capture=board.is_capture(m);victim=SEE_VAL[piece_type_at(m.to_square)or chess.PAWN]if capture else 0;attacker=SEE_VAL[piece_type_at(m.from_square)];s=10*victim-attacker+(9000 if m.promotion else 0)
		if ATOMIC and capture:
			victim=_atomic_gain(board,m);attacker=0
			if victim>=MATE_BOUND:victim=INF
			s=10*victim+(9000 if m.promotion else 0)
		if ttm and enc(m)==ttm:s+=100000
		scored.append((s,victim,attacker,capture,m))
	scored.sort(key=itemgetter(0),reverse=True);king=blockers=None
	for(_,victim,attacker,capture,m)in scored:
		if not m.promotion and stand+victim+DELTA_MARGIN<alpha:
			if info is not None:info[1]=True
			continue
		if USE_SEE and(STANDARD or VF[2])and capture and attacker>victim and see(board,m)<0:
			if info is not None:info[1]=True
			continue
		if capture:
			if not STANDARD:
				if not board.is_legal(m):continue
			else:
				if king is None:king=board.king(turn);blockers=board._slider_blockers(king)
				if not board._is_safe(king,blockers,m):continue
		board.push(m)
		try:s=-qsearch(board,-beta,-alpha,ply+1,qply+1)
		finally:board.pop()
		if s>=beta:
			if info is not None:info[0]=enc(m)
			return s
		if s>best:
			best=s
			if info is not None:info[0]=enc(m)
			if s>alpha:alpha=s
	if info is not None and USE_QS_CHECKS and STANDARD and not(qply==0 and stand+QS_CHECK_MARGIN>=alpha):info[1]=True
	if USE_QS_CHECKS and qply==0 and STANDARD and stand+QS_CHECK_MARGIN>=alpha:
		cinfo=check_info(board);checks=(m for m in board.generate_legal_moves(board.occupied_co[turn],~board.occupied)if not m.promotion and not board.is_en_passant(m)and gives_check(board,m,cinfo))
		for m in checks:
			if QS_CHECK_SEE and see(board,m)<0:
				if info is not None:info[1]=True
				continue
			board.push(m)
			try:s=-qsearch(board,-beta,-alpha,ply+1,qply+1)
			finally:board.pop()
			if s>=beta:
				if info is not None:info[0]=enc(m)
				return s
			if s>best:
				best=s
				if info is not None:info[0]=enc(m)
				if s>alpha:alpha=s
	return best
def negamax(board,depth,alpha,beta,ply,pv):
	global NODES;NODES+=1
	if NODES>=_CHK:_tick()
	if not STANDARD and board.is_variant_end():return terminal_score(board,ply)
	if board.halfmove_clock>=100 or board.ply()>=200:return terminal_score(board,ply)
	key=KEY(board)
	if _repeat(key) or _insufficient(board):return draw_score(ply)
	if ply-MATE>alpha:alpha=ply-MATE
	if MATE-ply-1<beta:beta=MATE-ply-1
	if alpha>=beta:return alpha
	in_check=board.is_check()
	if in_check:depth+=1
	if depth<=0 or ply>=MAX_PLY-1:return qsearch(board,alpha,beta,ply)
	ttkey=_search_key(board,key);slot=ttkey&TT_MASK;entry=TT[slot];tt_move=0
	if entry is not None and entry[0]==ttkey:
		tt_move=entry[4]
		if not pv and entry[1]>=depth:
			s=from_tt(entry[3],ply);flag=entry[2]
			if flag==EXACT or flag==LOWER and s>=beta or flag==UPPER and s<=alpha:return s
	if USE_IIR and not pv and not tt_move and depth>=IIR_DEPTH:depth-=1
	clock_ok=board.halfmove_clock<=20
	if in_check:static=-INF
	elif clock_ok and entry is not None and entry[0]==ttkey and entry[6]is not None:
		static=entry[6]
		if DEBUG_TT_EVAL:TT_EVAL_CHECKED[0]+=1;assert static==evaluate(board),(board.fen(),static,evaluate(board))
	elif USE_STATIC_SKIP and not(STANDARD or VF[0])and depth<LMR_MIN_DEPTH:static=None
	else:static=evaluate(board)
	STATIC[ply]=static;improving=not in_check and ply>=2 and static is not None and STATIC[ply-2]is not None and static>STATIC[ply-2];prune_ok=not pv and not in_check and(STANDARD or VF[0])
	if USE_MTEXT:MTP[ply+1]=MTP[ply]
	if prune_ok and abs(beta)<MATE_BOUND:
		if USE_RFP and depth<=RFP_DEPTH:
			margin=RFP_MARGIN*depth-(RFP_IMPROVING if improving else 0)
			if static-margin>=beta:return static
		stack=board.move_stack
		if USE_NMP and(STANDARD or VF[1])and depth>=NMP_MIN_DEPTH and static>=beta and stack and stack[-1]and(board.knights|board.bishops|board.rooks|board.queens)&board.occupied_co[board.turn]:
			r=NMP_BASE+depth//NMP_DIV;board.push(chess.Move.null());PATH.append(key)
			try:s=-negamax(board,depth-1-r,-beta,-beta+1,ply+1,False)
			finally:PATH.pop();board.pop()
			if s>=beta:return beta if s>=MATE_BOUND else s
			if USE_MTEXT and s<=-MATE_BOUND and not MTP[ply]:depth+=1;MTP[ply+1]=1;MT_FIRES[0]+=1
	a0=alpha;best=-INF;best_move=0;searched=0;quiets=[];killers=KILLERS[ply];is_capture=board.is_capture;PATH.append(key)
	try:
		first=None
		if tt_move:
			m=dec(tt_move)
			if board.is_legal(m):first=m
		batch=[first]if first is not None else[];cinfo=None;generated=False;cut=False
		while True:
			for m in batch:
				quiet=not m.promotion and not is_capture(m);checks=None
				if USE_FSEE and prune_ok and searched and depth<=2 and not quiet and not m.promotion:
					att=SEE_VAL[board.piece_type_at(m.from_square)];vic=SEE_VAL[board.piece_type_at(m.to_square)or chess.PAWN]
					if att>vic and see(board,m)<-FSEE_MARGIN*depth:continue
				if USE_FUT and prune_ok and quiet and depth<=FUT_DEPTH and best>-MATE_BOUND and static+FUT_MARGIN*depth<=alpha:
					if STANDARD:
						if cinfo is None:cinfo=check_info(board)
						checks=gives_check(board,m,cinfo)
					else:checks=_var_danger(board,m)
					if not checks:continue
				r=0
				if USE_LMR and quiet and not in_check and not m.drop and depth>=LMR_MIN_DEPTH and searched>=(3 if pv else 2)and enc(m)not in killers:
					if checks is None:
						if STANDARD:
							if cinfo is None:cinfo=check_info(board)
							checks=gives_check(board,m,cinfo)
						else:checks=False
					if not checks:
						r=LMR[min(depth,63)][min(searched,63)]+(0 if pv else 1)-improving
						if USE_HLMR:h=HISTORY[board.turn][m.from_square][m.to_square];r-=max(-1,min(1,int(h/LMR_HIST_DIV)))
						r=max(0,min(r,depth-2,1 if depth<LMR_SHALLOW else depth))
				board.push(m)
				try:
					if r and not STANDARD and (board.is_check() or board.is_variant_end()):r=0
					if searched==0:s=-negamax(board,depth-1,-beta,-alpha,ply+1,pv)
					else:
						s=-negamax(board,depth-1-r,-alpha-1,-alpha,ply+1,False)
						if r and s>alpha:s=-negamax(board,depth-1,-alpha-1,-alpha,ply+1,False)
						if pv and alpha<s<beta:s=-negamax(board,depth-1,-beta,-alpha,ply+1,True)
				finally:board.pop()
				searched+=1
				if s>best:
					best=s;best_move=enc(m)
					if s>alpha:
						alpha=s
						if alpha>=beta:
							if quiet:
								if best_move!=killers[0]:killers[1]=killers[0];killers[0]=best_move
								bonus=depth*depth;hist=HISTORY[board.turn];_hist_add(hist,m,bonus)
								for q in quiets:_hist_add(hist,q,-bonus)
							cut=True;break
				if quiet:quiets.append(m)
			if cut or generated:break
			generated=True;batch=[m for m in board.legal_moves if m!=first]
			if not batch:
				if searched==0:return terminal_score(board,ply)
				break
			batch=order_moves(board,batch,ply)
	finally:PATH.pop()
	flag=LOWER if best>=beta else EXACT if best>a0 else UPPER;old=TT[slot]
	if old is None or old[0]==ttkey or old[5]!=GEN or depth>=old[1]:
		if USE_TT_KEEP and flag==UPPER and old is not None and old[0]==ttkey:best_move=old[4]
		TT[slot]=ttkey,depth,flag,to_tt(best,ply),best_move,GEN,static if clock_ok and not in_check else None
	return best
def _root(board,root_moves,depth,alpha,beta,result,scores):
	best=-INF;best_move=None
	for m in root_moves:
		if board is None:
			C.make(m)
			try:
				if not _LONG or best_move is None:s=-_c_negamax(depth-1,-beta,-alpha,1,best_move is None)
				else:
					s=-_c_negamax(depth-1,-alpha-1,-alpha,1,False)
					if alpha<s<beta:s=-_c_negamax(depth-1,-beta,-alpha,1,True)
			finally:C.unmake()
		else:
			board.push(m)
			try:
				if best_move is None:s=-negamax(board,depth-1,-beta,-alpha,1,True)
				else:
					s=-negamax(board,depth-1,-alpha-1,-alpha,1,False)
					if alpha<s<beta:s=-negamax(board,depth-1,-beta,-alpha,1,True)
			finally:board.pop()
		scores[m]=s
		if s>best:best,best_move=s,m
		if s>alpha:
			alpha=s;result['move'],result['score']=m,s
			if alpha>=beta:break
	return best,best_move
def _panic(on):
	global HARD,_CHK;HARD=_PANIC[1]if on else _PANIC[0];_CHK=NODES+1
	if on:LAST_INFO['panic']=LAST_INFO.get('panic',0)+1
def _build_rep(board):
	global KEY,STANDARD,ATOMIC;STANDARD=type(board)is chess.Board;KEY=_key_std if STANDARD else _key_any;VF[:]=_var_flags(board);ATOMIC=USE_ATOMIC_GAIN and isinstance(board,chess.variant.AtomicBoard);REP.clear();_PRIOR.clear();b=board.copy()
	for _ in range(min(b.halfmove_clock,len(b.move_stack))):b.pop();k=KEY(b);REP.add(k);_PRIOR[k]=_PRIOR.get(k,0)+1
def _diag_record(board,move,score,depth):
	ms=sorted(DIAG_NOW.get('moves',[]),key=lambda x:-x[2]);reply=None
	if board is None:C.make(move);e=TT[C.key&TT_MASK];reply=e[4]if e is not None and e[0]==C.key and e[4]else None;C.unmake()
	return dict(depth=depth,leader=move,score=score,runner=ms[1][0]if len(ms)>1 else None,runner_score=ms[1][2]if len(ms)>1 else None,runner_bound=ms[1][3]if len(ms)>1 else None,retries=DIAG_NOW.get('retries',0),window=DIAG_NOW.get('window'),nodes=NODES-DIAG_NOW.get('n0',0),elapsed=time.perf_counter()-DIAG_NOW.get('t0',.0),moves=list(DIAG_NOW.get('moves',[])),reply=reply)
def _iterate(board,root_moves,result,max_depth):
	key=C.key if board is None else KEY(board);PATH.clear();PATH.append(key);entry=TT[key&TT_MASK];ttm=entry[4]if entry is not None and entry[0]==key else 0
	if board is None:root_moves[:]=_c_order(C,root_moves,0,ttm)
	else:
		root_moves[:]=order_moves(board,root_moves,0);m=dec(ttm)
		if FIX_ROOT_STATIC:STATIC[0]=-INF if board.is_check()else evaluate(board)
		if ttm and m in root_moves:root_moves.remove(m);root_moves.insert(0,m)
	ROOT_SCORES.clear();prev=None
	for depth in range(1,max_depth+1):
		scores={};alpha,beta=-INF,INF;delta=ASP_WINDOW
		if USE_ASP and depth>=4 and prev is not None and abs(prev)<MATE_BOUND:alpha,beta=prev-delta,prev+delta
		fails=0
		while True:
			score,move=_root(board,root_moves,depth,alpha,beta,result,scores)
			if alpha<score<beta:break
			if score<=alpha and _PANIC[2]and depth>=5:_panic(True)
			fails+=1;delta*=4
			if score<=alpha:alpha=-INF if fails>=3 else max(-INF,prev-delta)
			else:beta=INF if fails>=3 else min(INF,prev+delta);root_moves.remove(move);root_moves.insert(0,move)
		if _PANIC[2]and depth>=5 and prev is not None:
			if score<=prev-PANIC_DROP:
				if LAST_INFO.get('panic_ref')is None:LAST_INFO['panic_ref']=prev
				_panic(True)
			elif LAST_INFO.get('panic_ref')is not None and score>=LAST_INFO['panic_ref']-PANIC_DROP:_panic(False)
		prev=score;ROOT_SCORES.clear();ROOT_SCORES.update(scores);result['move'],result['score'],result['depth'],result['nodes']=move,score,depth,NODES;root_moves.remove(move);root_moves.insert(0,move);TT[key&TT_MASK]=key,depth,EXACT,score,move if board is None else enc(move),GEN,None
def search(board,root_moves,result,hard_deadline,soft_deadline):
	global GEN,NODES,HARD,_CAP,_CHK;GEN+=1;NODES=_CHK=0;HARD=hard_deadline;_CAP=NODE_LIMIT if NODE_LIMIT is not None else 1<<62
	for k in KILLERS:k[0]=k[1]=0
	for side in HISTORY:
		for row in side:row[:]=[h//2 if h>=0 else-(-h//2)for h in row]
	if board is not None:_build_rep(board)
	MTP[1]=0
	try:_iterate(board,root_moves,result,MAX_PLY-1)
	finally:result['nodes']=NODES
def bench_search(board,depth):
	global GEN,NODES,HARD,_CAP,_CHK;TT[:]=[None]*TT_SIZE;GEN,NODES,HARD,_CAP,_CHK=1,0,float('inf'),1<<62,0
	for k in KILLERS:k[0]=k[1]=0
	for side in HISTORY:
		for row in side:row[:]=[0]*64
	result={}
	if USE_CORE and type(board)is chess.Board:_c_setup(board);_iterate(None,C.legal(),result,depth);return _c_move(result['move'],board.chess960),result['score'],NODES
	_build_rep(board);_iterate(board,list(board.legal_moves),result,depth);return result['move'],result['score'],NODES
C=None
ROOT_PLY=0
def _c_int(c,mv):
	f,t=mv.from_square,mv.to_square;pt=c.box[f]&7;flag=0
	if pt==6 and(c.box[t]==c.side*8+4 or abs(t-f)==2):
		flag=1
		if c.box[t]!=c.side*8+4:t=(f&56)+(7 if t>f else 0)
	elif pt==1 and t-f&7 and not c.box[t]:flag=2
	elif pt==1 and abs(t-f)==16:flag=3
	return f|t<<6|(mv.promotion or 0)<<12|flag<<15
def _c_move(m,chess960=True):
	f,t=m&63,m>>6&63
	if m>>15==1 and not chess960:t=(f&56)+(2 if t<f else 6)
	return chess.Move(f,t,m>>12&7 or None)
def _c_setup(board):
	global C,ROOT_PLY,STANDARD;STANDARD=True;n=min(board.halfmove_clock,len(board.move_stack));b=board.copy(stack=n);moves=b.move_stack[len(b.move_stack)-n:]
	for _ in range(n):b.pop()
	c=Core(b);REP.clear()
	for mv in moves:REP.add(c.key);c.make(_c_int(c,mv))
	C,ROOT_PLY=c,board.ply()
def _c_pseudo(c,m):
	f,t,flag,promo=m&63,m>>6&63,m>>15,m>>12&7;side=c.side;pc=c.box[f]
	if not pc or pc>>3!=side or flag>3:return False
	if flag==1:return m in c.gen()
	pt=pc&7
	if flag==2:return pt==1 and t==c.ep and bool(_PA[side][f]&_SQ[t])
	v=c.box[t]
	if v and v>>3==side:return False
	if pt==1:
		if bool(promo)!=(t>>3 in(0,7)):return False
		d=t-f if side==0 else f-t
		if v:return flag==0 and bool(_PA[side][f]&_SQ[t])
		if d==8:return flag==0
		return d==16 and flag==3 and f>>3==(1 if side==0 else 6)and not c.box[f+t>>1]
	if promo or flag:return False
	occ=c.occ[0]|c.occ[1];a=_NA[f]if pt==2 else _KA[f]if pt==6 else _batt(f,occ)if pt==3 else _ratt(f,occ)if pt==4 else _batt(f,occ)|_ratt(f,occ);return bool(a&_SQ[t])
def _c_insufficient(c):
	t=c.t
	if t[1]|t[4]|t[5]:return False
	for side in(0,1):
		own=c.occ[side]
		if own&t[2]:
			if own.bit_count()>2 or c.occ[side^1]&~t[6]&~t[5]:return False
		elif own&t[3]:
			if t[2]or t[3]&chess.BB_DARK_SQUARES and t[3]&chess.BB_LIGHT_SQUARES:return False
	return True
def _c_see(c,m):
	if m>>15==1:return 0
	f,to,promo=m&63,m>>6&63,m>>12&7;occ=(c.occ[0]|c.occ[1])^_SQ[f]
	if m>>15==2:victim=SEE_VAL[1];occ^=_SQ[to-8 if c.side==0 else to+8]
	else:victim=SEE_VAL[c.box[to]&7]
	gain=[victim+(SEE_VAL[promo]-SEE_VAL[1]if promo else 0)];on_square=SEE_VAL[promo or c.box[f]&7];side=c.side^1
	while True:
		att=c.attackers(side,to,occ)
		if not att:break
		b=c.bb[side]
		for pt in range(1,7):
			x=att&b[pt]
			if x:break
		gain.append(on_square-gain[-1]);on_square=SEE_VAL[pt];occ^=x&-x;side^=1
	for i in range(len(gain)-1,0,-1):gain[i-1]=-max(-gain[i-1],gain[i])
	return gain[0]
def _loses(c,m):
	flag=m>>15
	if flag==1:return False
	f,t,p=m&63,m>>6&63,m>>12&7
	gap=SEE_VAL[p or c.box[f]&7]-(100 if flag==2 else SEE_VAL[c.box[t]&7])-(SEE_VAL[p]-100 if p else 0)
	if gap<=0:return False
	occ=(c.occ[0]|c.occ[1])^_SQ[f]
	if flag==2:occ^=_SQ[t-8 if c.side==0 else t+8]
	side=c.side^1;lost=False
	while True:
		att=c.attackers(side,t,occ)
		if not att:return lost
		lost=not lost;b=c.bb[side]
		if att&b[1]:pt=1
		elif att&b[2]:pt=2
		elif att&b[3]:pt=3
		elif att&b[4]:pt=4
		elif att&b[5]:pt=5
		else:pt=6
		gap=SEE_VAL[pt]-gap
		if gap<0 or gap==0 and not lost:return lost
		x=att&b[pt];occ^=x&-x;side^=1
def _c_order(c,moves,ply,ttm):
	k1,k2=KILLERS[ply];hist=HISTORY[c.side^1];box=c.box;scored=[]
	for m in moves:
		t=m>>6&63;flag=m>>15;v=0 if flag==1 else box[t]
		if m==ttm:s=10000000
		elif v or flag==2:
			victim,attacker=SEE_VAL[v&7 or 1],SEE_VAL[box[m&63]&7];s=10*victim-attacker
			if USE_SEE and attacker>victim and _loses(c,m):s-=1000000
			else:s+=2000000
		elif m>>12&7==5:s=1900000
		elif m==k1:s=1000000
		elif m==k2:s=990000
		else:s=hist[m&63][t]
		scored.append((s,m))
	scored.sort(key=itemgetter(0),reverse=True);return[m for(_,m)in scored]
def _c_check_geo(c):
	side,o=c.side,c.side^1;ksq=c.ksq(o);occ=c.occ[0]|c.occ[1];diag,orth=_batt(ksq,occ),_ratt(ksq,occ);b=c.bb[side];blockers=0
	for s in chess.scan_forward(_ratt(ksq,0)&(b[4]|b[5])|_batt(ksq,0)&(b[3]|b[5])):
		between=_BETWEEN[ksq][s]&occ
		if between and not between&between-1 and between&c.occ[side]:blockers|=between
	return ksq,(0,_PA[o][ksq],_NA[ksq],diag,orth,diag|orth,0),blockers
def _c_gives_check(c,m,geo):ksq,squares,blockers=geo;f,t=m&63,m>>6&63;return bool(squares[c.box[f]&7]&_SQ[t]or blockers&_SQ[f]and not chess.BB_RAYS[ksq][f]&_SQ[t])
_KNIGHT_CHECK_ORIGINS=tuple(sum(_SQ[f]for f in range(64)if _NA[f]&_NA[k])for k in range(64))
def _c_quiet_checks(c):
	if not USE_QCHECK_GEN:geo=_c_check_geo(c);box=c.box;return[m for m in c.gen()if not(m>>12&7 or m>>15==2 or box[m>>6&63])and _c_gives_check(c,m,geo)]
	ksq,squares,blockers=_c_check_geo(c);b=c.bb[c.side];occ=c.occ[0]|c.occ[1];rays=chess.BB_RAYS[ksq];out=[];ap=out.append;pawns=b[1]
	if c.side==0:one=pawns<<8&~occ;two=(one&chess.BB_RANK_3)<<8&~occ;prom,step=_R8,8
	else:one=pawns>>8&~occ;two=(one&chess.BB_RANK_6)>>8&~occ;prom,step=_R1,-8
	pchk=squares[1]
	if not blockers:one&=pchk;two&=pchk
	m=one&~prom
	while m:
		l=m&-m;t=l.bit_length()-1;m^=l;f=t-step
		if pchk&l or blockers&_SQ[f]and not rays[f]&l:ap(f|t<<6)
	while two:
		l=two&-two;t=l.bit_length()-1;two^=l;f=t-2*step
		if pchk&l or blockers&_SQ[f]and not rays[f]&l:ap(f|t<<6|98304)
	empty=~occ&0xffffffffffffffff
	for pt in(2,3,4,5,6):
		pcs=b[pt];direct=squares[pt]&empty
		if not direct:pcs&=blockers
		elif pt==2:pcs&=_KNIGHT_CHECK_ORIGINS[ksq]|blockers
		elif pt==3:color=chess.BB_LIGHT_SQUARES if _SQ[ksq]&chess.BB_LIGHT_SQUARES else chess.BB_DARK_SQUARES;pcs&=color|blockers
		while pcs:
			l=pcs&-pcs;f=l.bit_length()-1;pcs^=l
			if pt==2:a=_NA[f]
			elif pt==3:a=_DA[f][occ&_DM[f]]
			elif pt==4:a=_RQA[f][occ&_RQM[f]]
			elif pt==5:a=_DA[f][occ&_DM[f]]|_RQA[f][occ&_RQM[f]]
			else:a=_KA[f]
			a&=direct|empty&~rays[f]if blockers&l else direct
			while a:al=a&-a;a^=al;ap(f|al.bit_length()-1<<6)
	return out
def _c_qsearch(alpha,beta,ply,qply=0,chk=None):
	if C.half>=100 or ROOT_PLY+ply>=200:
		if C.in_check() and not C.any_legal():return ply-MATE
		return draw_score(ply)
	if not USE_QS_TT:return _c_qs(C,alpha,beta,ply,qply,[0,False,None],0,chk)
	key=C.key
	if C.half>20 or ROOT_PLY+ply>=180:key^=((C.half<<9)+(ROOT_PLY+ply)+1)*0x9e3779b97f4a7c15
	slot=key&TT_MASK;entry=TT[slot];ttm=0
	if entry is not None and entry[0]==key:
		ttm=entry[4];s=from_tt(entry[3],ply);flag=entry[2]
		if flag==EXACT or flag==LOWER and s>=beta or flag==UPPER and s<=alpha:return s
	info=[0,False,None]
	if USE_QS_STATIC and entry is not None and entry[0]==key and entry[6]is not None and C.half<=20:info[2]=entry[6]
	best=_c_qs(C,alpha,beta,ply,qply,info,ttm,chk);flag=LOWER if best>=beta else EXACT if best>alpha else UPPER;score=best
	if info[1]:
		if flag==UPPER:score=alpha
		elif flag==EXACT:flag=LOWER
	old=TT[slot]
	if old is None or old[1]<=0:TT[slot]=key,0,flag,to_tt(score,ply),info[0],GEN,info[2]if USE_QS_STATIC and C.half<=20 else None
	return best
def _c_qs(c,alpha,beta,ply,qply,info,ttm,chk):
	global NODES;NODES+=1
	if NODES>=_CHK:_tick()
	if not c.t[1] and _c_insufficient(c):return draw_score(ply)
	if ply>=MAX_PLY-1:return evaluate(c)
	side=c.side;o=side^1;ks=c.bb[side][6].bit_length()-1
	if chk is None:chk=c.attacked(ks,o)
	if chk:
		best=-INF
		for m in _c_order(c,c.gen(checked_king=ks),ply,ttm):
			c.make(m)
			if c.attacked(c.bb[side][6].bit_length()-1,o):c.unmake();continue
			s=-_c_qsearch(-beta,-alpha,ply+1,qply+1);c.unmake()
			if s>best:
				best=s;info[0]=m
				if s>alpha:
					alpha=s
					if alpha>=beta:break
		return best if best>-INF else ply-MATE
	if c.occ[side]==c.bb[side][6] and not c.any_legal():return draw_score(ply)
	if info[2]is not None:
		stand=info[2]
		if DEBUG_TT_EVAL:TT_EVAL_CHECKED[0]+=1;assert stand==evaluate(c),(stand,evaluate(c))
	else:stand=info[2]=evaluate(c)
	if stand>=beta:return stand
	if stand>alpha:alpha=stand
	best=stand;moves=c.gen(True)
	if not moves and not(USE_QS_CHECKS and qply==0):
		if USE_QS_CHECKS:info[1]=True
		return best
	box=c.box;scored=[]
	for m in moves:
		t=m>>6&63;capture=box[t]or m>>15==2;victim=SEE_VAL[box[t]&7 or 1]if capture else 0;attacker=SEE_VAL[box[m&63]&7];s=10*victim-attacker+(9000 if m>>12&7 else 0)
		if m==ttm:s+=100000
		scored.append((s,victim,attacker,capture,m))
	scored.sort(key=itemgetter(0),reverse=True);pinned=-1
	for(_,victim,attacker,capture,m)in scored:
		if not m>>12&7 and stand+victim+DELTA_MARGIN<alpha:info[1]=True;continue
		if USE_SEE and capture and attacker>victim and _loses(c,m):info[1]=True;continue
		if pinned<0:pinned=c.pins(side,ks)
		f=m&63;king=box[f]&7==6;c.make(m)
		if(king or pinned&_SQ[f]or m>>15==2)and c.attacked(m>>6&63 if king else ks,o):c.unmake();continue
		s=-_c_qsearch(-beta,-alpha,ply+1,qply+1);c.unmake()
		if s>=beta:info[0]=m;return s
		if s>best:
			best=s;info[0]=m
			if s>alpha:alpha=s
	if USE_QS_CHECKS:
		if not(qply==0 and stand+QS_CHECK_MARGIN>=alpha):info[1]=True
		else:
			for m in _c_quiet_checks(c):
				if QS_CHECK_SEE and _loses(c,m):
					c.make(m);mate=not c.attacked(c.ksq(side),o)and not c.any_legal(c.ksq(o));c.unmake()
					if mate:info[0]=m;return MATE-ply-1
					info[1]=True;continue
				c.make(m)
				if c.attacked(c.bb[side][6].bit_length()-1,o):c.unmake();continue
				s=-_c_qsearch(-beta,-alpha,ply+1,qply+1);c.unmake()
				if s>=beta:info[0]=m;return s
				if s>best:
					best=s;info[0]=m
					if s>alpha:alpha=s
	return best
def _c_hist_add(table,m,bonus):row=table[m&63];t=m>>6&63;h=row[t];row[t]=h+bonus-h*abs(bonus)//16384
_NEAR=tuple(sum(1<<t for t,d in enumerate(row) if d<=3) for row in _DIST)
_RING_PAWNS=tuple(tuple(sum({1<<p for k in chess.scan_forward(_KA[sq]) for p in chess.scan_forward(_PA[side][k])}) for sq in range(64)) for side in (0,1))
def _c_negamax(depth,alpha,beta,ply,pv,in_check=None):
	global NODES;NODES+=1
	if NODES>=_CHK:_tick()
	c=C;key=c.key
	if key in REP or key in PATH:return draw_score(ply)
	side=c.side;o=side^1;ks=c.bb[side][6].bit_length()-1
	if in_check is None:in_check=c.attacked(ks,o)
	if c.half>=100 or ROOT_PLY+ply>=200:
		if in_check and not c.any_legal():return ply-MATE
		return draw_score(ply)
	if not c.t[1] and _c_insufficient(c):return draw_score(ply)
	if ply-MATE>alpha:alpha=ply-MATE
	if MATE-ply-1<beta:beta=MATE-ply-1
	if alpha>=beta:return alpha
	if in_check:depth+=1
	if depth<=0 or ply>=MAX_PLY-1:return _c_qsearch(alpha,beta,ply,0,in_check)
	ttkey=key
	if c.half>20 or ROOT_PLY+ply>=180:ttkey^=((c.half<<9)+(ROOT_PLY+ply)+1)*0x9e3779b97f4a7c15
	slot=ttkey&TT_MASK;entry=TT[slot];tt_move=0
	if entry is not None and entry[0]==ttkey:
		tt_move=entry[4]
		if not pv and entry[1]>=depth:
			s=from_tt(entry[3],ply);flag=entry[2]
			if flag==EXACT or flag==LOWER and s>=beta or flag==UPPER and s<=alpha:return s
	if USE_IIR and not pv and not tt_move and depth>=IIR_DEPTH:depth-=1
	clock_ok=c.half<=20
	if in_check:static=-INF
	elif clock_ok and entry is not None and entry[0]==ttkey and entry[6]is not None:
		static=entry[6]
		if DEBUG_TT_EVAL:TT_EVAL_CHECKED[0]+=1;assert static==evaluate(c),(static,evaluate(c))
	else:static=evaluate(c)
	STATIC[ply]=static;improving=not in_check and ply>=2 and static>STATIC[ply-2];prune_ok=not pv and not in_check
	if USE_MTEXT:MTP[ply+1]=MTP[ply]
	if prune_ok and abs(beta)<MATE_BOUND:
		if USE_RFP and depth<=RFP_DEPTH:
			if static-(RFP_MARGIN*depth-(RFP_IMPROVING if improving else 0))>=beta:
				# A pawn supporting a queen entry by the king can threaten mate without check.
				enemy=c.bb[o]
				if not (enemy[5] and enemy[1]&_RING_PAWNS[side][ks] and _NEAR[ks]&enemy[5]):return static
		t=c.t
		if USE_NMP and depth>=NMP_MIN_DEPTH and static>=beta and c.stack and c.stack[-1][0]and(t[2]|t[3]|t[4]|t[5])&c.occ[side]:
			r=NMP_BASE+depth//NMP_DIV;c.make_null();PATH.append(key);s=-_c_negamax(depth-1-r,-beta,-beta+1,ply+1,False,False);PATH.pop();c.unmake()
			if s>=beta:return beta if s>=MATE_BOUND else s
			if USE_MTEXT and s<=-MATE_BOUND and not MTP[ply]:depth+=1;MTP[ply+1]=1;MT_FIRES[0]+=1
	a0=alpha;best=-INF;best_move=0;searched=0;quiets=[];killers=KILLERS[ply];hist=HISTORY[o];box=c.box;eks=c.bb[o][6].bit_length()-1;pinned=-1 if in_check else c.pins(side,ks);PATH.append(key);geo=None;first=tt_move if tt_move and _c_pseudo(c,tt_move)else 0;stage=0 if first else 1;batch=[first]
	while stage<2:
		if stage:
			batch=_c_order(c,c.gen(checked_king=ks)if in_check else c.gen(),ply,0)
			if first in batch:batch.remove(first)
		stage+=1
		for m in batch:
			f=m&63;t=m>>6&63;flag=m>>15;promo=m>>12&7;capture=flag==2 or flag!=1 and box[t];quiet=not promo and not capture
			if USE_FSEE and prune_ok and searched and depth<=2 and capture and not promo:
				if SEE_VAL[box[m&63]&7]>SEE_VAL[box[t]&7 or 1]and _c_see(c,m)<-FSEE_MARGIN*depth:continue
			if USE_FUT and prune_ok and quiet and flag!=1 and depth<=FUT_DEPTH and best>-MATE_BOUND and static+FUT_MARGIN*depth<=alpha:
				if geo is None:geo=_c_check_geo(c)
				if not _c_gives_check(c,m,geo):continue
			king=box[f]&7==6;c.make(m)
			if(pinned&_SQ[f]or flag==2 or king and flag!=1)and c.attacked(c.bb[side][6].bit_length()-1 if king else ks,o):c.unmake();continue
			checks=c.attacked(eks,side)
			if USE_FUT and prune_ok and quiet and not checks and depth<=FUT_DEPTH and best>-MATE_BOUND and static+FUT_MARGIN*depth<=alpha:c.unmake();continue
			r=0
			if USE_LMR and quiet and not checks and depth>=LMR_MIN_DEPTH and searched>=(3 if pv else 2)and m not in killers:
				r=LMR[min(depth,63)][min(searched,63)]+(0 if pv else 1)-improving
				if USE_HLMR:r-=max(-1,min(1,int(hist[m&63][t]/LMR_HIST_DIV)))
				r=max(0,min(r,depth-2,1 if depth<LMR_SHALLOW else depth))
			if not searched:s=-_c_negamax(depth-1,-beta,-alpha,ply+1,pv,checks)
			elif not _LONG:
				if r:
					s=-_c_negamax(depth-1-r,-alpha-1,-alpha,ply+1,False,checks)
					if s>alpha:s=-_c_negamax(depth-1,-beta,-alpha,ply+1,False,checks)
				else:s=-_c_negamax(depth-1,-beta,-alpha,ply+1,False,checks)
			else:
				s=-_c_negamax(depth-1-r,-alpha-1,-alpha,ply+1,False,checks)
				if r and s>alpha:s=-_c_negamax(depth-1,-alpha-1,-alpha,ply+1,False,checks)
				if pv and alpha<s<beta:s=-_c_negamax(depth-1,-beta,-alpha,ply+1,True,checks)
			c.unmake();searched+=1
			if s>best:
				best=s;best_move=m
				if s>alpha:
					alpha=s
					if alpha>=beta:
						if quiet:
							if m!=killers[0]:killers[1]=killers[0];killers[0]=m
							bonus=depth*depth;_c_hist_add(hist,m,bonus)
							for q in quiets:_c_hist_add(hist,q,-bonus)
						stage=2;break
			if quiet:quiets.append(m)
	PATH.pop()
	if not searched:return ply-MATE if in_check else draw_score(ply)
	flag=LOWER if best>=beta else EXACT if best>a0 else UPPER;old=TT[slot]
	if old is None or old[0]==ttkey or old[5]!=GEN or depth>=old[1]:
		if USE_TT_KEEP and flag==UPPER and old is not None and old[0]==ttkey:best_move=old[4]
		TT[slot]=ttkey,depth,flag,to_tt(best,ply),best_move,GEN,static if clock_ok and not in_check else None
	return best
def _draws_at_once(board,m):
	b=board.copy();b.push(m);o=b.outcome()
	if o is not None:return o.winner is None
	return b.is_repetition(3)or b.halfmove_clock>=100 or b.ply()>=200
def _draw_guard(board,move,score):
	if not _draws_at_once(board,move):return move
	for(m,s)in sorted(ROOT_SCORES.items(),key=itemgetter(1),reverse=True)[:6]:
		if m!=move and s>=score-GUARD_LOSS and not _draws_at_once(board,m):return m
	return move
def _r2_values():return{'RFP_MARGIN':RFP_MARGIN,'RFP_IMPROVING':RFP_IMPROVING,'NMP_BASE':NMP_BASE,'NMP_DIV':NMP_DIV,'FUT_MARGIN':FUT_MARGIN,'LMR_BASE':LMR_BASE,'LMR_DIV':LMR_DIV,'LMR_SHALLOW':LMR_SHALLOW,'IIR_DEPTH':IIR_DEPTH,'DELTA_MARGIN':DELTA_MARGIN,'ASP_WINDOW':ASP_WINDOW,'QS_CHECK_MARGIN':QS_CHECK_MARGIN,'CONTEMPT':CONTEMPT,'TEMPO':TEMPO,'EVAL_SCALE_MOB':EVAL_SCALE_MOB,'EVAL_SCALE_KING':EVAL_SCALE_KING,'EVAL_SCALE_PAWNS':EVAL_SCALE_PAWNS,'EVAL_SCALE_PASSED':EVAL_SCALE_PASSED,'EVAL_SCALE_SHELTER':EVAL_SCALE_SHELTER}
def _r2_set(p):global RFP_MARGIN,RFP_IMPROVING,NMP_BASE,NMP_DIV,FUT_MARGIN,LMR_BASE,LMR_DIV,LMR_SHALLOW;global IIR_DEPTH,DELTA_MARGIN,CONTEMPT,TEMPO,EVAL_SCALE_MOB,EVAL_SCALE_KING,EVAL_SCALE_PAWNS;global EVAL_SCALE_PASSED,EVAL_SCALE_SHELTER,ASP_WINDOW,QS_CHECK_MARGIN;RFP_MARGIN=p.get('RFP_MARGIN',RFP_MARGIN);RFP_IMPROVING=p.get('RFP_IMPROVING',RFP_IMPROVING);NMP_BASE=p.get('NMP_BASE',NMP_BASE);NMP_DIV=p.get('NMP_DIV',NMP_DIV);FUT_MARGIN=p.get('FUT_MARGIN',FUT_MARGIN);LMR_BASE=p.get('LMR_BASE',LMR_BASE);LMR_DIV=p.get('LMR_DIV',LMR_DIV);LMR_SHALLOW=p.get('LMR_SHALLOW',LMR_SHALLOW);IIR_DEPTH=p.get('IIR_DEPTH',IIR_DEPTH);DELTA_MARGIN=p.get('DELTA_MARGIN',DELTA_MARGIN);ASP_WINDOW=p.get('ASP_WINDOW',ASP_WINDOW);QS_CHECK_MARGIN=p.get('QS_CHECK_MARGIN',QS_CHECK_MARGIN);CONTEMPT=p.get('CONTEMPT',CONTEMPT);TEMPO=p.get('TEMPO',TEMPO);EVAL_SCALE_MOB=p.get('EVAL_SCALE_MOB',EVAL_SCALE_MOB);EVAL_SCALE_KING=p.get('EVAL_SCALE_KING',EVAL_SCALE_KING);EVAL_SCALE_PAWNS=p.get('EVAL_SCALE_PAWNS',EVAL_SCALE_PAWNS);EVAL_SCALE_PASSED=p.get('EVAL_SCALE_PASSED',EVAL_SCALE_PASSED);EVAL_SCALE_SHELTER=p.get('EVAL_SCALE_SHELTER',EVAL_SCALE_SHELTER);on_options_changed()
_R2_BASE=[None]
_LONG=False
def _use_r2(time_limit):
	global _LONG
	if _LONG!=(time_limit>=.45):
		_LONG=time_limit>=.45;TT[:]=[None]*TT_SIZE
	if time_limit>=.45 and _R2_BASE[0]is None:_R2_BASE[0]=_r2_values();_r2_set(R2_PARAMS)
	elif time_limit<.45 and _R2_BASE[0]is not None:_r2_set(_R2_BASE[0]);_R2_BASE[0]=None
_GAME_CLASS=None
def get_move(board,time_limit):
	global _GAME_CLASS
	if type(board) is not _GAME_CLASS:
		_GAME_CLASS=type(board)
		TT[:]=[None]*TT_SIZE
		_switch_eval(board)

	if R2_PARAMS or _R2_BASE[0]is not None:_use_r2(time_limit if POLICY_CLOCK is None else POLICY_CLOCK)
	if USE_CORE and type(board)is chess.Board:
		start=time.perf_counter()
		try:
			ROOT_SCORES.clear();_c_setup(board);move=_choose_move(board,time_limit,start,True)
			if'error'not in LAST_INFO and'fallback'not in LAST_INFO and move in board.legal_moves:return move
		except Exception:0
		left=time_limit-(time.perf_counter()-start);legal=list(board.legal_moves);move=None
		if left>=time_limit/2:move=_choose_move(board.copy(),left)
		else:
			for(m,_)in sorted(ROOT_SCORES.items(),key=itemgetter(1),reverse=True):
				if isinstance(m,int):m=_c_move(m,board.chess960)
				if m in legal:move=m;break
		if move not in legal:move=legal[0]
		LAST_INFO['fast_fallback']=True;return move
	start=time.perf_counter()
	# The referee can introduce wins which do not give check.
	us=board.turn
	for m in board.legal_moves:
		if time.perf_counter()-start>time_limit*.035:break
		board.push(m)
		try:
			if board.is_variant_end() or board.is_check():
				o=board.outcome()
				if o and o.winner==us:
					LAST_INFO.clear();LAST_INFO['immediate_win']=True
					return m
		finally:board.pop()
	return _choose_move(board,time_limit,start)
def _choose_move(board,time_limit,start=None,core=False):
	global LAST_ROOT_SCORE
	if start is None:start=time.perf_counter()
	margin=HARD_MARGIN
	if USE_TIME_GUARD and _GUARD[0]>0:margin=max(margin,min(.055,1.25*_GUARD[0]-.012))
	hard_deadline=start+min(HARD_STOP*time_limit,time_limit-margin);soft_deadline=start+SOFT_STOP*time_limit
	if USE_WINCONT:last=LAST_ROOT_SCORE;_CONT[0]=CONTEMPT if last is None or last<=150 else CONTEMPT+min(25,(last-150)//8)
	_PANIC[0],_PANIC[1]=hard_deadline,max(hard_deadline,start+time_limit-max(.02,HARD_MARGIN-.01));_PANIC[2]=USE_PANIC;root_moves=C.legal()if core else list(board.legal_moves)
	if not root_moves:return chess.Move.null()
	result={'move':root_moves[0]};sticky=LAST_INFO.get('fast_fallback');LAST_INFO.clear()
	if sticky:LAST_INFO['fast_fallback']=True
	stack_size=len(board.move_stack);_SEEN[0]=_SEEN[1]=.0
	try:
		if len(root_moves)>1:search(None if core else board,root_moves,result,hard_deadline,soft_deadline);_PANIC[2]=False
		else:
			_PANIC[2]=False
			if core:C.make(root_moves[0]);replies=C.legal()
			else:board.push(root_moves[0]);replies=list(board.legal_moves)
			if replies:search(None if core else board,replies,{},hard_deadline,soft_deadline)
	except OutOfTime:0
	except Exception as exc:LAST_INFO['error']=f"{type(exc).__name__}: {exc}"
	finally:
		while len(board.move_stack)>stack_size:board.pop()
	move=result.get('move')
	if core:root_moves=list(board.legal_moves);move=None if move is None else _c_move(move,board.chess960);scores=[(_c_move(m,board.chess960),s)for(m,s)in ROOT_SCORES.items()];ROOT_SCORES.clear();ROOT_SCORES.update(scores)
	if move in root_moves and len(root_moves)>1 and GUARD_SCORE<=result.get('score',0)<MATE_BOUND:move=_draw_guard(board,move,result['score'])
	if move not in root_moves:move=root_moves[0];LAST_INFO['fallback']=True
	for key in('depth','nodes','score'):
		if key in result:LAST_INFO[key]=result[key]
	_PANIC[2]=False
	if isinstance(result.get('score'),int):LAST_ROOT_SCORE=result['score']
	end=time.perf_counter();LAST_INFO['seconds']=end-start
	if USE_TIME_GUARD:_GUARD[0]=max(_GUARD[0],end-hard_deadline);LAST_INFO['margin']=margin
	if _SEEN[1]:LAST_INFO['late_ms']=round(1000*(_SEEN[1]-hard_deadline),2);LAST_INFO['gap_ms']=round(1000*(_SEEN[1]-_SEEN[0]),2);LAST_INFO['post_ms']=round(1000*(end-_SEEN[1]),2)
	return move
def _warm_up():
	global GEN
	if WARM_UP<=0:return
	board=chess.Board('r1bq1rk1/pp2bppp/2n1pn2/2pp4/3P4/2PBPN2/PP1N1PPP/R1BQ1RK1 w - - 0 8',chess960=True);get_move(board,WARM_UP+HARD_MARGIN);TT[:]=[None]*TT_SIZE;GEN=0
	for k in KILLERS:k[0]=k[1]=0
	for side in HISTORY:
		for row in side:row[:]=[0]*64
	STATIC[:]=[0]*len(STATIC);ROOT_SCORES.clear();LAST_INFO.clear();_GUARD[0]=.0
W.update({'MOB_MG[N]': 5, 'MOB_MG[B]': 5, 'MOB_MG[R]': 7, 'MOB_MG[Q]': 3, 'UNDEVELOPED_MG': -6, 'SHELTER_PAWN_MG': 2, 'SHELTER_OPEN_MG': -13, 'TEMPO': 13})
_build_eval_tables()
HANGING=18
THREAT_MINOR=25
THREAT_MAJOR=30
_warm_up()
