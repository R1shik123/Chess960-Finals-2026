"""Manual entry point for the 100 + 100 + 100 finals protocol. Run from work/finals."""
import argparse
import json
import os
import random
import statistics
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from contextlib import contextmanager
from pathlib import Path

from match8 import kit, match, sha

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "series2600"
LEGACY = ROOT / "one-duel"
SEED = 15122600
FILES = [ROOT / (name + ".py") for name in ("one", "time10", "sf2600")]
FILES += [kit / p for p in ("core/config.py", "core/variants.py", "core/referee.py",
                            "core/worker.py", "core/bot_runner.py", "tools/match.py",
                            "practice/_stockfish.py")]
MANIFEST = OUT / "plan.json"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def lines(path):
    if not path.exists():
        return []
    with path.open("rb") as f:
        return [json.loads(line) for line in f if line.endswith(b"\n")]


def save(path, value):
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(value, indent=1), encoding="utf-8")
    tmp.replace(path)


@contextmanager
def exclusive(name):
    # An OS lock is released if the worker crashes. Keep the tiny lock file.
    with (OUT / (name + ".lock")).open("a+b") as stream:
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def engine():
    found = list((ROOT.parent / "sf-audit/stockfish").glob("*.exe"))
    if len(found) != 1:
        raise RuntimeError("Expected one Stockfish executable")
    return found[0]


def hashes():
    return {p.relative_to(ROOT.parent).as_posix(): sha(p) for p in FILES}


def plan():
    old = load(LEGACY / "protocol.json")
    if (old["a"], old["b"], old["kit"], old["variant"], old["clock"], len(old["starts"])) != (
        sha(FILES[0]), sha(FILES[1]), sha(kit / "core/variants.py"), "standard", 1, 16
    ):
        raise ValueError("Legacy protocol changed")
    blocked = set(old["starts"]) | {217, 790, 144, 919, 601, 472}
    for file in ("ladder-pilot/protocol.json", "lap-plan-ladder.json", "trial1/protocol.json"):
        blocked.update(load(file)["starts"])
    for file in ("first200/schedule.json", "lap-first200-schedule.json", "cross/schedule.json"):
        blocked.update(j["position"] for j in load(file)["jobs"])
    for file in ("learn.jsonl", "supp.jsonl"):
        blocked.update(row[0] for row in lines(Path(file)))
    blocked.update(row[0] for row in load("queen-panel.json"))
    for file in ("screen-set.json", "followup-set.json", "caution-set.json"):
        blocked.update(row[0] for row in load(file)["rows"])
    sample = random.Random(SEED).sample(sorted(set(range(960)) - blocked), 84)
    duel = old["starts"] + sample[:34]
    controls = sample[34:]
    jobs = []

    def add(pos, white, a, b):
        i = len(jobs) + 1
        jobs.append(dict(game=i, position=pos, a_white=white, a=a, b=b, time=1.0,
                         seed=old["seed"] if i <= 32 else SEED,
                         max_plies=200, variant="standard"))

    for pos in duel:
        for white in (True, False):
            add(pos, white, "one", "time10")
    for index, pos in enumerate(controls):
        for white in (True, False):
            order = ["one", "time10"]
            if index % 2 == int(white):
                order.reverse()
            for name in order:
                add(pos, white, name, "sf2600")
    return dict(hashes=hashes(), sf=sha(engine()), jobs=jobs)


def validate(g, jobs):
    i = g["game"]
    if not 1 <= i <= len(jobs):
        raise ValueError(f"Bad game ID {i}")
    for key, expected in jobs[i-1].items():
        if key != "max_plies" and g[key] != expected:
            raise ValueError(f"Game {i} has a different {key}")
    score = {"1-0": 1, "1/2-1/2": 0.5, "0-1": 0}[g["result"]]
    if not g["a_white"]:
        score = 1 - score
    if score != g["a_score"] or not g["pgn"]:
        raise ValueError(f"Invalid result for {i}")


def results(cfg):
    rows = lines(LEGACY / "games.jsonl")
    if any(g["game"] > 32 for g in rows):
        raise ValueError("Unexpected legacy game")
    rows.extend(load(p) for p in sorted(OUT.glob("game-*.json")))
    for row in rows:
        validate(row, cfg["jobs"])
    if len(set(g["game"] for g in rows)) != len(rows):
        raise ValueError("Duplicate game")
    return sorted(rows, key=lambda g: g["game"])


def execute(job, cfg):
    if hashes() != cfg["hashes"]:
        raise RuntimeError("Frozen bot or kit changed")
    paths = {s + "_path": str(ROOT / (job[s] + ".py")) for s in ("a", "b")}
    row = match.play_one(dict(job, **paths))
    validate(row, cfg["jobs"])
    file = OUT / f"game-{row['game']:03}.json"
    if file.exists():
        raise RuntimeError(f"Duplicate output {file}")
    save(file, row)
    if row["error"]:
        (OUT / "HOLD").touch()
    return row


