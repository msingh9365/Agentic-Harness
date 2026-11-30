"""
M3-T (results/timeline_model/NOTES.md sections 6 and 7): the April evaluation of the chosen cells, run ONCE after all training and attack scoring have finished.   (OURS; the tables and bootstrap of baseline/abl_eval.py)

    python -m baseline.tm_eval --runs <dir with tm_t1/ tm_t2/> --scores <dir with scores_m3.npz scores_t1.npz scores_t2.npz [wb_*.npz]> --choice results/timeline_model/choice.json --out results/timeline_model [--boot 1000]

Models (10 seeds): m3 = the final M3 (stored `f3_test` of stage_i; attack scores of results/groupsplit/ablations/scores/scores_m3.npz), t1 / t2 = the chosen cells (only those with a final step).
Contrasts T1 - M3, T2 - M3, T2 - T1 (cluster bootstrap, 1,000 resamples, numpy seed 0). Writes clean.md, seen_unseen.md, attacks.md (tables), contrasts.md, results.json (with the claim rule applied), logits_tm.npz.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

from baseline import common as C, gap_final, groupsplit as G, padtest
from baseline.twolevel_eval import april_meta, cluster_bootstrap
from baseline.v2pe_report import COLS, md, metrics_of, ms

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEDS = list(range(10))
NAME = {"m3": "M3 (R0, final)", "t1": "**T1 (timeline)**", "t2": "**T2 (timeline + fields)**"}
SHORT = {"m3": "M3", "t1": "T1", "t2": "T2"}
STAGE_I = os.path.join(ROOT, "results", "groupsplit", "stage_fgh", "stage_i", "logits_fixed_models.npz")
SETS = ["random_20_prepend", "random_50_prepend", "random_100_prepend", "random_200_insert", "lgbm_50_prepend", "natural_50_prepend", "natural_50_insert"]
IDX = {"pauc@0.01": 3, "tpr@0.01": 1, "tpr@0.001": 0, "auc": 2}


def load_logits(runs, key, choice):
    t = f"tm_{key}"
    ep = choice["choice"][key]["epochs"]
    for s in SEEDS:
        r = json.load(open(os.path.join(runs, t, f"seed{s}.json")))
        assert r["epochs"] == ep and r["n_train"] == 75298 and r["tokenizer"] == "bpe50k_fix" and r["split_hash_asserted"] and abs(r["recipe"]["lr"] - choice["choice"][key]["lr"]) < 1e-12 and r["pooling"] == "attn", (t, s)
        have = sorted(f for f in os.listdir(os.path.join(runs, t)) if f.startswith(f"seed{s}_epoch") and f.endswith("_test_logits.npy"))
        assert have == [f"seed{s}_epoch{ep}_test_logits.npy"], (t, s, have)
    return np.stack([np.load(os.path.join(runs, t, f"seed{s}_epoch{ep}_test_logits.npy")).astype(np.float64).reshape(-1) for s in SEEDS])


def attack_rates(Z, y):
    thr = np.array([padtest.thresholds(Z[s, 0], y, 0.01) for s in range(Z.shape[0])])
    flag = Z > thr[:, None, None]
    return flag[:, :, y == 1].mean(2), flag[:, :, y == 0].mean(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--scores", required=True)
    ap.add_argument("--choice", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    choice = json.load(open(a.choice))
    models = ["m3"] + [k for k in ("t1", "t2") if choice["choice"][k]]
    y = np.load(os.path.join(ROOT, "results", "logits", "labels.npz"))["y_test"].astype(int)
    fam, hsh, groups = april_meta()
    assert len(set(groups)) == 2509 and len(y) == len(fam)
    test = {"m3": np.load(STAGE_I)["f3_test"].astype(np.float64)}
    for k in models[1:]:
        test[k] = load_logits(a.runs, k, choice)
    from sklearn.metrics import roc_auc_score
    stop = []
    for k in models[1:]:
        auc = [roc_auc_score(y, test[k][s]) for s in SEEDS]
        if min(auc) < 0.6:
            stop.append(k)
            open(os.path.join(a.out, "STOP.txt"), "a").write(f"STOP: {k} has seeds with April AUC < 0.6: {[s for s in SEEDS if auc[s] < 0.6]} (min {min(auc):.3f}); no contrasts for this cell\n")
    S = {}
    for k in models:
        d = np.load(os.path.join(a.scores, f"scores_{k}.npz"))
        names = [str(n) for n in d["names"]]
        S[k] = {"names": names, "Z": np.stack([d[f"seed{s}"] for s in SEEDS]).astype(np.float64)}
        assert np.abs(S[k]["Z"][:, names.index("unedited")] - test[k]).max() < 2e-3, f"unedited scores of {k} differ from its stored April logits"
    T = {k: metrics_of(y, test[k]) for k in models}
    ens = {k: C.binary_metrics(y, test[k].mean(0), decision=0.0) for k in models}
    # ---------------------------------------------------------------- clean + per family + seen / unseen
    thr = {k: np.array([padtest.thresholds(test[k][s], y, 0.01) for s in SEEDS]) for k in models}
    flag = {k: test[k] > thr[k][:, None] for k in models}
    L = ["### Clean April test, 10 seeds each, one evaluation per model: per-seed mean ± std", "",
         md([[NAME[k], len(T[k]["auc"])] + [ms(T[k][c], d) for c, _, d in COLS] for k in models], ["model", "n"] + [c[1] for c in COLS]), "",
         "(F1 at logit 0. TPR@1e-2 = detection at the clean 1% threshold, set on the April benign scores of each model and seed.)", "", "10-seed ensembles (mean logit):", "",
         md([[NAME[k], f"{ens[k]['tpr@0.001']:.3f}", f"{ens[k]['tpr@0.01']:.3f}", f"{ens[k]['auc']:.4f}", f"{ens[k]['f1@0.5']:.3f}", f"**{ens[k]['pauc@0.01']:.3f}**", f"{ens[k]['pauc@0.001']:.3f}"] for k in models], ["model", "TPR@1e-3", "TPR@1e-2", "AUC", "F1", "**pAUC@1e-2**", "pAUC@1e-3"]), "",
         "### Detection per family at the clean 1% threshold (%; clean and windows_syswow64 = false-positive rate, 1% by construction)", "",
         md([[g, int((fam == g).sum())] + [f"{100 * flag[k][:, fam == g].mean(1).mean():.1f} ± {100 * flag[k][:, fam == g].mean(1).std(ddof=1):.1f}" for k in models] for g in sorted(set(fam))], ["family", "n"] + [SHORT[k] for k in models]), ""]
    open(os.path.join(a.out, "clean.md"), "w").write("\n".join(L) + "\n")
    jt = G.january_table()
    seen = np.array([h in set(jt["train"]["hash_apis"]) for h in jt["test"]["hash_apis"]])
    su = {k: {"seen": np.array([C.pauc(y[seen], test[k][s][seen]) for s in SEEDS]), "unseen": np.array([C.pauc(y[~seen], test[k][s][~seen]) for s in SEEDS])} for k in models}
    pairs = [p for p in (("t1", "m3"), ("t2", "m3"), ("t2", "t1")) if p[0] in models and p[1] in models and not (p[0] in stop or p[1] in stop)]
    cd = cluster_bootstrap(y, groups, {k: test[k] for k in models}, pairs, a.boot)
    SUL = [f"### Seen / unseen: pAUC@1e-2 on the April reports whose API sequence (hash_apis) is seen ({int(seen.sum()):,} reports) or not seen ({int((~seen).sum()):,}) in all of January (mean ± std over 10 seeds)", "",
           md([[NAME[k], f"{su[k]['seen'].mean():.3f} ± {su[k]['seen'].std(ddof=1):.3f}", f"{su[k]['unseen'].mean():.3f} ± {su[k]['unseen'].std(ddof=1):.3f}"] for k in models], ["model", "seen", "unseen"]), "",
           "Differences (cluster bootstrap over hash_apis groups within each subset would need a subset-specific resample; here the plain 10-seed differences are given, descriptive):", ""]
    for p in pairs:
        for sub in ("seen", "unseen"):
            dd = su[p[0]][sub] - su[p[1]][sub]
            SUL.append(f"- {SHORT[p[0]]} - {SHORT[p[1]]}, {sub}: {100 * dd.mean():+.2f} points ({int((dd > 0).sum())} seeds up / {int((dd < 0).sum())} down)")
    open(os.path.join(a.out, "seen_unseen.md"), "w").write("\n".join(SUL) + "\n")
    # ---------------------------------------------------------------- attacks
    det, fpr = {}, {}
    for k in models:
        det[k], fpr[k] = attack_rates(S[k]["Z"], y)

    def cell(k, name, which):
        v = (det if which == "det" else fpr)[k][:, S[k]["names"].index(name)] * 100
        return f"{v.mean():.1f} ± {v.std(ddof=1):.1f}" if which == "det" else f"{v.mean():.2f} ± {v.std(ddof=1):.2f}"
    A = ["# Attacks (April, every report edited; detection of malware / padded-benign false-alarm rate at each model's own clean 1% threshold; mean ± std over 10 seeds)", "",
         "M3 = the stored scores of `results/groupsplit/ablations/scores/scores_m3.npz`. T1 / T2: `baseline/abl_attack.py` on the store of the representation (the representative call of the LightGBM list is taken from that store).", "",
         "**Detection of malware after the edit (%)**", "", md([[n] + [cell(k, n, "det") for k in models] for n in ["unedited"] + SETS], ["edit set"] + [SHORT[k] for k in models]), "",
         "**Padded-benign FPR after the same edit (%)** (clean benign: 1% by construction)", "", md([[n] + [cell(k, n, "fpr") for k in models] for n in ["unedited"] + SETS], ["edit set"] + [SHORT[k] for k in models]), ""]
    open(os.path.join(a.out, "attacks.md"), "w").write("\n".join(A) + "\n")
    # ---------------------------------------------------------------- contrasts
    cl, rows = {}, []
    lab = lambda p: f"{SHORT[p[0]]} - {SHORT[p[1]]}"
    for p in pairs:
        for c, lbl in (("pauc@0.01", "**pAUC@1e-2**"), ("tpr@0.001", "TPR@1e-3"), ("tpr@0.01", "TPR@1e-2 (detection at the clean 1% threshold)"), ("auc", "AUC")):
            dd = T[p[0]][c] - T[p[1]][c]
            lo, hi = np.percentile(cd[p][:, IDX[c]], [2.5, 97.5])
            res = "**RESOLVED " + ("higher" if dd.mean() > 0 else "lower") + "**" if (lo > 0 or hi < 0) else ("no difference shown (interval within +-5)" if (lo >= -0.05 and hi <= 0.05) else "inconclusive")
            cl[f"{p[0]}-{p[1]}|{c}"] = {"mean": float(dd.mean()), "cluster_lo": float(lo), "cluster_hi": float(hi), "seeds_up": int((dd > 0).sum()), "seeds_down": int((dd < 0).sum()), "outcome": res}
            rows.append([lab(p), lbl, f"{100 * dd.mean():+.2f}", f"[{100 * lo:+.2f}, {100 * hi:+.2f}]", f"{int((dd > 0).sum())} up / {int((dd < 0).sum())} down", res])
    K = ["# Contrasts (cluster bootstrap over hash_apis groups: cells = group x class, 1,000 resamples, numpy seed 0; seeds paired by index)", "",
         "Resolved = the cluster 95% interval excludes 0; 'no difference shown' = the whole interval lies within +-5 points; otherwise inconclusive. No correction for the number of contrasts. Pre-registered pairs: T1 - M3, T2 - M3, T2 - T1.", "",
         "## Clean April (points x100; mean of the 10 per-seed differences)", "", md(rows, ["difference", "metric", "mean difference", "cluster 95% CI", "seeds", "outcome"]), ""]
    sd = {}
    prs = [p for p in pairs]
    if prs:
        od = os.path.join(a.out, "_contrast_attacks")
        subprocess.run([sys.executable, "-m", "baseline.followups_contrast", "--scores", a.scores, "--pairs"] + [f"{p[0]}-{p[1]}" for p in prs] + ["--sets"] + SETS + ["--out", od, "--boot", str(a.boot), "--labels"] + [f"{k}={SHORT[k]}" for k in models], check=True, stdout=subprocess.DEVNULL)
        txt = open(os.path.join(od, "contrasts.md")).read()
        K += ["## Under attack (points x100; detection or padded-benign FPR at the clean 1% threshold; bold = the cluster interval excludes 0)", "", txt.split("\n", 2)[2] if txt.startswith("###") else txt, ""]
        sd = json.load(open(os.path.join(od, "contrasts.json")))
        for p in prs:
            ss = []
            for n in SETS:
                dd = det[p[0]][:, S[p[0]]["names"].index(n)] - det[p[1]][:, S[p[1]]["names"].index(n)]
                ss.append(f"{n}: {int((dd > 0).sum())} up / {int((dd < 0).sum())} down")
            K += [f"Seeds going each way, detection, {lab(p)}: " + "; ".join(ss), ""]
        import shutil
        shutil.rmtree(od)
    # ---------------------------------------------------------------- claim rule (NOTES.md section 7)
    claims = {}
    for k in models[1:]:
        if k in stop:
            continue
        p = f"{k}-m3|pauc@0.01"
        clean_help = bool(cl[p]["cluster_lo"] > 0)
        rob = {}
        for st in ("lgbm_50_prepend", "random_100_prepend"):
            j = SETS.index(st)
            dt = {"lo": sd[f"detection|{k}-m3"]["lo"][j], "point": sd[f"detection|{k}-m3"]["point"][j]}
            fp = {"lo": sd[f"padded-benign FPR|{k}-m3"]["lo"][j], "point": sd[f"padded-benign FPR|{k}-m3"]["point"][j]}
            rob[st] = {"detection_diff": dt["point"], "detection_resolved_higher": bool(dt["lo"] > 0), "fpr_diff": fp["point"], "fpr_resolved_higher_by_more_than_1_point": bool(fp["lo"] > 0 and fp["point"] > 0.01)}
        rob_help = any(v["detection_resolved_higher"] and not v["fpr_resolved_higher_by_more_than_1_point"] for v in rob.values())
        claims[k] = {"T_helps_on_clean_data": clean_help, "T_helps_robustness": bool(rob_help), "robustness_detail": rob}
    K += ["## Claim rule of NOTES.md section 7, applied", ""] + [f"- **{SHORT[k]}**: helps on clean data: **{v['T_helps_on_clean_data']}**; helps robustness: **{v['T_helps_robustness']}** (" + "; ".join(f"{s}: detection {100 * d['detection_diff']:+.1f} points{' (resolved higher)' if d['detection_resolved_higher'] else ''}, padded-benign FPR {100 * d['fpr_diff']:+.2f} points{' (resolved higher by more than 1 point)' if d['fpr_resolved_higher_by_more_than_1_point'] else ''}" for s, d in v["robustness_detail"].items()) + ")" for k, v in claims.items()] + [""]
    open(os.path.join(a.out, "contrasts.md"), "w").write("\n".join(K) + "\n")
    out = {"models": models, "clean": {k: {c: v.round(6).tolist() for c, v in m_.items()} for k, m_ in T.items()}, "ensemble": {k: {c: v for c, v in m_.items() if c != "roc_on_grid"} for k, m_ in ens.items()},
           "seen_unseen": {k: {s: v.tolist() for s, v in su[k].items()} for k in models}, "attacks": {k: {"sets": S[k]["names"], "detection_per_seed": det[k].tolist(), "padded_benign_fpr_per_seed": fpr[k].tolist()} for k in models},
           "clean_contrasts": cl, "attack_contrasts": sd, "claims": claims, "stopped_cells": stop}
    json.dump(out, open(os.path.join(a.out, "results.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(a.out, "logits_tm.npz"), **{f"{k}_test": test[k].astype(np.float32) for k in models[1:]})
    print("\n".join(K[-6:]))


if __name__ == "__main__":
    main()
