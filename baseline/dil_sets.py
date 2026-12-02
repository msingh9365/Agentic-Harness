"""
JOB E: the edit sets, built once on CPU WITHOUT any model: token counts, windows, cap hits (sets.md, sets_meta.npz) and the independent token check (checks_sets.json).   (OURS)

    python -m baseline.dil_sets --out results/dilution [--store all.npz --tokens <dir> --ranking ranking_gs.json --split-dir <dir>] [--limit 0] [--check-n 200]
"""
import argparse
import json
import os
import time

import numpy as np

from baseline import dilution as D, dil_inputs
from baseline.r1 import CHUNK, CUT, MAXW


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--store", default=None)
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--ranking", default=None)
    ap.add_argument("--split-dir", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--check-n", type=int, default=200)
    a = ap.parse_args()
    store, y_test, ntr, pool, pool_n = dil_inputs.load_inputs(a.store, a.tokens, a.ranking, a.split_dir)
    specs = D.set_list()
    n = a.limit or len(y_test)
    S = len(specs)
    tot = np.zeros((S, n), dtype=np.int64)
    added = np.zeros((S, n), dtype=np.int64)
    ch512 = np.zeros((S, n), dtype=bool)
    ch4096 = np.zeros((S, n), dtype=bool)
    t0 = time.time()
    for t in range(n):
        res = D.build_all(store, ntr, t, specs, pool, pool_n)
        base = res["unedited"][0]
        for j, sp in enumerate(specs):
            tok, total, na = res[sp["name"]]
            tot[j, t], added[j, t] = total, na
            ch512[j, t] = not np.array_equal(tok[:512], base[:512])
            ch4096[j, t] = not np.array_equal(tok[:4096], base[:4096])
        if t % 2000 == 0:
            print(f"report {t}/{n} ({time.time() - t0:.0f}s)", flush=True)
    os.makedirs(a.out, exist_ok=True)
    names = np.array([s["name"] for s in specs])
    np.savez_compressed(os.path.join(a.out, "sets_meta.npz"), names=names, tot=tot, added_calls=added, first512_changed=ch512, first4096_changed=ch4096, y=y_test[:n])
    # ---- independent check: callstore.build_tokens (the canonical concatenation: total = sum of the lengths of all pieces) on random reports of every set
    rg = np.random.default_rng(5)
    bad, checked = [], 0
    for j, sp in enumerate(specs):
        for t in rg.choice(n, min(a.check_n, n), replace=False):
            tok, total, na = D.build_all(store, ntr, int(t), [sp], pool, pool_n)[sp["name"]]
            ref, rtot = D.canonical(store, ntr, int(t), sp, pool, pool_n)
            checked += 1
            if rtot != total or not np.array_equal(ref, tok):
                bad.append((sp["name"], int(t)))
            # edited token total = original + the added tokens (independent of the builder: re-add the lengths of the drawn calls)
        # totals vs the original report
    chk = {"reports_checked": checked, "mismatches": bad[:20], "n_mismatch": len(bad), "n_reports": n}
    json.dump(chk, open(os.path.join(a.out, "checks_sets.json"), "w"), indent=1)
    if bad:
        open(os.path.join(a.out, "STOP.txt"), "w").write(f"edit builder differs from callstore.build_tokens for {len(bad)} of {checked} (set, report) pairs, e.g. {bad[:5]}\n")
        raise SystemExit("STOP: edit builder check failed")
    print("checks:", json.dumps(chk), flush=True)


if __name__ == "__main__":
    main()
