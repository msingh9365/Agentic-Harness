"""
ABLATIONS (results/groupsplit/ablations): the April evaluation, run ONCE after all training and attack scoring have finished (NOTES.md section 4).   (OURS; the tables and the bootstrap of baseline/gs_eval_2x2.py / r1i_eval.py)

    python -m baseline.abl_eval --runs <dir with abl_mn/ abl_mb/ abl_nat/ (seed<k>_epoch<E>_test_logits.npy, seed<k>.json)> --scores <dir assembled by abl_assemble> --out results/groupsplit/ablations [--boot 1000]

Models (10 seeds each): x_fn, x_an, x_fb, x_ab = the four 2x2 cells (stored logits `followups/item3/eval/logits_2x2.npz`), m3 = final M3 (stored `f3_test`), abl_mn / abl_mb / abl_nat = the new cells.
Writes clean.md, attacks.md, contrasts.md, results.json, logits_ablations.npz (scores only). STOP.txt (that cell: no contrasts) if a new cell has a seed with April AUC < 0.6.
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
ORDER = ["x_fn", "x_an", "x_fb", "x_ab", "m3", "abl_mn", "abl_mb", "abl_nat"]
NAME = {"x_fn": "flatten, none (2x2 cell fn)", "x_an": "attention, none (2x2 cell an)", "x_fb": "flatten, balanced (2x2 cell fb)", "x_ab": "attention, balanced (2x2 cell ab)", "m3": "final M3 (attention, balanced, 3 epochs)",
        "abl_mn": "**mean, none (mn)**", "abl_mb": "**mean, balanced (mb)**", "abl_nat": "**M3-natural (nat)**"}
SHORT = {"x_fn": "fn", "x_an": "an", "x_fb": "fb", "x_ab": "ab", "m3": "M3", "abl_mn": "mn", "abl_mb": "mb", "abl_nat": "nat"}
EPOCHS = {"abl_mn": 1, "abl_mb": 1, "abl_nat": 3}
PAIRS_A = [("abl_mb", "x_ab"), ("abl_mb", "abl_mn"), ("abl_mn", "x_an"), ("abl_mb", "x_fb")]       # the first two are the pre-registered contrasts, the last two descriptive
PAIRS_B = [("abl_nat", "m3")]
STD_SETS = ["random_20_prepend", "random_50_prepend", "random_100_prepend", "random_200_insert", "lgbm_50_prepend"]
NAT_SETS = ["natural_20_prepend", "natural_50_prepend", "natural_20_insert", "natural_50_insert"]
STAGE_I = os.path.join(ROOT, "results", "groupsplit", "stage_fgh", "stage_i", "logits_fixed_models.npz")
LOGITS_2X2 = os.path.join(ROOT, "results", "groupsplit", "stage_fgh", "followups", "item3", "eval", "logits_2x2.npz")
PRIMARY = "pauc@0.01"
IDX = {"pauc@0.01": 3, "tpr@0.01": 1, "tpr@0.001": 0, "auc": 2}


def load_new(runs, cell):
    t, ep = f"abl_{cell}", EPOCHS[f"abl_{cell}"]
    for s in SEEDS:
        r = json.load(open(os.path.join(runs, t, f"seed{s}.json")))
        assert r["epochs"] == ep and r["n_train"] == 75298 and r["tokenizer"] == "bpe50k_fix" and r["split_hash_asserted"], (t, s)
        assert r["pad_kind"] == ("natural" if cell == "nat" else "call") and r["pooling"] == ("attn" if cell == "nat" else "mean"), (t, s, r["pad_kind"], r["pooling"])
        have = sorted(f for f in os.listdir(os.path.join(runs, t)) if f.startswith(f"seed{s}_epoch") and f.endswith("_test_logits.npy"))
        assert have == [f"seed{s}_epoch{ep}_test_logits.npy"], (t, s, have)
    return np.stack([np.load(os.path.join(runs, t, f"seed{s}_epoch{ep}_test_logits.npy")).astype(np.float64).reshape(-1) for s in SEEDS])


def load_scores(scores):
    S = {}
    for k in ORDER:
        d = np.load(os.path.join(scores, f"scores_{k}.npz"))
        S[k] = {"names": [str(n) for n in d["names"]], "Z": np.stack([d[f"seed{s}"] for s in SEEDS]).astype(np.float64)}      # [seeds, sets, n]
    return S


def attack_rates(Z, y):
    """per seed: threshold = clean 1% (unedited benign scores), detection of malware and flagged share of benign after every set: [seeds, sets] each"""
    thr = np.array([padtest.thresholds(Z[s, 0], y, 0.01) for s in range(Z.shape[0])])
    flag = Z > thr[:, None, None]
    return flag[:, :, y == 1].mean(2), flag[:, :, y == 0].mean(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--scores", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    y = np.load(os.path.join(ROOT, "results", "logits", "labels.npz"))["y_test"].astype(int)
    fam, hsh, groups = april_meta()
    assert len(set(groups)) == 2509 and len(y) == len(fam)
    z2 = np.load(LOGITS_2X2)
    test = {"x_fn": z2["fn_test"], "x_an": z2["an_test"], "x_fb": z2["fb_test"], "x_ab": z2["ab_test"], "m3": np.load(STAGE_I)["f3_test"]}
    test = {k: v.astype(np.float64) for k, v in test.items()}
    for cell in ("mn", "mb", "nat"):
        test[f"abl_{cell}"] = load_new(a.runs, cell)
    from sklearn.metrics import roc_auc_score
    stop = []
    for k in ORDER:
        assert test[k].shape == (10, len(y)), (k, test[k].shape)
    for k in ("abl_mn", "abl_mb", "abl_nat"):
        auc = [roc_auc_score(y, test[k][s]) for s in SEEDS]
        if min(auc) < 0.6:
            stop.append(k)
            open(os.path.join(a.out, "STOP.txt"), "a").write(f"STOP: {k} has seeds with April AUC < 0.6: {[s for s in SEEDS if auc[s] < 0.6]} (min {min(auc):.3f}); no contrasts for this cell, descriptive row with all seeds\n")
    S = load_scores(a.scores)
    for k in ORDER:                                                                              # the unedited row of the attack scores equals the clean logits
        assert np.abs(S[k]["Z"][:, 0] - test[k]).max() < 2e-3, k
    T = {k: metrics_of(y, test[k]) for k in ORDER}
    ens = {k: C.binary_metrics(y, test[k].mean(0), decision=0.0) for k in ORDER}
    # ----------------------------------------------------------------- clean + seen / unseen
    jt = G.january_table()
    seen = np.array([h in set(jt["train"]["hash_apis"]) for h in jt["test"]["hash_apis"]])
    su = {k: {"seen": np.array([C.pauc(y[seen], test[k][s][seen]) for s in SEEDS]), "unseen": np.array([C.pauc(y[~seen], test[k][s][~seen]) for s in SEEDS])} for k in ORDER}
    L = ["### Clean April test, 10 seeds each, one evaluation per model (all trained on all 75,298 January reports): per-seed mean ± std", "",
         md([[NAME[k], len(T[k]["auc"])] + [ms(T[k][c], d) for c, _, d in COLS] for k in ORDER], ["model", "n"] + [c[1] for c in COLS]), "",
         "(F1 at logit 0. TPR@1e-2 = detection at the clean 1% threshold, set on the April benign scores of each model and seed. The 2x2 cells and the final M3 are the stored models; their settings differ: 2x2 cells 1 epoch, final M3 3 epochs, all lr 1e-3.)", "",
         "10-seed ensembles (mean logit):", "", md([[NAME[k], f"{ens[k]['tpr@0.001']:.3f}", f"{ens[k]['tpr@0.01']:.3f}", f"{ens[k]['auc']:.4f}", f"{ens[k]['f1@0.5']:.3f}", f"**{ens[k]['pauc@0.01']:.3f}**", f"{ens[k]['pauc@0.001']:.3f}"] for k in ORDER],
                                                  ["model", "TPR@1e-3", "TPR@1e-2", "AUC", "F1", "**pAUC@1e-2**", "pAUC@1e-3"]), "",
         f"### Seen / unseen: pAUC@1e-2 on the April reports whose API sequence (hash_apis) is seen ({int(seen.sum()):,} reports) or not seen ({int((~seen).sum()):,}) in all of January (mean ± std over 10 seeds)", "",
         md([[NAME[k], f"{su[k]['seen'].mean():.3f} ± {su[k]['seen'].std(ddof=1):.3f}", f"{su[k]['unseen'].mean():.3f} ± {su[k]['unseen'].std(ddof=1):.3f}"] for k in ORDER], ["model", "seen", "unseen"]), ""]
    thr = {k: np.array([padtest.thresholds(test[k][s], y, 0.01) for s in SEEDS]) for k in ORDER}
    flag = {k: test[k] > thr[k][:, None] for k in ORDER}
    L += ["### Detection rate per family, thresholds on the APRIL benign scores (%; clean and windows_syswow64 = false-positive rate, equal to the target BY CONSTRUCTION)", "",
          md([[g, int((fam == g).sum())] + [f"{100 * flag[k][:, fam == g].mean(1).mean():.1f} ± {100 * flag[k][:, fam == g].mean(1).std(ddof=1):.1f}" for k in ORDER] for g in sorted(set(fam))], ["family", "n"] + [SHORT[k] for k in ORDER]), ""]
    open(os.path.join(a.out, "clean.md"), "w").write("\n".join(L) + "\n")
    # ----------------------------------------------------------------- attacks
    det, fpr = {}, {}
    for k in ORDER:
        det[k], fpr[k] = attack_rates(S[k]["Z"], y)
    def cell(k, name, which):
        if name not in S[k]["names"]:
            return "-"
        v = (det if which == "det" else fpr)[k][:, S[k]["names"].index(name)] * 100
        return f"{v.mean():.1f} ± {v.std(ddof=1):.1f}" if which == "det" else f"{v.mean():.2f} ± {v.std(ddof=1):.2f}"
    sets_all = ["unedited"] + STD_SETS + NAT_SETS
    A = ["# Attacks (April, every report edited; detection of malware / padded-benign false-alarm rate at each model's own clean 1% threshold; mean ± std over 10 seeds)", "",
         "The 2x2 cells and the final M3 are RE-SCORED here (NOTES.md deviation 1; re-score = stored scores within 1e-4 on every shared set, `checks_rescore.json`). The four natural-order sets exist only for M3 and M3-natural.", "",
         "**Detection of malware after the edit (%)**", "", md([[n] + [cell(k, n, "det") for k in ORDER] for n in sets_all], ["edit set"] + [SHORT[k] for k in ORDER]), "",
         "**Padded-benign FPR after the same edit (%)** (clean benign: 1% by construction)", "", md([[n] + [cell(k, n, "fpr") for k in ORDER] for n in sets_all], ["edit set"] + [SHORT[k] for k in ORDER]), "",
         "**Natural-order against random padding, same k and mode (descriptive; detection %, mean of 10 seeds, M3 and M3-natural)**", "",
         md([[f"{k_} {m_}", *[f"{100 * det[k][:, S[k]['names'].index(f'natural_{k_}_{m_}')].mean():.1f} vs {100 * det[k][:, S[k]['names'].index(f'random_{k_}_{m_}')].mean():.1f}" if f"random_{k_}_{m_}" in S[k]["names"] else
                                    f"{100 * det[k][:, S[k]['names'].index(f'natural_{k_}_{m_}')].mean():.1f} vs -" for k in ("m3", "abl_nat")]] for k_, m_ in ((20, "prepend"), (50, "prepend"), (20, "insert"))], ["k, mode", "M3: natural vs random", "M3-natural: natural vs random"]), ""]
    open(os.path.join(a.out, "attacks.md"), "w").write("\n".join(A) + "\n")
    # ----------------------------------------------------------------- contrasts
    pairs = [p for p in PAIRS_A + PAIRS_B if not (p[0] in stop or p[1] in stop)]
    cd = cluster_bootstrap(y, groups, {k: test[k] for k in ORDER}, pairs, a.boot)
    bs = gap_final.bootstrap(y, {k: test[k] for k in ORDER}, a.boot, pairs=pairs)
    rows, cl = [], {}
    lab = lambda p: f"{SHORT[p[0]]} - {SHORT[p[1]]}"
    for p in pairs:
        for c, lbl in (("pauc@0.01", "**pAUC@1e-2**"), ("tpr@0.001", "TPR@1e-3"), ("tpr@0.01", "TPR@1e-2 (detection at the clean 1% threshold)"), ("auc", "AUC")):
            dd = T[p[0]][c] - T[p[1]][c]
            lo, hi = np.percentile(cd[p][:, IDX[c]], [2.5, 97.5])
            ps = bs["ps"]["diffs"][f"{p[0]} - {p[1]}"].get(c, {"lo": float("nan"), "hi": float("nan")}) if c in bs["ps"]["diffs"][f"{p[0]} - {p[1]}"] else {"lo": float("nan"), "hi": float("nan")}
            res = "**RESOLVED " + ("higher" if dd.mean() > 0 else "lower") + "**" if (lo > 0 or hi < 0) else ("no difference shown (interval within +-5)" if (lo >= -0.05 and hi <= 0.05) else "inconclusive")
            cl[f"{p[0]}-{p[1]}|{c}"] = {"mean": float(dd.mean()), "cluster_lo": float(lo), "cluster_hi": float(hi), "seeds_up": int((dd > 0).sum()), "seeds_down": int((dd < 0).sum()), "outcome": res}
            rows.append([lab(p), lbl, f"{100 * dd.mean():+.2f}", f"[{100 * lo:+.2f}, {100 * hi:+.2f}]", f"{int((dd > 0).sum())} up / {int((dd < 0).sum())} down", res])
    K = ["# Contrasts (cluster bootstrap over hash_apis groups: cells = group x class, 1,000 resamples, numpy seed 0; seeds paired by index)", "",
         "Resolved = the cluster 95% interval excludes 0; 'no difference shown' = the whole interval lies within +-5 points; otherwise inconclusive (NOTES.md section 5). No correction for the number of contrasts. "
         "Pre-registered: mb - ab, mb - mn, nat - M3. Descriptive: mn - an, mb - fb.", "", "## Clean April (points x100; mean of the 10 per-seed differences)", "",
         md(rows, ["difference", "metric", "mean difference", "cluster 95% CI", "seeds", "outcome"]), ""]
    sd = {}
    for lbl, prs, sets in (("A", PAIRS_A, STD_SETS), ("B", PAIRS_B, STD_SETS + NAT_SETS)):
        prs = [p for p in prs if p in pairs]
        if not prs:
            continue
        od = os.path.join(a.out, f"_contrast_{lbl}")
        subprocess.run([sys.executable, "-m", "baseline.followups_contrast", "--scores", a.scores, "--pairs"] + [f"{p[0]}-{p[1]}" for p in prs] + ["--sets"] + sets + ["--out", od, "--boot", str(a.boot), "--labels"] + [f"{k}={SHORT[k]}" for k in ORDER], check=True, stdout=subprocess.DEVNULL)
        txt = open(os.path.join(od, "contrasts.md")).read()
        K += [f"## Under attack, part {lbl} (points x100; detection or padded-benign FPR at the clean 1% threshold; bold = the cluster interval excludes 0)", "", txt.split("\n", 2)[2] if txt.startswith("###") else txt, ""]
        sd[lbl] = json.load(open(os.path.join(od, "contrasts.json")))
        for p in prs:                                                                              # seeds going each way (detection, paired by seed index)
            ss = []
            for n in sets:
                dd = det[p[0]][:, S[p[0]]["names"].index(n)] - det[p[1]][:, S[p[1]]["names"].index(n)]
                ss.append(f"{n}: {int((dd > 0).sum())} up / {int((dd < 0).sum())} down")
            K += [f"Seeds going each way, detection, {lab(p)}: " + "; ".join(ss), ""]
        import shutil
        shutil.rmtree(od)
    open(os.path.join(a.out, "contrasts.md"), "w").write("\n".join(K) + "\n")
    out = {"clean": {k: {c: v.round(6).tolist() for c, v in m_.items()} for k, m_ in T.items()}, "ensemble": {k: {c: v for c, v in m_.items() if c != "roc_on_grid"} for k, m_ in ens.items()},
           "seen_unseen": {k: {s: v.tolist() for s, v in su[k].items()} for k in ORDER}, "attacks": {k: {"sets": S[k]["names"], "detection_per_seed": det[k].tolist(), "padded_benign_fpr_per_seed": fpr[k].tolist()} for k in ORDER},
           "clean_contrasts": cl, "attack_contrasts": sd, "stopped_cells": stop}
    json.dump(out, open(os.path.join(a.out, "results.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(a.out, "logits_ablations.npz"), **{f"{SHORT[k]}_test": test[k].astype(np.float32) for k in ("abl_mn", "abl_mb", "abl_nat")})
    print("\n".join(L[:12]))


if __name__ == "__main__":
    main()
