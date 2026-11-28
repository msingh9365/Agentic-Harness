"""
R1-IMPROVE Step 3, clean April tables (April opening of this job: the chosen cell only; run once after results/groupsplit/r1_improve/choice.json is committed).   (OURS; the tables of baseline/gs_eval_r1.py with three models)

    python -m baseline.r1i_eval --runs <dir with r1ifin/seed<k>_epoch2_test_logits.npy> --out results/groupsplit/r1_improve [--boot 1000]

Models (10 seeds each, all trained on all 75,298 January reports): M3 (stored Stage I logits `f3_test`), R1-b (stored `results/groupsplit/r1/logits_r1.npz`), R1-d = the chosen cell of this job.
Pairs: R1-d - M3, R1-d - R1-b (both bootstraps, seeds each way; resolved = the cluster interval (1,000 resamples, numpy seed 0, groups = hash_apis) of pAUC@1e-2 excludes 0).
STOP (STOP.txt, exit) if an R1-d seed has April AUC < 0.6. Writes clean_tables.md, results.json (all numbers), logits_r1d.npz (scores only), bootstrap_stratified.json.
"""
import argparse
import json
import os

import numpy as np

from baseline import common as C, gap_final, padtest
from baseline.twolevel_eval import CLUSTER_HASH, april_meta, cluster_bootstrap
from baseline.v2pe_report import BOOT, COLS, md, metrics_of, ms

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEDS = list(range(10))
PRIMARY = "pauc@0.01"
NAME = {"f3": "M3 ATT+bal (final)", "r1": "R1-b (windowed M3, max over windows)", "r1d": "**R1-d (windowed M3, log-mean-exp over windows)**"}
STAGE_I = os.path.join(ROOT, "results", "groupsplit", "stage_fgh", "stage_i", "logits_fixed_models.npz")
R1_LOGITS = os.path.join(ROOT, "results", "groupsplit", "r1", "logits_r1.npz")


