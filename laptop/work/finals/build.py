from pathlib import Path
s=Path('tempo.py').read_text()
def sub(x,y):
 global s
 assert s.count(x)==1,x[:60]
 s=s.replace(x,y)
def chunk(x,y,z):
 i=s.index(x);j=s.index(y,i);sub(s[i:j],z)
sub('HARD_MARGIN=.008','HARD_MARGIN=.018')
sub('batch=USE_CLOCK_BATCH and STANDARD and left>CLOCK_NEAR','batch=USE_CLOCK_BATCH and left>CLOCK_NEAR')
sub('NODES+(CLOCK_BATCH if batch else 1)','NODES+((CLOCK_BATCH if STANDARD else 32) if batch else 1)')
chunk('def _key_any(b):','KEY=_key_std', '''def _key_any(b):
	# Keep variant state, including remaining checks and pocket contents.
	return hash((b._transposition_key(),b.occupied>>60,b.pawns>>60,b.occupied_co[0]>>60))
def _search_key(board,key):
	if board.halfmove_clock>20 or board.ply()>=176:
		return hash((key,board.halfmove_clock,board.ply()))
	return key
_PRIOR={}
def _repeat(key):
	return (key in REP or key in PATH) and _PRIOR.get(key,0)+PATH.count(key)>=2
''')
sub('REP.clear();b=board.copy()','REP.clear();_PRIOR.clear();b=board.copy()')
sub('b.pop();REP.add(KEY(b))','b.pop();k=KEY(b);REP.add(k);_PRIOR[k]=_PRIOR.get(k,0)+1')
chunk('def qsearch(board,','\tif entry is not None and entry[0]==key:', '''def qsearch(board,alpha,beta,ply,qply=0):
	if not STANDARD and board.is_variant_end():return terminal_score(board,ply)
	if board.halfmove_clock>=100 or board.ply()>=200:return terminal_score(board,ply)
	if not USE_QS_TT:return _qs(board,alpha,beta,ply,qply)
	key=_search_key(board,KEY(board));slot=key&TT_MASK;entry=TT[slot];ttm=0
''')
sub('if _insufficient(board):return draw_score(ply)\n\tif not STANDARD and board.is_variant_end():return terminal_score(board,ply)\n\tif ply>=','if _insufficient(board):return draw_score(ply)\n\tif ply>=')
chunk('\tkey=KEY(board)\n\tif key in REP','\tif ply-MATE>alpha:', '''	if not STANDARD and board.is_variant_end():return terminal_score(board,ply)
	if board.halfmove_clock>=100 or board.ply()>=200:return terminal_score(board,ply)
	key=KEY(board)
	if _repeat(key) or _insufficient(board):return draw_score(ply)
''')
i=s.index('def negamax(board');j=s.index('def _root(',i);a=s[i:j]
b=a.replace('slot=key&TT_MASK','ttkey=_search_key(board,key);slot=ttkey&TT_MASK').replace('entry[0]==key','entry[0]==ttkey').replace('old[0]==key','old[0]==ttkey').replace('TT[slot]=key,','TT[slot]=ttkey,')
b=b.replace('if USE_LMR and quiet and depth>=','if USE_LMR and quiet and not in_check and not m.drop and depth>=')
b=b.replace('else:checks=board.gives_check(m)','else:checks=False')
b=b.replace('if searched==0:s=-negamax','if r and not STANDARD and (board.is_check() or board.is_variant_end()):r=0\n\t\t\t\t\tif searched==0:s=-negamax')
sub(a,b)
chunk('\t\t\t\t\telif r>0:\n\t\t\t\t\t\ts=-negamax','\t\t\t\tfinally:board.pop()', '''					else:
						s=-negamax(board,depth-1-r,-alpha-1,-alpha,ply+1,False)
						if r and s>alpha:s=-negamax(board,depth-1,-alpha-1,-alpha,ply+1,False)
						if pv and alpha<s<beta:s=-negamax(board,depth-1,-beta,-alpha,ply+1,True)
''')
sub('try:s=-negamax(board,depth-1,-beta,-alpha,1,best_move is None)','''try:
				if best_move is None:s=-negamax(board,depth-1,-beta,-alpha,1,True)
				else:
					s=-negamax(board,depth-1,-alpha-1,-alpha,1,False)
					if alpha<s<beta:s=-negamax(board,depth-1,-beta,-alpha,1,True)''')
sub('def get_move(board,time_limit):','''_GAME_CLASS=None
def get_move(board,time_limit):
	global _GAME_CLASS
	if type(board) is not _GAME_CLASS:
		_GAME_CLASS=type(board)
		TT[:]=[None]*TT_SIZE
		_switch_eval(board)
''')
sub('return _choose_move(board,time_limit)\ndef _choose_move','''start=time.perf_counter()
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
def _choose_move''')
sub("if move in root_moves and len(root_moves)>1 and result.get('score',0)>=GUARD_SCORE:","if move in root_moves and len(root_moves)>1 and GUARD_SCORE<=result.get('score',0)<MATE_BOUND:")
Path('pilot.py').write_text(s)
