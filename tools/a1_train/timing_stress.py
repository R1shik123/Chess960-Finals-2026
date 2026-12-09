"""Timing stress test (A1): P worker processes each play real moves (get_move at the real clock) on game positions at
the same time, to see how far past the limit a move returns when the CPU is contended (worse than the arena's one
1-CPU quota per container). Prints the return-vs-limit distribution per configuration.
Usage: python tools/a1_train/timing_stress.py --bot B.py [--clock 0.25] [--procs 2] [--moves 150] [--opt HARD_MARGIN=-0.010 --opt HARD_STOP=1.1]"""
import argparse, csv, importlib.util, multiprocessing as mp, random, time, chess
ap = argparse.ArgumentParser(); ap.add_argument("--bot", default="my_bot/bot.py"); ap.add_argument("--clock", type=float, default=0.25)
ap.add_argument("--procs", type=int, default=2); ap.add_argument("--moves", type=int, default=150); ap.add_argument("--opt", action="append", default=[])
a = ap.parse_args()
def worker(seed, q):
    spec = importlib.util.spec_from_file_location(f"b{seed}", a.bot); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
    for o in a.opt:
        k, v = o.split("="); setattr(B, k, type(getattr(B, k))(float(v)))
    rows = list(csv.reader(open("runs/a1_train/positions.csv"))); random.Random(seed).shuffle(rows)
    out = []
    for _, f, _ in rows[:a.moves]:
        b = chess.Board(f, chess960=True); t0 = time.perf_counter(); B.get_move(b, a.clock); out.append(1000 * (time.perf_counter() - t0 - a.clock))
    q.put(out)
if __name__ == "__main__":
    q = mp.Queue(); ps = [mp.Process(target=worker, args=(s, q)) for s in range(a.procs)]
    [p.start() for p in ps]; res = []
    for _ in ps: res += q.get()
    [p.join() for p in ps]; res.sort(); n = len(res)
    print(f"{a.procs} procs x {a.moves} moves at {a.clock} s {' '.join(a.opt) or '(defaults)'}: return vs limit median {res[n // 2]:+.1f} ms, "
          f"p99 {res[int(0.99 * n) - 1]:+.1f}, p99.9 {res[min(n - 1, int(0.999 * n))]:+.1f}, max {res[-1]:+.1f} ms; over +50 ms: {sum(1 for x in res if x > 50)}")
