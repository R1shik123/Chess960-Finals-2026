"""Regression (Codex review 9 Dec): R2 -> R1 -> R2 in ONE process. The R1 run must restore the base parameters and spend
zero verifier nodes; the R2 runs must apply the overlay. Run: python tools/test_policy_clock.py [path/to/bot.py]"""
import importlib.util, sys, chess
spec = importlib.util.spec_from_file_location("pc", sys.argv[1] if len(sys.argv) > 1 else "my_bot/bot.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
base = B.RFP_MARGIN; B.R2_PARAMS = {"RFP_MARGIN": base + 33}
has_v = hasattr(B, "USE_VERIFY")
if has_v: B.USE_VERIFY = True
b = chess.Board("r1bq1rk1/pp2bppp/2n1pn2/3p4/2PP4/2N1PN2/PP2BPPP/R2QKB1R w KQ - 0 9", chess960=True)
ok = True
for clock in (0.5, 0.25, 0.5):
    B.POLICY_CLOCK = clock; B.NODE_LIMIT = 6000
    if has_v: B.VERIFY_STATS[:] = [0] * len(B.VERIFY_STATS)
    B.get_move(b.copy(), 600.0)
    want = base + 33 if clock >= 0.45 else base
    vn = B.VERIFY_STATS[8] if has_v else 0
    good = B.RFP_MARGIN == want and (clock >= 0.45 or vn == 0)
    ok &= good
    print(f"clock {clock}: RFP_MARGIN {B.RFP_MARGIN} (want {want}), verifier nodes {vn} -> {'OK' if good else 'FAIL'}")
B.POLICY_CLOCK = None
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
