"""T1 memory probe (improver chat 7c3a, docs/workers/T1-safety.md P6): a bot process's OWN peak memory in one game.

  python tools/t1_memprobe.py --bot dist/bot.py --time 0.25 --start 7          # lean parent (never imports the bot)
  python tools/t1_memprobe.py --bot dist/bot.py --time 0.25 --start 7 --fat    # parent imports + searches first

Plays one referee game (core.referee.play_game, the kit's own runner) and samples /proc/<pid>/status of both bot
processes every 0.1 s: VmHWM is the peak RSS since exec, so it is the bot's own memory. It also prints this
process's resource.getrusage(RUSAGE_CHILDREN).ru_maxrss, the number tools/check_bot.py reports. On Linux a child's
ru_maxrss also keeps the parent's RSS high-water mark from before the child's exec, so a parent that has imported
and run the bot itself (as check_bot does in sections 3-6) can inflate it. --fat reproduces that: the bot is
imported here (which also runs its gc.disable()) and get_move runs on 3 positions before the game. Linux only.
"""
import argparse
import importlib.util
import resource
import subprocess
import sys
import threading
import time
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))

import chess  # noqa: E402
from core.bot_runner import BotProcess  # noqa: E402
from core.referee import play_game  # noqa: E402

FAT_FENS = [
    "r1bq1rk1/pp2bppp/2n1pn2/2pp4/3P4/2PBPN2/PP1N1PPP/R1BQ1RK1 w - - 0 8",
    "r3k2r/pp1n1ppp/2p1pn2/q7/1bPP4/2N1PN2/PPQ2PPP/R3KB1R w KQkq - 2 10",
    "8/5pk1/6p1/3R4/5P2/6P1/r5K1/8 w - - 0 40",
]


def status_kb(pid, field):
    try:
        with open(f"/proc/{pid}/status") as fh:
            for line in fh:
                if line.startswith(field + ":"):
                    return int(line.split()[1])
    except OSError:
        return None
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", default="dist/bot.py")
    ap.add_argument("--time", type=float, default=0.25)
    ap.add_argument("--start", type=int, default=7)
    ap.add_argument("--fat", action="store_true")
    a = ap.parse_args()
    bot = (KIT / a.bot) if not Path(a.bot).is_absolute() else Path(a.bot)
    if a.fat:
        spec = importlib.util.spec_from_file_location("t1_fatbot", str(bot))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for fen in FAT_FENS:
            mod.get_move(chess.Board(fen, chess960=True), a.time)
    parent_hwm = status_kb("self", "VmHWM")
    white = BotProcess(str(bot), name="white", stderr=subprocess.DEVNULL)
    black = BotProcess(str(bot), name="black", stderr=subprocess.DEVNULL)
    peaks, first, last = {}, {}, {}
    done = threading.Event()

    def poll():
        while not done.is_set():
            for bp in (white, black):
                p = bp.proc
                if p is not None and p.poll() is None:
                    hwm, rss = status_kb(p.pid, "VmHWM"), status_kb(p.pid, "VmRSS")
                    if hwm:
                        key = (bp.name, p.pid)
                        peaks[key] = max(peaks.get(key, 0), hwm)
                        first.setdefault(key, rss)
                        last[key] = rss
            time.sleep(0.1)

    t = threading.Thread(target=poll, daemon=True)
    t.start()
    r = play_game(white, black, a.start, a.time)
    done.set()
    t.join()
    maxrss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    print(f"arm={'fat' if a.fat else 'lean'} bot={a.bot} time={a.time} start={a.start} python={sys.version.split()[0]}")
    print(f"game: {r.result} ({r.reason}) after {r.plies} plies")
    print(f"parent VmHWM before the game: {parent_hwm / 1024:.0f} MB")
    for (name, pid), kb in sorted(peaks.items()):
        print(f"bot {name} pid {pid}: VmHWM {kb / 1024:.0f} MB (first sample RSS {first[(name, pid)] / 1024:.0f} MB,"
              f" last sample RSS {last[(name, pid)] / 1024:.0f} MB)")
    print(f"RUSAGE_CHILDREN ru_maxrss (check_bot's number): {maxrss / 1024:.0f} MB")


if __name__ == "__main__":
    main()
