"""
JOB J (results/families/NOTES.md section 4): LGBM-MC, an 8-class LightGBM on API-name counts (the C1' features of baseline/c1_lgbm.py), fixed settings, CPU.   (OURS)

    python -m baseline.fam_lgbm --store <all.npz of bpe50k_fix> --labels <labels.npz> --split-dir <dir with split.npz> --out <dir>

LGBMClassifier(objective="multiclass", n_estimators=300, num_leaves=31, learning_rate=0.05, random_state=0), plain (no class weights), no tuning.
(1) context only: the same model fitted on the fold-9 training part, validation macro-F1 (January only);
(2) the model on ALL January, raw scores [3, 17402, 8] for the sets clean, random_20_prepend, random_100_prepend (count edits exactly as c1_lgbm: the names of the drawn
    calls of the Stage J sampler are added to the counts; reports without calls unedited). The April scores are written, not evaluated (baseline/fam_eval.py does that once).
"""
import argparse
import json
import os
import time

import numpy as np

from baseline import callstore as CS, groupsplit as G
from baseline.c1_lgbm import counts
from baseline.make_pad import plan_test_row

NTR, NTE, K = 75298, 17402, 8
SETS = [("clean", "none", 0, None), ("random_20_prepend", "random", 20, "prepend"), ("random_100_prepend", "random", 100, "prepend")]


def mk(nj=4):
    import lightgbm as lgb
    return lgb.LGBMClassifier(objective="multiclass", n_estimators=300, num_leaves=31, learning_rate=0.05, random_state=0, n_jobs=nj, verbose=-1)


def main():
    from sklearn.metrics import f1_score
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--split-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    store = CS.CallStore.load(a.store)
    n_names = len(store.names)
    lab = np.load(a.labels)
    ym, y = lab["ym_train"].astype(int), lab["y_train"].astype(int)
    assert len(ym) == NTR and len(store) == NTR + NTE and np.array_equal(y, (ym > 0).astype(int))
    trn, val = G.val_slice(os.path.join(a.split_dir, "split.npz"), os.path.join(a.split_dir, "split_hash.json"))
    t0 = time.time()
    Xtr = counts(store, np.arange(NTR), n_names)
    print(f"features {n_names}; January {Xtr.shape} ({time.time() - t0:.0f}s)", flush=True)
    assert n_names == 2856, n_names
    # (1) fold 9, context only
    m9 = mk().fit(Xtr[trn], ym[trn])
    pv = m9.predict(Xtr[val], raw_score=True)
    f_val = float(f1_score(ym[val], pv.argmax(1), average="macro", labels=list(range(K)), zero_division=0))
    pc_val = [float(v) for v in f1_score(ym[val], pv.argmax(1), average=None, labels=list(range(K)), zero_division=0)]
    print(f"fold-9 validation macro-F1 {f_val:.4f} ({time.time() - t0:.0f}s)", flush=True)
    del m9
    # (2) all January
    m = mk().fit(Xtr, ym)
    print(f"all-January model fitted ({time.time() - t0:.0f}s)", flush=True)
    Xte = counts(store, np.arange(NTR, NTR + NTE), n_names)
    pool = np.array([int(r) for r in val if y[r] == 0 and store.n_calls(int(r)) > 0], dtype=np.int64)
    assert len(pool) == 3161
    pool_n = np.array([store.n_calls(int(r)) for r in pool], dtype=np.int64)
    pool_names = [store.seg_name[int(store.rep_seg[int(r)]) + 1:int(store.rep_seg[int(r)]) + 1 + store.n_calls(int(r))] for r in pool]
    Z = []
    for name, kind, k, mode in SETS:
        X = Xte.copy()
        if kind == "random":
            for t in range(NTE):
                n = store.n_calls(NTR + t)
                if n == 0:
                    continue
                for pr, c in plan_test_row(t, k, mode, n, pool_n)["draws"]:
                    X[t, pool_names[pr][c]] += 1
        Z.append(m.predict(X, raw_score=True).astype(np.float32))
        print(f"set {name} scored", flush=True)
    Z = np.stack(Z)
    assert Z.shape == (3, NTE, K)
    np.savez_compressed(os.path.join(a.out, "lgbm_mc_april.npz"), z=Z, names=np.array([s[0] for s in SETS]))
    m.booster_.save_model(os.path.join(a.out, "lgbm_mc_model.txt"))
    json.dump({"settings": {"objective": "multiclass", "n_estimators": 300, "num_leaves": 31, "learning_rate": 0.05, "random_state": 0, "class_weight": None},
               "n_features": n_names, "fold9_val_macro_f1": f_val, "fold9_val_f1_per_class": pc_val, "sets": [s[0] for s in SETS], "seconds": round(time.time() - t0, 1),
               "note": "single deterministic model; April scores written, evaluated only by fam_eval (April opening 38)"}, open(os.path.join(a.out, "lgbm_mc_summary.json"), "w"), indent=1)
    print("done", flush=True)


if __name__ == "__main__":
    main()
