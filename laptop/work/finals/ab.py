"""Paired A/B games between two builds under one variant (resumable, one process, one core).

  python ab.py A B VARIANT SECONDS OUT.jsonl [--budget 270] [--seed 1] [--policy 1.0]

Each Chess960 start is played twice with colours reversed. --policy sets POLICY_CLOCK so short games
use the parameters the bots would use at that clock (1.0 = finals settings). Games end on the board's own
outcome (claim_draw), the 200-ply cap, or adjudication: both bots report |score| >= 1500 (or a mate score)
for 4 consecutive plies, or after ply 120 both report |score| <= 20 for 16 plies. Adjudication only saves
time; it never decides a game the bots disagree on. Illegal moves and errors lose. The script stops
between games when the wall-clock budget is used up; run it again to continue.
"""
import sys,json,time,random,importlib,argparse,chess
from pathlib import Path
for kit in (Path('../YSL-TWIZZY-IITB-CHESSBOT-EDITION'),):
    if kit.exists():sys.path.insert(0,str(kit.resolve()));break
from core import variants
class Plain(chess.Board):pass
ap=argparse.ArgumentParser();ap.add_argument('a');ap.add_argument('b');ap.add_argument('variant');ap.add_argument('seconds',type=float)
ap.add_argument('out');ap.add_argument('--budget',type=float,default=270);ap.add_argument('--seed',type=int,default=1);ap.add_argument('--policy',type=float,default=1.0)
args=ap.parse_args()
cls=Plain if args.variant=='plain' else variants.find(args.variant)
bots={n:importlib.import_module(n) for n in(args.a,args.b)}
for m in bots.values():m.POLICY_CLOCK=args.policy
out=Path(args.out);done=[json.loads(l) for l in out.read_text().splitlines()] if out.exists() else []
rng=random.Random(args.seed);starts=[rng.randrange(960) for _ in range(500)]
t_end=time.perf_counter()+args.budget
def play(idx):
    start=starts[idx//2];white,black=(args.a,args.b) if idx%2==0 else (args.b,args.a)
    board=cls.from_chess960_pos(start);streak_win=streak_draw=0;maxt={args.a:0.0,args.b:0.0};why='';result=None;last={}
    while True:
        o=board.outcome(claim_draw=True)
        if o is not None:result=o.winner;why=o.termination.name;break
        if board.ply()>=200:result=None;why='ply200';break
        name=white if board.turn==chess.WHITE else black;bot=bots[name]
        t=time.perf_counter()
        try:mv=bot.get_move(board.copy(),args.seconds)
        except Exception as e:result=not board.turn;why=f'error {name}: {e!r}';break
        dt=time.perf_counter()-t;maxt[name]=max(maxt[name],dt)
        if mv not in board.legal_moves:result=not board.turn;why=f'illegal {name} {mv}';break
        sc=bot.LAST_INFO.get('score');side=board.turn;board.push(mv)
        if isinstance(sc,int):
            last[side]=sc if side==chess.WHITE else -sc        # white's point of view
            if len(last)==2:
                w,bk=last[chess.WHITE],last[chess.BLACK]
                if (w>=1500 and bk>=1500) or (w<=-1500 and bk<=-1500):streak_win+=1
                else:streak_win=0
                streak_draw=streak_draw+1 if board.ply()>120 and abs(w)<=20 and abs(bk)<=20 else 0
                if streak_win>=4:result=chess.WHITE if w>0 else chess.BLACK;why='adj_win';break
                if streak_draw>=16:result=None;why='adj_draw';break
    score_a=0.5 if result is None else 1.0 if (result==chess.WHITE)==(white==args.a) else 0.0
    return dict(idx=idx,start=start,white=white,score_a=score_a,why=why,plies=board.ply(),maxt=maxt)
with out.open('a') as f:
    idx=len(done)
    while time.perf_counter()<t_end and idx<len(starts)*2:
        r=play(idx);f.write(json.dumps(r)+'\n');f.flush();done.append(r);idx+=1
n=len(done);s=sum(r['score_a'] for r in done);w=sum(r['score_a']==1 for r in done);d=sum(r['score_a']==0.5 for r in done)
pairs=[done[i]['score_a']+done[i+1]['score_a'] for i in range(0,n-1,2)]
import statistics as st
pm=st.mean(pairs) if pairs else 0;se=(st.pstdev(pairs)/len(pairs)**.5) if len(pairs)>1 else 0
flags=[r['why'] for r in done if r['why'].startswith(('error','illegal'))];tmax=max((max(r['maxt'].values()) for r in done),default=0)
print(f"{args.a} vs {args.b} [{args.variant} {args.seconds}s]: games {n}  +{w} ={d} -{n-w-d}  score {s/n if n else 0:.3f}  "
      f"pair mean {pm:.2f}/2 (se {se:.2f})  flags {len(flags)}  max move {tmax:.3f}s")
