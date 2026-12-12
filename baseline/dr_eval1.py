"""
JOB G Part 1 evaluation (April opening 35 = G1): leave-one-family-out against the final ("seen") M1 and M3.   (OURS)

    python -m baseline.dr_eval1 --runs <dir(s) holding p1/> --out results/drift [--boot 1000]

Reads the April logits written by baseline/dr_train.py (p1/<model>_f<code>/seed<k>_april.npy, code 0 = D1) and the stored final logits (results/groupsplit/stage_fgh/stage_i/logits_fixed_models.npz, f1 = M1, f3 = M3, seeds 0-2).
Checks first (STOP.txt and no number is written if one fails): D1 reproduces the stored logits (2e-3), every run's json says 0 reports of the held-out family in training and 24,668 benign, the logit arrays are finite
with shape (17,402,), no LOFO model has AUC < 0.6 on its clean set (April without the malware of the held-out family).
Metrics on logits (common.roc_summary): [TPR@1e-3, detection = TPR@1e-2, AUC, pAUC@1e-2, pAUC@1e-3]; family set = April malware of the family + ALL April benign. Gap = LOFO - seen, same seed index.
Cluster bootstrap (cells = (hash_apis group, class), resampled within class, numpy default_rng(0), 1,000 resamples, thresholds recomputed per resample): ONE resample of the whole April set per draw, restricted to each family's set,
so the same draw serves all 7 families. Main contrast = Gap(M3) - Gap(M1) per family and the unweighted mean over the 7 families. Resolved = the 95% cluster interval of pAUC@1e-2 excludes 0.
"""
import argparse
import json
import os

import numpy as np

from baseline import common as C
from baseline.twolevel_eval import april_meta
from baseline.v2pe_report import md

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FAM = {1: "backdoor", 2: "coinminer", 3: "dropper", 4: "keylogger", 5: "ransomware", 6: "rat", 7: "trojan"}
MODELS = ["m1", "m3"]
SEEDS = [0, 1, 2]
MET = ["tpr@1e-3", "detection (TPR@1e-2)", "auc", "pauc@1e-2", "pauc@1e-3"]
P = 3                                   # index of pAUC@1e-2
LOGITS = os.path.join(ROOT, "results", "groupsplit", "stage_fgh", "stage_i", "logits_fixed_models.npz")


def stop(out, msg):
    open(os.path.join(out, "STOP.txt"), "a").write(f"Part 1: {msg}\n")
    raise SystemExit("STOP: " + msg)


def find(runs, rel):
    f = [os.path.join(d, rel) for d in runs if os.path.exists(os.path.join(d, rel))]
    assert len(f) == 1, (rel, f)
    return f[0]


def rs(y, z):
    return C.roc_summary(y, z)