def launch(cfg, workers):
    sf = engine()
    if sha(sf) != cfg["sf"] or hashes() != cfg["hashes"]:
        raise RuntimeError("Pinned setup changed")
    os.environ["STOCKFISH_PATH"] = str(sf)
    done = {g["game"] for g in results(cfg)}
    waiting_from = None
    with ThreadPoolExecutor(workers) as pool:
        running = {}
        while running or len(done) < 300:
            if (OUT / "HOLD").exists():
                break
            if any(i not in done for i in range(1, 33)):
                for g in lines(LEGACY / "games.jsonl"):
                    validate(g, cfg["jobs"])
                    if g["game"] <= 32:
                        done.add(g["game"])
            legacy_active = any(i not in done for i in range(1, 33))
            capacity = max(0, workers - int(legacy_active))
            end = 100 if len(done.intersection(range(1, 101))) < 100 else 300
            for i in range(33, end + 1):
                if len(running) >= capacity:
                    break
                if i not in done and i not in running.values():
                    running[pool.submit(execute, cfg["jobs"][i-1], cfg)] = i
            if not running:
                if len(done) == 300:
                    break
                if legacy_active:
                    if waiting_from is None:
                        print("Waiting for the independent one-duel worker", flush=True)
                        waiting_from = time.monotonic()
                    if time.monotonic() - (waiting_from or 0) > 600 and time.time() - (LEGACY / "games.jsonl").stat().st_mtime > 600:
                        raise RuntimeError("Resume stalled one-duel before benchmarking")
                    time.sleep(10)
                    continue
                continue
            finished, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in finished:
                row = future.result()
                done.add(running.pop(future))
                print(time.strftime("%H:%M:%S"), row["game"], row["reason"], flush=True)
    status(cfg)


def interval(values):
    if len(values) < 5:
        return "pending"
    rng = random.Random(SEED)
    means = sorted(statistics.fmean(rng.choices(values, k=len(values))) for _ in range(4000))
    return f"{statistics.fmean(values):+.1%} [{means[100]:+.1%}, {means[-101]:+.1%}]"


def status(cfg, rows=None):
    if rows is None:
        rows = results(cfg)
    groups = defaultdict(list)
    for g in rows:
        groups[g["position"]].append(g)
    duel = [g for g in rows if g["game"] <= 100]
    print("HOLD" if (OUT / "HOLD").exists() else "Complete" if len(rows)==300 else "Progress",
          len(rows), "/300  legacy", sum(g["game"] <= 32 for g in rows), "/32")
    for label, subset in [
        ("One v time10", duel),
        ("additional 68", [g for g in duel if g["game"] > 32]),
        ("One v SF", [g for g in rows if g["game"] > 100 and g["a"] == "one"]),
        ("time10 v SF", [g for g in rows if g["game"] > 100 and g["a"] == "time10"]),
    ]:
        scores = [g["a_score"] for g in subset]
        if scores:
            print(label, "W/D/L", *(scores.count(s) for s in (1, .5, 0)),
                  f"score {statistics.mean(scores):.1%}", "flags either side", sum(bool(g["error"]) for g in subset))
    for size, title in ((2, "duel vs 50%"), (4, "SF difference")):
        blocks = [v for v in groups.values() if len(v)==size and (v[0]["game"]<=100)==(size==2)]
        if not blocks:
            continue
        def diff(group):
            return sum(g["a_score"] * (1 if g["a"]=="one" else -1) for g in group)/2 - (0.5 if size==2 else 0)
        print(title, "complete starts", len(blocks), "95% bootstrap", interval([diff(v) for v in blocks]))
        if any(g["error"] for v in blocks for g in v):
            print("clean starts", interval([diff(v) for v in blocks if all(not g["error"] for g in v)]))
    print("Reviewed", len(list(OUT.glob("audit-*.json"))), "of", len(rows))


def review(cfg):
    from audit import audit, chess
    if sha(engine()) != cfg["sf"]:
        raise RuntimeError("Analysis engine changed")
    while not (OUT / "HOLD").exists():
        rows = results(cfg)
        todo = [g for g in rows if not (OUT / f"audit-{g['game']:03}.json").exists()]
        if todo:
            with chess.engine.SimpleEngine.popen_uci(str(engine())) as sf:
                sf.configure({"Threads": 1, "Hash": 16})
                for g in todo:
                    if (OUT / "HOLD").exists():
                        return
                    data = {} if g["error"] else audit(sf, g)
                    save(OUT / f"audit-{g['game']:03}.json",
                         dict(game=g["game"], position=g["position"], error=g["error"], **data))
        if len(rows) == 300:
            break
        time.sleep(45)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["prepare", "status", "run", "review"])
    parser.add_argument("--workers", type=int, choices=range(1, 17), default=2)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    if args.action == "prepare":
        cfg = plan()
        if MANIFEST.exists() and cfg != load(MANIFEST):
            raise RuntimeError("Frozen plan differs")
        if not MANIFEST.exists():
            save(MANIFEST, cfg)
        status(cfg)
        return
    cfg = load(MANIFEST)
    if args.action == "status":
        status(cfg)
    else:
        with exclusive(args.action):
            if args.action == "run":
                launch(cfg, args.workers)
            else:
                review(cfg)


if __name__ == "__main__":
    main()
