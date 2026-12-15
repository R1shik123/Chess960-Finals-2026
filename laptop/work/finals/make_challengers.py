import json
from pathlib import Path
source=Path('pilot.py').read_text()
def save(name,s):
 path=Path(name+'.py')
 if path.exists():assert s==path.read_text(),name+' is frozen. Choose a fresh build name.'
 else:path.write_text(s)
def replace(old,new):
 global source
 assert source.count(old)==1,old
 source=source.replace(old,new)
def weights(s):
 import hashlib
 x=json.loads(Path('fit-frozen.json').read_text())
 assert hashlib.sha256(Path('pilot.py').read_bytes()).hexdigest()==x['build']
 w={};constants={}
 for k,(_,val,_) in x['features'].items():
  (constants if k in ['THREAT_MINOR','THREAT_MAJOR','HANGING'] else w)[k]=val
 return s.replace('\n_warm_up()',f'\nW.update({w!r})\n_build_eval_tables()\n' + ''.join(f'{k}={v}\n' for k,v in constants.items())+'_warm_up()')
save('calibrated',weights(source))
replace('c=Core(b);REP.clear()','c=Core(b);REP.clear();_PRIOR.clear()')
replace('for mv in moves:REP.add(c.key);c.make(_c_int(c,mv))','for mv in moves:REP.add(c.key);_PRIOR[c.key]=_PRIOR.get(c.key,0)+1;c.make(_c_int(c,mv))')
replace('if key in REP or key in PATH:return draw_score(ply)','if (key in REP or key in PATH) and _PRIOR.get(key,0)+PATH.count(key)>=2:return draw_score(ply)')
replace('if c.occ[side]==c.bb[side][6] and not c.any_legal()', 'if (c.occ[side]==c.bb[side][6] or c.occ[side].bit_count()<=3) and not c.any_legal()')
replace('return best\n\tstand=evaluate(board)','return best\n\tif board.occupied_co[board.turn].bit_count()<=3 and not any(board.legal_moves):return terminal_score(board,ply)\n\tstand=evaluate(board)')
replace('global _GAME_CLASS\n','global _GAME_CLASS\n\tstart=time.perf_counter();LAST_INFO.clear()\n')
replace('if USE_CORE and type(board)is chess.Board:\n\t\tstart=time.perf_counter()\n','if USE_CORE and type(board)is chess.Board:\n')
replace('\tstart=time.perf_counter()\n\t# The referee','\t# The referee')
replace("result={'move':root_moves[0]};sticky=LAST_INFO.get('fast_fallback');LAST_INFO.clear()\n\tif sticky:LAST_INFO['fast_fallback']=True","result={'move':root_moves[0]};LAST_INFO.clear()")
a=source.index('\t\telse:\n\t\t\t_PANIC[2]=False\n\t\t\tif core:C.make(root_moves[0])')
b=source.index('\texcept OutOfTime:',a)
source=source[:a]+"\t\telse:LAST_INFO['forced']=True\n"+source[b:]
save('anchor',source)
replace('if _PA[c][es]&bb[o][1]:self.ep=es;key^=Z_EP[es&7]', '''if _PA[c][es]&bb[o][1]:
					king=bb[o][6].bit_length()-1
					after=(occ[c]|occ[o]|_SQ[es])&~_SQ[t]
					for origin in chess.scan_forward(_PA[c][es]&bb[o][1]):
						if not self.attackers(c,king,after&~_SQ[origin]):
							self.ep=es;key^=Z_EP[es&7];break''')
save('anchor_ep',source)
# Isolate selectivity changes from the rule fixes.
source=Path('pilot.py').read_text()
replace('if USE_LMR and quiet and not checks and depth>=LMR_MIN_DEPTH', 'if USE_LMR and quiet and not checks and not in_check and flag!=1 and depth>=LMR_MIN_DEPTH')
replace('if USE_FUT and prune_ok and quiet and not checks and depth<=FUT_DEPTH', 'if USE_FUT and prune_ok and quiet and flag!=1 and not checks and depth<=FUT_DEPTH')
save('protect',source)
replace('if USE_HLMR:r-=max(-1,min(1,int(hist[m&63][t]/LMR_HIST_DIV)))','if hist[f][t]>=32 and r>0:r-=1')
save('history',source)
