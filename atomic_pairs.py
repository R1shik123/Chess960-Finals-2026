import json, sys, subprocess, os
from pathlib import Path
sys.path.insert(0, os.environ.get("KIT","kit"))
from core.referee import play_game
from core.bot_runner import BotProcess
from core.positions import pick_positions

paths = {"candidate":sys.argv[3], "parent":str(Path(sys.argv[3]).with_name("parent.py")), "time10":"work/finals/time10.py", "fairy":"fairy_equal.py"}
a,b = sys.argv[1].split("-")
pos = list(map(int,Path(sys.argv[3]).with_name("ids").read_text().split()))[int(sys.argv[2])]
for white,black in [(a,b),(b,a)]:
    players = [BotProcess(paths[n],n,stderr=subprocess.DEVNULL) for n in (white,black)]
    moves = []
    g = play_game(*players,pos,1.0,"atomic",on_move=lambda board,m,t:moves.append(m.uci()))
    row = dict(white=white,black=black,pos=pos,result=g.result,reason=g.reason,
               times=g.think_times,moves=moves)
    print("Game complete",flush=True)
    with open("games.jsonl","a") as out:
        print(json.dumps(row),file=out)
    if "failed to load" in g.reason: raise RuntimeError("player failed to load")