def fmt(v, d=1):
    return f"{100 * v:+.{d}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    y = np.load(os.path.join(ROOT, "results", "logits", "labels.npz"))["y_test"].astype(int)
    fam_names, _, groups = april_meta()
    code = np.zeros(len(y), dtype=int)
    for c, n in FAM.items():
        code[fam_names == n] = c
    assert np.array_equal(y, (code > 0).astype(int)) and len(y) == 17402
    assert np.bincount(code, minlength=8).tolist() == [8003, 1940, 1684, 252, 1041, 2139, 1258, 1085]
    st = np.load(LOGITS)
    seen = {"m1": st["f1_test"][:3].astype(np.float64), "m3": st["f3_test"][:3].astype(np.float64)}
    chk = {"d1": {}, "runs": {}, "auc_clean": {}}
    # ---- checks
    for m in MODELS:
        j = json.load(open(find(a.runs, f"p1/{m}_f0/seed0.json")))
        z = np.load(find(a.runs, f"p1/{m}_f0/seed0_april.npy")).astype(np.float64)
        d = float(np.abs(z - seen[m][0]).max())
        chk["d1"][m] = {"max_abs_diff": d, "ok": bool(d <= 2e-3), "kernel_value": j.get("d1_max_abs_diff_to_stored")}
        if d > 2e-3:
            json.dump(chk, open(os.path.join(a.out, "checks_lofo.json"), "w"), indent=1)
            stop(a.out, f"D1 failed for {m}: max |logit - stored| = {d:.2e} > 2e-3; no LOFO number is evaluated")
    Z = {}
    for m in MODELS:
        for f in FAM:
            for s in SEEDS:
                jf, zf = f"p1/{m}_f{f}/seed{s}.json", f"p1/{m}_f{f}/seed{s}_april.npy"
                j = json.load(open(find(a.runs, jf)))
                z = np.load(find(a.runs, zf)).astype(np.float64)
                ok = (j["family_reports_in_training"] == 0 and j["benign_in_training"] == 24668 and j["n_train"] == 75298 - {1: 11061, 2: 6891, 3: 8243, 4: 4378, 5: 9627, 6: 1697, 7: 8733}[f]
                      and z.shape == (17402,) and bool(np.isfinite(z).all()) and j["epochs"] == {"m1": 1, "m3": 3}[m] and j["pool_reports"] == (21507 if m == "m3" else j["pool_reports"]))
                chk["runs"][f"{m}_f{f}_s{s}"] = bool(ok)
                if not ok:
                    json.dump(chk, open(os.path.join(a.out, "checks_lofo.json"), "w"), indent=1)
                    stop(a.out, f"run check failed for {m} family {f} seed {s}")
                clean = code != f
                auc = float(rs(y[clean], z[clean])[2])
                chk["auc_clean"][f"{m}_f{f}_s{s}"] = auc
                if auc < 0.6:
                    json.dump(chk, open(os.path.join(a.out, "checks_lofo.json"), "w"), indent=1)
                    stop(a.out, f"collapse: {m} family {f} seed {s} AUC {auc:.3f} < 0.6 on its clean set")
                Z[(m, f, s)] = z
    chk["all_ok"] = True
    json.dump(chk, open(os.path.join(a.out, "checks_lofo.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(a.out, "scores_lofo.npz"), **{f"{m}_f{f}_s{s}": Z[(m, f, s)].astype(np.float32) for (m, f, s) in Z})
    # ---- point estimates
    def lofo(m, f):
        return np.stack([Z[(m, f, s)] for s in SEEDS])
    names = ["m1_lofo", "m1_seen", "m3_lofo", "m3_seen"]
    T, Cl = {}, {}
    for f in FAM:
        sel = (code == f) | (code == 0)
        cl = code != f
        for m in MODELS:
            T[(m, f, "lofo")] = np.array([rs(y[sel], z[sel]) for z in lofo(m, f)])
            T[(m, f, "seen")] = np.array([rs(y[sel], z[sel]) for z in seen[m]])
            Cl[(m, f, "lofo")] = np.array([rs(y[cl], z[cl]) for z in lofo(m, f)])
            Cl[(m, f, "seen")] = np.array([rs(y[cl], z[cl]) for z in seen[m]])
    gap = {(m, f): T[(m, f, "lofo")] - T[(m, f, "seen")] for m in MODELS for f in FAM}          # [3 seeds, 5 metrics]
    # ---- cluster bootstrap
    members = {}
    for c in (0, 1):
        idx = np.where(y == c)[0]
        u, inv = np.unique(groups[idx], return_inverse=True)
        members[c] = [idx[inv == k] for k in range(len(u))]
    rng = np.random.default_rng(0)
    D = np.zeros((a.boot, len(FAM), 4, 5))                                                      # mean over seeds of the metrics: [draw, family, (m1 lofo, m1 seen, m3 lofo, m3 seen), metric]
    zs = {"m1_lofo": {f: lofo("m1", f) for f in FAM}, "m1_seen": {f: seen["m1"] for f in FAM}, "m3_lofo": {f: lofo("m3", f) for f in FAM}, "m3_seen": {f: seen["m3"] for f in FAM}}
    for b in range(a.boot):
        sel_all = np.concatenate([np.concatenate([members[c][i] for i in rng.integers(0, len(members[c]), len(members[c]))]) for c in (0, 1)])
        for fi, f in enumerate(FAM):
            sub = sel_all[(code[sel_all] == f) | (code[sel_all] == 0)]
            ys = y[sub]
            for ni, n in enumerate(names):
                D[b, fi, ni] = np.mean([rs(ys, z[sub]) for z in zs[n][f]], axis=0)
        if b % 100 == 0:
            print(f"  cluster bootstrap {b}/{a.boot}", flush=True)
    gap_d = {m: D[:, :, 2 * i] - D[:, :, 2 * i + 1] for i, m in enumerate(MODELS)}               # [draw, family, metric]
    con_d = gap_d["m3"] - gap_d["m1"]
    con_mean_d = con_d.mean(1)                                                                   # average over the 7 families, per draw
    pct = lambda v: np.percentile(v, [2.5, 97.5], axis=0)
    # ---- tables
    L = ["# Part 1: leave one family out (April opening 35; 3 seeds per cell; Gap = LOFO model minus the final model on the same family, same seed index)", "",
         "Family set = April malware of the family + ALL April benign reports. Detection = TPR at the 1% FPR threshold set on the April benign reports. Values in points x100 are marked; otherwise 0-1 scale. Mean ± SD over 3 seeds.", ""]
    res = {"families": {}, "mean_over_families": {}}
    for m in MODELS:
        rows = []
        for f in FAM:
            tl, ts, g = T[(m, f, "lofo")], T[(m, f, "seen")], gap[(m, f)]
            fi = list(FAM).index(f)
            lo, hi = pct(gap_d[m][:, fi])
            up = int((g[:, P] > 0).sum()); dn = int((g[:, P] < 0).sum())
            res_f = "**RESOLVED " + ("better" if g[:, P].mean() > 0 else "worse") + "**" if (lo[P] > 0 or hi[P] < 0) else "not resolved"
            rows.append([FAM[f], int((code == f).sum()), f"{ts[:, P].mean():.3f} ± {ts[:, P].std(ddof=1):.3f}", f"{tl[:, P].mean():.3f} ± {tl[:, P].std(ddof=1):.3f}",
                         f"{fmt(g[:, P].mean())} [{fmt(lo[P])}, {fmt(hi[P])}]", f"{up} up / {dn} down", res_f,
                         f"{ts[:, 1].mean():.3f}", f"{tl[:, 1].mean():.3f}", f"{fmt(g[:, 1].mean())} [{fmt(lo[1])}, {fmt(hi[1])}]",
                         f"{ts[:, 2].mean():.4f}", f"{tl[:, 2].mean():.4f}"])
            res["families"].setdefault(FAM[f], {})[m] = {"pauc_seen": ts[:, P].tolist(), "pauc_lofo": tl[:, P].tolist(), "gap": {MET[i]: g[:, i].tolist() for i in range(5)},
                                                          "gap_mean": {MET[i]: float(g[:, i].mean()) for i in range(5)}, "gap_ci": {MET[i]: [float(lo[i]), float(hi[i])] for i in range(5)}, "outcome": res_f}
        L += [f"## {'M1 (flatten head, final v2-PE)' if m == 'm1' else 'M3 (attention pooling + balanced padding)'}", "",
              md(rows, ["family", "April reports", "pAUC@1e-2 seen", "pAUC@1e-2 LOFO", "gap pAUC (points) [cluster 95% CI]", "seeds", "outcome", "detection seen", "detection LOFO", "gap detection (points) [CI]", "AUC seen", "AUC LOFO"]), ""]
    rows, rows_d = [], []
    for fi, f in enumerate(FAM):
        g1, g3 = gap[("m1", f)], gap[("m3", f)]
        cd = g3 - g1
        lo, hi = pct(con_d[:, fi])
        up, dn = int((cd[:, P] > 0).sum()), int((cd[:, P] < 0).sum())
        out_ = "**RESOLVED " + ("M3 loses less" if cd[:, P].mean() > 0 else "M3 loses more") + "**" if (lo[P] > 0 or hi[P] < 0) else "not resolved"
        rows.append([FAM[f], fmt(g1[:, P].mean()), fmt(g3[:, P].mean()), f"{fmt(cd[:, P].mean())} [{fmt(lo[P])}, {fmt(hi[P])}]", f"{up} up / {dn} down", out_,
                     f"{fmt(cd[:, 1].mean())} [{fmt(lo[1])}, {fmt(hi[1])}]"])
        res["families"][FAM[f]]["contrast_m3_minus_m1"] = {"mean": {MET[i]: float(cd[:, i].mean()) for i in range(5)}, "ci": {MET[i]: [float(lo[i]), float(hi[i])] for i in range(5)}, "outcome": out_, "seeds_up": up, "seeds_down": dn}
    cdm = np.mean([gap[("m3", f)] - gap[("m1", f)] for f in FAM], axis=0)
    lo, hi = pct(con_mean_d)
    up, dn = int((cdm[:, P] > 0).sum()), int((cdm[:, P] < 0).sum())
    out_ = "**RESOLVED " + ("M3 loses less" if cdm[:, P].mean() > 0 else "M3 loses more") + "**" if (lo[P] > 0 or hi[P] < 0) else "not resolved"
    rows.append(["**mean of the 7 families**", fmt(np.mean([gap[("m1", f)][:, P].mean() for f in FAM])), fmt(np.mean([gap[("m3", f)][:, P].mean() for f in FAM])), f"{fmt(cdm[:, P].mean())} [{fmt(lo[P])}, {fmt(hi[P])}]",
                 f"{up} up / {dn} down", out_, f"{fmt(cdm[:, 1].mean())} [{fmt(lo[1])}, {fmt(hi[1])}]"])
    res["mean_over_families"] = {"gap_m1_pauc": float(np.mean([gap[("m1", f)][:, P].mean() for f in FAM])), "gap_m3_pauc": float(np.mean([gap[("m3", f)][:, P].mean() for f in FAM])),
                                 "contrast_mean": {MET[i]: float(cdm[:, i].mean()) for i in range(5)}, "contrast_ci": {MET[i]: [float(lo[i]), float(hi[i])] for i in range(5)}, "outcome": out_, "seeds_up": up, "seeds_down": dn}
    L += ["## Main contrast: (M3 gap) minus (M1 gap) in pAUC@1e-2 (points; positive = M3 loses less on an unseen family)", "",
          md(rows, ["family", "M1 gap", "M3 gap", "M3 gap - M1 gap [cluster 95% CI]", "seeds", "outcome", "same, detection [CI]"]),
          "", "dropper has only 252 April reports, so its interval is wide. The mean row is the unweighted mean of the 7 per-family contrasts (one statistic per bootstrap draw).", ""]
    rows = []
    for f in FAM:
        for m in MODELS:
            ml, ms_ = Cl[(m, f, "lofo")], Cl[(m, f, "seen")]
            rows.append([FAM[f], m.upper(), f"{ms_[:, P].mean():.3f}", f"{ml[:, P].mean():.3f}", f"{ms_[:, 2].mean():.4f}", f"{ml[:, 2].mean():.4f}", f"{ms_[:, 1].mean():.3f}", f"{ml[:, 1].mean():.3f}"])
    L += ["## Is the model otherwise intact? Clean set = April without the malware of the held-out family (descriptive; mean over 3 seeds)", "",
          md(rows, ["held-out family", "model", "pAUC@1e-2 seen", "pAUC@1e-2 LOFO", "AUC seen", "AUC LOFO", "detection seen", "detection LOFO"]), ""]
    open(os.path.join(a.out, "lofo_tables.md"), "w").write("\n".join(L))
    res["checks"] = {"all_ok": True, "d1": chk["d1"]}
    json.dump(res, open(os.path.join(a.out, "results_lofo.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