def load_new(runs, tag, epoch):
    z = {}
    for s in SEEDS:
        r = json.load(open(os.path.join(runs, tag, f"seed{s}.json")))
        assert r["mode"] == "final" and r["epochs"] == epoch and r["n_train"] == 75298 and r["tokenizer"] == "bpe50k_fix" and r["variant"] == "d" and r["lr"] == 1e-3 and r["split_hash_asserted"], (s, r["epochs"], r["n_train"])
        have = [f for f in os.listdir(os.path.join(runs, tag)) if f.startswith(f"seed{s}_epoch") and f.endswith("_test_logits.npy")]
        assert have == [f"seed{s}_epoch{epoch}_test_logits.npy"], (s, have)
        z[s] = np.load(os.path.join(runs, tag, have[0])).astype(np.float64).reshape(-1)
    return np.stack([z[s] for s in SEEDS])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--tag", default="r1ifin")
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    ch = json.load(open(os.path.join(a.out, "choice.json")))
    assert ch["improvement"] and ch["chosen"]["cfg"] == "d_lr1e-3" and ch["chosen"]["epoch"] == a.epochs, "choice.json does not name this cell"
    y = np.load(os.path.join(ROOT, "results", "logits", "labels.npz"))["y_test"].astype(int)
    fam, hsh, groups = april_meta()
    assert len(set(groups)) == 2509 and len(y) == len(fam)
    test = {"f3": np.load(STAGE_I)["f3_test"].astype(np.float64), "r1": np.load(R1_LOGITS)["r1_test"].astype(np.float64), "r1d": load_new(a.runs, a.tag, a.epochs)}
    for k in test:
        assert test[k].shape == (len(SEEDS), len(y)), (k, test[k].shape)
    from sklearn.metrics import roc_auc_score
    aucs = [roc_auc_score(y, test["r1d"][s_]) for s_ in SEEDS]
    os.makedirs(a.out, exist_ok=True)
    if min(aucs) < 0.6:
        open(os.path.join(a.out, "STOP.txt"), "w").write(f"STOP: R1-d seeds with April AUC < 0.6: {[s_ for s_ in SEEDS if aucs[s_] < 0.6]} (min {min(aucs):.3f})\n")
        raise SystemExit("STOP: an R1-d seed has April AUC < 0.6")
    order = ["f3", "r1", "r1d"]
    pairs = [("r1d", "f3"), ("r1d", "r1")]
    Z = {k: test[k] for k in order}
    T = {k: metrics_of(y, Z[k]) for k in Z}
    ens = {k: C.binary_metrics(y, Z[k].mean(0), decision=0.0) for k in Z}
    bs = gap_final.bootstrap(y, Z, a.boot, pairs=pairs)
    cd = cluster_bootstrap(y, groups, Z, pairs, a.boot)
    idx_of = {"pauc@0.01": 3, "tpr@0.01": 1, "tpr@0.001": 0, "auc": 2}
    L = ["### Clean April test, 10 seeds each, one evaluation per model: per-seed mean ± std (all models trained on all 75,298 January reports)", "",
         md([[NAME[k], len(T[k]["auc"])] + [ms(T[k][c], d) for c, _, d in COLS] for k in Z], ["model", "n"] + [c[1] for c in COLS]), "",
         "(F1 is at logit 0, i.e. P(malware) 0.5. TPR@1e-2 is the detection at the clean 1% threshold, set on the April benign scores of each model and seed, so the 1% clean false-positive rate holds by construction.)", "", "10-seed ensembles (mean logit):", "",
         md([[NAME[k], f"{ens[k]['tpr@0.001']:.3f}", f"{ens[k]['tpr@0.01']:.3f}", f"{ens[k]['auc']:.4f}", f"{ens[k]['f1@0.5']:.3f}", f"**{ens[k]['pauc@0.01']:.3f}**", f"{ens[k]['pauc@0.001']:.3f}"] for k in Z], ["model", "TPR@1e-3", "TPR@1e-2", "AUC", "F1", "**pAUC@1e-2**", "pAUC@1e-3"]), ""]
    rows, cl = [], {}
    for (n, b) in pairs:
        for c, lbl, d in BOOT:
            dd = T[n][c] - T[b][c]
            ps = bs["ps"]["diffs"][f"{n} - {b}"][c]
            if c not in idx_of:
                continue
            lo, hi = np.percentile(cd[(n, b)][:, idx_of[c]], [2.5, 97.5])
            res = ("**RESOLVED " + ("better" if dd.mean() > 0 else "worse") + "**" if (lo > 0 or hi < 0) else "not resolved") if c == PRIMARY else ("cluster CI excludes 0 (descriptive)" if (lo > 0 or hi < 0) else "cluster CI contains 0 (descriptive)")
            cl[f"{n}-{b}|{c}"] = {"mean": float(dd.mean()), "strat_lo": float(ps["lo"]), "strat_hi": float(ps["hi"]), "cluster_lo": float(lo), "cluster_hi": float(hi), "seeds_up": int((dd > 0).sum()), "seeds_down": int((dd < 0).sum())}
            rows.append([f"{n} − {b}", lbl, f"{100 * dd.mean():+.2f}", f"[{100 * ps['lo']:+.2f}, {100 * ps['hi']:+.2f}]", f"[{100 * lo:+.2f}, {100 * hi:+.2f}]", f"{int((dd > 0).sum())} up / {int((dd < 0).sum())} down", res])
    L += ["### Differences (points ×100; mean of the 10 per-seed differences; stratified and cluster 95% CI; seeds going each way). **Resolved = the CLUSTER interval of pAUC@1e-2 excludes 0.** The seed pairing is by index only (different training runs).", "",
          md(rows, ["difference", "metric", "mean difference", "stratified 95% CI", "cluster 95% CI", "seeds", "outcome"]), ""]
    thr = {k: np.array([padtest.thresholds(Z[k][s], y, 0.01) for s in SEEDS]) for k in Z}
    flag = {k: Z[k] > thr[k][:, None] for k in Z}
    frows = [[g, int((fam == g).sum())] + [f"{100 * flag[k][:, fam == g].mean(1).mean():.1f} ± {100 * flag[k][:, fam == g].mean(1).std(ddof=1):.1f}" for k in Z] for g in sorted(set(fam))]
    L += ["### Detection rate per family, thresholds on the APRIL benign scores (%; clean and windows_syswow64 = false-positive rate, equal to the target BY CONSTRUCTION)", "", md(frows, ["family", "n"] + [NAME[k] for k in Z]), ""]
    cm, coin = hsh == CLUSTER_HASH, fam == "coinminer"
    crow = []
    for k in Z:
        sh = flag[k][:, cm].mean(1)
        crow.append([NAME[k], f"{int((sh > 0.5).sum())}/10", f"{100 * flag[k][:, coin & ~cm].mean(1).mean():.1f}"])
    L += [f"### The coinminer cluster ({int(cm.sum())} April reports with one hash_apis; one input counted {int(cm.sum())} times)", "", md(crow, ["model", "seeds flagging the cluster (more than half above the 1% threshold)", "TPR of the other coinminer reports (%)"]), ""]
    open(os.path.join(a.out, "clean_tables.md"), "w").write("\n".join(L) + "\n")
    json.dump({"test": {k: {c: v.round(6).tolist() for c, v in m_.items()} for k, m_ in T.items()}, "ensemble": {k: {c: v for c, v in m_.items() if c != "roc_on_grid"} for k, m_ in ens.items()}, "pairs": cl, "min_r1d_april_auc": float(min(aucs)),
               "checks": {"r1d_seed_auc": aucs}}, open(os.path.join(a.out, "results.json"), "w"), indent=1)
    json.dump(bs, open(os.path.join(a.out, "bootstrap_stratified.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(a.out, "logits_r1d.npz"), r1d_test=test["r1d"].astype(np.float32))
    print("\n".join(L))


if __name__ == "__main__":
    main()
