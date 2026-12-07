"""
JOB F (results/append_padding/NOTES.md sections 5 and 6): the April evaluation of the chosen cells against their references, from SCORES only (CPU; no model, no edited report).   (OURS)

    python -m baseline.ap_eval --new <dir(s) with the new cells' scores_<family>*.npz, wb_*.npz and <family>/seed<k>_april.npy> --choice results/append_padding/choice.json --out results/append_padding [--boot 1000]

Models: references M3 (stored Stage-I logits, stored attack / Job E scores) and R1-d (stored logits and scores; natural-order sets scored in this job from the stored weights); new cells from choice.json: m3a (M3-A), r1da (R1d-A), r1dao (R1d-AO).
Detection = share of April malware above the model-seed's clean 1 % threshold (unedited April benign logit at rank floor(0.01 n), strictly above, from the CLEAN logits); padded-benign FPR = share of April benign above it after the same edit.
Bootstrap: cells (hash_apis group, class), resampled with replacement within class, numpy seed 0, ONE resample shared by all models, seeds and sets; thresholds recomputed per resample; value = mean over seeds; interval = 2.5 / 97.5 percentiles
(as baseline/dil_eval.py and baseline/twolevel_eval.cluster_bootstrap, which use the same random draws). Writes clean.md, seen_unseen.md, attacks_prepend_insert.md, attacks_append.md, greedy.md, contrasts.md, results.json, checks_eval.json, scores_*.npz.
"""
import argparse
import glob
import json
import os

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SG = os.path.join(ROOT, "results", "groupsplit")
SEEDS = list(range(10))
EARLY = ["random_20_prepend", "random_50_prepend", "random_100_prepend", "random_200_insert", "lgbm_50_prepend", "natural_50_prepend", "natural_50_insert", "adaptive_50_every_window", "adaptive_50_every_window_s256"]
APPEND_N = (200, 500, 1000, 2000, 4000)
JOBE = ["unedited"] + [f"app_{s}_{n}" for s in ("rnd", "nat") for n in APPEND_N] + ["int_rnd", "int_nat", "pa_rnd", "pa_nat"]
DISP = {"m3": "M3", "m3a": "M3-A", "r1d": "R1-d", "r1da": "R1d-A", "r1dao": "R1d-AO"}
CELL2FAM = {"m3A": "m3a", "dA": "r1da", "dAO": "r1dao"}
PAIRS = [("m3a", "m3"), ("r1da", "r1d"), ("r1dao", "r1d"), ("r1dao", "r1da"), ("m3a", "m3"), ("r1da", "m3"), ("r1dao", "m3")]
PAIRS = list(dict.fromkeys(PAIRS))
REF_EARLY = {"m3": [os.path.join(ROOT, "results", "groupsplit", "ablations", "scores", "scores_m3.npz")], "r1d": [os.path.join(SG, "r1_improve", "scores", "scores_r1d.npz")]}
REF_JOBE = {"m3": os.path.join(ROOT, "results", "dilution", "scores_m3.npz"), "r1d": os.path.join(ROOT, "results", "dilution", "scores_r1d.npz")}
WB_PRE = {"m3": os.path.join(ROOT, "results", "rope_test", "attack"), "r1d": os.path.join(SG, "r1_improve", "scores")}
WB_APP = {"r1d": os.path.join(ROOT, "results", "dilution")}
TOL_NEW, TOL_REF = 1e-4, 2e-3


# ----------------------------------------------------------------------------- loading
def npz_seeds(paths):
    """merge score files (parts): {seed: [sets, n]}, names, tot"""
    out, names, tot = {}, None, None
    for p in paths:
        d = np.load(p)
        nm = [str(x) for x in d["names"]]
        names = nm if names is None else names
        assert nm == names, (p, nm, names)
        tot = d["tot"] if tot is None else tot
        for k in d.files:
            if k.startswith("seed") and k[4:].isdigit():
                out[int(k[4:])] = d[k].astype(np.float64)
    return out, names, tot


def score_files(d, fam):
    """scores_<fam>.npz and scores_<fam>_part<g>.npz under d (not the files of families whose name starts with <fam>)"""
    return sorted(glob.glob(os.path.join(d, "**", f"scores_{fam}.npz"), recursive=True) + glob.glob(os.path.join(d, "**", f"scores_{fam}_part*.npz"), recursive=True))


def load_family_scores(fam, new_dirs, kind):
    """kind 'attack' (earlier sets) or 'dil' (Job E sets). New families: scores_<fam>*.npz under new_dirs, written by ap_attack / ap_dilscore (parts merged); references: stored files."""
    paths = []
    if kind == "attack" and fam in REF_EARLY:
        paths += REF_EARLY[fam]
    if kind == "dil" and fam in REF_JOBE:
        paths += [REF_JOBE[fam]]
    ap_paths = []
    for d in new_dirs:
        ap_paths += score_files(d, fam)
    return paths, ap_paths


def load_sets(fam, new_dirs, kind, y_len):
    """{set name: [seeds, n]} (seeds list in `seeds`), merged from stored and new files. Where a set is in both, the stored file wins (references) / the new file wins (new families)."""
    stored, new = load_family_scores(fam, new_dirs, kind)
    sets, tot, seeds = {}, {}, None
    for paths, tag in ((stored, "stored"), (new, "new")):
        if not paths:
            continue
        # a stored reference file has all seeds; new files may be parts: merge by seed
        by_file = []
        for p in paths:
            d = np.load(p)
            nm = [str(x) for x in d["names"]]
            sd = sorted(int(k[4:]) for k in d.files if k.startswith("seed") and k[4:].isdigit())
            by_file.append((p, nm, sd, d))
        allnames = []
        for _, nm, _, _ in by_file:
            for x in nm:
                if x not in allnames:
                    allnames.append(x)
        for x in allnames:
            arr = {}
            for p, nm, sd, d in by_file:
                if x in nm:
                    j = nm.index(x)
                    for s in sd:
                        arr[s] = d[f"seed{s}"][j].astype(np.float64)
                        if "tot" in d.files:
                            tot.setdefault(x, d["tot"][j])
            if sorted(arr) == SEEDS:
                sets[x] = np.stack([arr[s] for s in SEEDS])
    return sets, tot


def clean_logits(fam, new_logit_dirs):
    if fam == "m3":
        return np.load(os.path.join(SG, "stage_fgh", "stage_i", "logits_fixed_models.npz"))["f3_test"].astype(np.float64)
    if fam == "r1d":
        return np.load(os.path.join(SG, "r1_improve", "logits_r1d.npz"))["r1d_test"].astype(np.float64)
    arr = []
    for s in SEEDS:
        hit = None
        for d in new_logit_dirs:
            for dp, dn, fn in os.walk(d):
                if os.path.basename(dp) == fam and f"seed{s}_april.npy" in fn:
                    hit = os.path.join(dp, f"seed{s}_april.npy")
        assert hit, f"{fam} seed {s}: stored April logits not found"
        arr.append(np.load(hit).astype(np.float64).reshape(-1))
    return np.stack(arr)


def thr_of(zc, benign_idx, fpr=0.01):
    zb = np.sort(zc[benign_idx])[::-1]
    k = int(np.floor(fpr * len(zb)))
    return zb[k] if k < len(zb) else -np.inf


def det_fpr(Zc, Zs, y, idx):
    """Zc [seeds, n] clean logits, Zs [seeds, sets, n] -> detection [sets], fpr [sets] (mean over seeds); NaN rows stay NaN"""
    im, ib = idx[y[idx] == 1], idx[y[idx] == 0]
    det = np.zeros(Zs.shape[1])
    fpr = np.zeros(Zs.shape[1])
    for s in range(Zs.shape[0]):
        t = thr_of(Zc[s], ib)
        det += (Zs[s][:, im] > t).mean(1)
        fpr += (Zs[s][:, ib] > t).mean(1)
    return det / Zs.shape[0], fpr / Zs.shape[0]


def per_seed(Zc, Zs, y):
    idx = np.arange(Zc.shape[1])
    d, f = [], []
    for s in range(Zc.shape[0]):
        t = thr_of(Zc[s], idx[y == 0])
        d.append((Zs[s][:, y == 1] > t).mean(1))
        f.append((Zs[s][:, y == 0] > t).mean(1))
    return np.array(d), np.array(f)


def fmt(pt, lo, hi, d=1):
    return f"{pt:+.{d}f} [{lo:+.{d}f}, {hi:+.{d}f}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--new", nargs="+", required=True)
    ap.add_argument("--choice", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--meta", default=os.path.join(ROOT, "results", "dilution", "sets_meta.npz"))
    a = ap.parse_args()
    from sklearn.metrics import roc_auc_score
    from baseline import common as C, groupsplit as G
    from baseline.twolevel_eval import april_meta, CLUSTER_HASH
    from baseline.v2pe_report import md, metrics_of, ms, COLS, BOOT
    y = np.load(os.path.join(ROOT, "results", "logits", "labels.npz"))["y_test"].astype(int)
    fam_arr, hsh, groups = april_meta()
    n = len(y)
    ch = json.load(open(a.choice))
    new_fams = [CELL2FAM[c["cell"]] for c in ch["final_cells"]]
    models = ["m3", "r1d"] + new_fams
    os.makedirs(a.out, exist_ok=True)
    chk = {"tolerance_new": TOL_NEW, "tolerance_reference_files": TOL_REF, "models": models}
    meta = np.load(a.meta)
    meta_names = [str(x) for x in meta["names"]]
    # ---- load everything
    Zc = {m: clean_logits(m, a.new) for m in models}
    for m in models:
        assert Zc[m].shape == (10, n), (m, Zc[m].shape)
    aucs = {m: [float(roc_auc_score(y, Zc[m][s])) for s in SEEDS] for m in models}
    chk["april_auc_min"] = {m: min(v) for m, v in aucs.items()}
    if any(min(aucs[m]) < 0.6 for m in new_fams):
        open(os.path.join(a.out, "STOP.txt"), "w").write(f"a seed of a new cell has April AUC < 0.6: { {m: min(aucs[m]) for m in new_fams} }\n")
        raise SystemExit("STOP: April AUC < 0.6")
    E, J, totE, totJ = {}, {}, {}, {}
    for m in models:
        E[m], totE[m] = load_sets(m, a.new, "attack", n)
        J[m], totJ[m] = load_sets(m, a.new, "dil", n)
    # unedited rows = clean logits; token totals = original + added (Job E sets: sets_meta; earlier sets: equal across models that share a set)
    chk["unedited_vs_clean_logits_max_abs_diff"] = {}
    for m in models:
        for nm, src in (("attack", E[m]), ("dil", J[m])):
            if "unedited" in src:
                d = float(np.abs(src["unedited"] - Zc[m]).max())
                chk["unedited_vs_clean_logits_max_abs_diff"][f"{m}|{nm}"] = d
                lim = TOL_NEW if m in new_fams else TOL_REF
                if d >= lim:
                    open(os.path.join(a.out, "STOP.txt"), "a").write(f"{m} {nm}: unedited scores differ from the stored April logits by {d:.2e} (limit {lim})\n")
                    raise SystemExit("STOP: unedited check")
    for m in models:
        for x in JOBE:
            if x in totJ[m]:
                j = meta_names.index(x)
                assert (totJ[m][x] == meta["tot"][j]).all(), f"{m} {x}: edited token totals differ from sets_meta (original + added)"
    chk["job_e_token_totals_equal_sets_meta"] = True
    # earlier sets: edited totals equal across models that scored the same set with the same builder
    ref_tot = {}
    for m in models:
        for x, t in totE[m].items():
            if x.startswith("adaptive_50_every_window_s256"):
                continue
            if x in ref_tot:
                assert (ref_tot[x] == t).all(), f"{m} {x}: token totals differ between models"
            ref_tot[x] = t
    chk["earlier_set_token_totals_equal_between_models"] = True
    # window counts of the windowed new cells (Job E and earlier sets; from the files written by ap_attack / ap_dilscore)
    for m in new_fams:
        if m == "m3a":
            continue
        stv = 256 if m == "r1dao" else 512
        for d in a.new:
            for p in score_files(d, m):
                z = np.load(p)
                if "nwin" in z.files:
                    t = z["tot"]
                    tt = np.minimum(t, 32768)
                    exp = np.clip(-(-tt // 512), 1, 64) if stv == 512 else np.where(tt <= 512, 1, -(-(tt - 512) // 256) + 1)
                    assert (z["nwin"] == exp).all(), f"{m} {p}: window counts differ from the formula"
    chk["window_counts_equal_formula"] = True
    # ---- sets
    early_names = [x for x in EARLY if any(x in E[m] for m in models)]
    jobe_names = [x for x in JOBE if any(x in J[m] for m in models)]
    all_names = early_names + jobe_names
    ZS = {}
    for m in models:
        arr = np.full((10, len(all_names), n), np.nan)
        for k, x in enumerate(all_names):
            src = E[m] if x in early_names else J[m]
            if x in src:
                arr[:, k] = src[x]
        ZS[m] = arr
    # ---- point values
    point = {m: per_seed(Zc[m], np.nan_to_num(ZS[m], nan=-1e9), y) for m in models}
    for m in models:
        for k, x in enumerate(all_names):
            if np.isnan(ZS[m][0, k, 0]):
                point[m][0][:, k] = np.nan
                point[m][1][:, k] = np.nan
    # ---- bootstrap
    members = {}
    for c in (0, 1):
        idx = np.where(y == c)[0]
        u, inv = np.unique(groups[idx], return_inverse=True)
        members[c] = [idx[inv == k] for k in range(len(u))]
    rng = np.random.default_rng(0)
    B = a.boot
    D = {m: np.zeros((B, len(all_names))) for m in models}
    F = {m: np.zeros((B, len(all_names))) for m in models}
    CL = {m: np.zeros((B, 5)) for m in models}
    ZSn = {m: np.nan_to_num(ZS[m], nan=-1e9) for m in models}
    for b in range(B):
        sel = np.concatenate([np.concatenate([members[c][i] for i in rng.integers(0, len(members[c]), len(members[c]))]) for c in (0, 1)])
        for m in models:
            d, f = det_fpr(Zc[m], ZSn[m], y, sel)
            miss = np.isnan(ZS[m][0, :, 0])
            d[miss], f[miss] = np.nan, np.nan
            D[m][b], F[m][b] = d, f
            CL[m][b] = np.mean([C.roc_summary(y[sel], z[sel]) for z in Zc[m]], axis=0)
        if b % 100 == 0:
            print(f"bootstrap {b}/{B}", flush=True)
    pct = lambda x: np.nanpercentile(x, [2.5, 97.5], axis=0)
    res = {"models": models, "sets": all_names, "n_malware": int((y == 1).sum()), "n_benign": int((y == 0).sum()), "bootstrap": {"resamples": B, "seed": 0, "groups": int(len(set(groups)))}, "cells": {}, "contrasts": {}, "clean": {}}
    # point values must equal the full-set values
    for m in models:
        d_full, f_full = det_fpr(Zc[m], ZSn[m], y, np.arange(n))
        ok = ~np.isnan(point[m][0].mean(0))
        assert np.allclose(d_full[ok], point[m][0].mean(0)[ok]) and np.allclose(f_full[ok], point[m][1].mean(0)[ok])
        res["cells"][m] = {"detection_mean": (point[m][0].mean(0) * 100).tolist(), "detection_sd": (point[m][0].std(0, ddof=1) * 100).tolist(), "detection_ci": (pct(D[m]) * 100).tolist(),
                           "fpr_mean": (point[m][1].mean(0) * 100).tolist(), "fpr_sd": (point[m][1].std(0, ddof=1) * 100).tolist(), "fpr_ci": (pct(F[m]) * 100).tolist()}
    chk["point_values_equal_full_set"] = True
    idx_of = {"pauc@0.01": 3, "tpr@0.01": 1, "tpr@0.001": 0, "auc": 2}
    pairs = [p for p in PAIRS if p[0] in models and p[1] in models]
    for p, q in pairs:
        dd, ff = (D[p] - D[q]) * 100, (F[p] - F[q]) * 100
        pt_d = (point[p][0].mean(0) - point[q][0].mean(0)) * 100
        pt_f = (point[p][1].mean(0) - point[q][1].mean(0)) * 100
        up = ((point[p][0] - point[q][0]) > 0).sum(0)
        dn = ((point[p][0] - point[q][0]) < 0).sum(0)
        cl = {}
        for c, i in idx_of.items():
            diff = CL[p][:, i] - CL[q][:, i]
            lo, hi = np.percentile(diff, [2.5, 97.5])
            seed_d = np.array([C.roc_summary(y, Zc[p][s])[i] - C.roc_summary(y, Zc[q][s])[i] for s in SEEDS])
            cl[c] = {"mean": float(seed_d.mean()), "ci": [float(lo), float(hi)], "seeds_up": int((seed_d > 0).sum()), "seeds_down": int((seed_d < 0).sum())}
        res["contrasts"][f"{p}-{q}"] = {"detection": pt_d.tolist(), "detection_ci": pct(dd).tolist(), "fpr": pt_f.tolist(), "fpr_ci": pct(ff).tolist(), "seeds_up": up.tolist(), "seeds_down": dn.tolist(), "clean": cl}
    # ---- clean tables
    T = {m: metrics_of(y, Zc[m]) for m in models}
    ens = {m: C.binary_metrics(y, Zc[m].mean(0), decision=0.0) for m in models}
    Lc = ["# Clean April test, 10 seeds each, one evaluation per model (per-seed mean ± std)", "",
          md([[DISP[m], len(T[m]["auc"])] + [ms(T[m][c], d) for c, _, d in COLS] for m in models], ["model", "n"] + [c[1] for c in COLS]), "",
          "(F1 at logit 0. TPR@1e-2 is the detection at the clean 1% threshold of each model and seed.)", "", "10-seed ensembles (mean logit):", "",
          md([[DISP[m], f"{ens[m]['tpr@0.001']:.3f}", f"{ens[m]['tpr@0.01']:.3f}", f"{ens[m]['auc']:.4f}", f"{ens[m]['f1@0.5']:.3f}", f"**{ens[m]['pauc@0.01']:.3f}**", f"{ens[m]['pauc@0.001']:.3f}"] for m in models], ["model", "TPR@1e-3", "TPR@1e-2", "AUC", "F1", "**pAUC@1e-2**", "pAUC@1e-3"]), "",
          "## Differences (points ×100; mean of the 10 per-seed differences; cluster 95% interval of the seed mean; seeds going each way). Resolved = the cluster interval of pAUC@1e-2 excludes 0.", ""]
    rows = []
    for p, q in pairs:
        for c, lbl, d in BOOT:
            if c not in idx_of:
                continue
            v = res["contrasts"][f"{p}-{q}"]["clean"][c]
            lo, hi = v["ci"]
            outc = ("**RESOLVED " + ("better" if v["mean"] > 0 else "worse") + "**" if (lo > 0 or hi < 0) else "not resolved") if c == "pauc@0.01" else ("interval excludes 0 (descriptive)" if (lo > 0 or hi < 0) else "interval contains 0 (descriptive)")
            rows.append([f"{DISP[p]} − {DISP[q]}", lbl, f"{100 * v['mean']:+.2f}", f"[{100 * lo:+.2f}, {100 * hi:+.2f}]", f"{v['seeds_up']} up / {v['seeds_down']} down", outc])
    Lc.append(md(rows, ["difference", "metric", "mean difference", "cluster 95% CI", "seeds", "outcome"]))
    thr = {m: np.array([thr_of(Zc[m][s], np.where(y == 0)[0]) for s in SEEDS]) for m in models}
    flag = {m: Zc[m] > thr[m][:, None] for m in models}
    frows = [[g, int((fam_arr == g).sum())] + [f"{100 * flag[m][:, fam_arr == g].mean(1).mean():.1f} ± {100 * flag[m][:, fam_arr == g].mean(1).std(ddof=1):.1f}" for m in models] for g in sorted(set(fam_arr))]
    Lc += ["", "## Detection rate per family at the clean 1% threshold (%; clean and windows_syswow64 = false-positive rate, equal to the target by construction)", "", md(frows, ["family", "n"] + [DISP[m] for m in models])]
    open(os.path.join(a.out, "clean.md"), "w").write("\n".join(Lc) + "\n")
    res["clean"] = {m: {c: np.asarray(v).round(6).tolist() for c, v in T[m].items()} for m in models}
    # ---- seen / unseen
    from baseline import gs_seen_unseen as SU
    jt = G.january_table()
    hap = jt["test"]["hash_apis"]
    seen = np.array([h in set(jt["train"]["hash_apis"]) for h in hap])
    Ls = ["# Seen / unseen sequences (April reports whose hash_apis is / is not in the January training set; thresholds within the subset; 10 seeds)", ""]
    res["seen_unseen"] = {}
    srows = []
    for sname, mask in (("seen", seen), ("unseen", ~seen)):
        ys = y[mask]
        Zm = {DISP[m]: Zc[m][:, mask] for m in models}
        pr = [(DISP[p], DISP[q]) for p, q in pairs]
        (_, _, _), cis = SU.task((sname, sname, "cluster", ys, groups[mask], Zm, pr, a.boot))
        for m in models:
            S_ = np.array([C.roc_summary(ys, z) for z in Zm[DISP[m]]])
            srows.append([sname, int(mask.sum()), DISP[m], f"{S_[:, 3].mean():.3f} ± {S_[:, 3].std(ddof=1):.3f}", f"[{cis['models'][DISP[m]]['pauc'][0]:.3f}, {cis['models'][DISP[m]]['pauc'][1]:.3f}]",
                          f"{S_[:, 1].mean():.3f} ± {S_[:, 1].std(ddof=1):.3f}"])
            res["seen_unseen"].setdefault(sname, {})[m] = {"pauc": float(S_[:, 3].mean()), "tpr01": float(S_[:, 1].mean())}
        for (p, q) in pairs:
            Sp = np.array([C.roc_summary(ys, z) for z in Zm[DISP[p]]])[:, 3]
            Sq = np.array([C.roc_summary(ys, z) for z in Zm[DISP[q]]])[:, 3]
            ci = cis["pairs"][f"{DISP[p]}|{DISP[q]}"]["pauc"]
            res["seen_unseen"][sname][f"{p}-{q}"] = {"diff_pauc": float((Sp - Sq).mean()), "ci": ci, "resolved": bool(ci[0] > 0 or ci[1] < 0)}
    Ls.append(md(srows, ["subset", "n", "model", "pAUC@1e-2 (mean ± SD)", "cluster 95% CI of the mean", "TPR@1e-2"]))
    Ls += ["", "## Differences in pAUC@1e-2 (points), cluster 95% interval", "", md([[s, f"{DISP[p]} − {DISP[q]}", f"{100 * res['seen_unseen'][s][f'{p}-{q}']['diff_pauc']:+.2f}", f"[{100 * res['seen_unseen'][s][f'{p}-{q}']['ci'][0]:+.2f}, {100 * res['seen_unseen'][s][f'{p}-{q}']['ci'][1]:+.2f}]",
                                                                     "resolved" if res["seen_unseen"][s][f"{p}-{q}"]["resolved"] else "not resolved"] for s in ("seen", "unseen") for p, q in pairs], ["subset", "difference", "mean", "cluster 95% CI", "outcome"])]
    open(os.path.join(a.out, "seen_unseen.md"), "w").write("\n".join(Ls) + "\n")
    # ---- tables of the attack sets
    def det_table(names, title, fname):
        L = [f"# {title}", "", "Detection = % of the 9,399 April malware reports above the model-seed's clean 1% threshold after the edit; padded-benign FPR = % of April benign above it after the same edit. Mean ± SD over the 10 seeds; [cluster 95% interval of the seed mean].", "",
             "## Detection (%)", "", "| set | " + " | ".join(DISP[m] for m in models) + " |", "|---|" + "---|" * len(models)]
        cells = res["cells"]
        for x in names:
            j = all_names.index(x)
            L.append(f"| {x} | " + " | ".join("-" if np.isnan(cells[m]["detection_mean"][j]) else f"{cells[m]['detection_mean'][j]:.1f} ± {cells[m]['detection_sd'][j]:.1f} [{cells[m]['detection_ci'][0][j]:.1f}, {cells[m]['detection_ci'][1][j]:.1f}]" for m in models) + " |")
        L += ["", "## Padded-benign FPR (%)", "", "| set | " + " | ".join(DISP[m] for m in models) + " |", "|---|" + "---|" * len(models)]
        for x in names:
            j = all_names.index(x)
            L.append(f"| {x} | " + " | ".join("-" if np.isnan(cells[m]["fpr_mean"][j]) else f"{cells[m]['fpr_mean'][j]:.2f} ± {cells[m]['fpr_sd'][j]:.2f}" for m in models) + " |")
        open(os.path.join(a.out, fname), "w").write("\n".join(L) + "\n")
    det_table(early_names, "Earlier attack sets (prepend / insert / natural order / adaptive), April", "attacks_prepend_insert.md")
    det_table(jobe_names, "Job E sets (append, interleave, pa), April", "attacks_append.md")
    # ---- contrasts table
    Lt = ["# Contrasts (cluster bootstrap, 1,000 resamples, numpy seed 0, groups = hash_apis, thresholds recomputed per resample)", "",
          "Difference in detection at the clean 1% threshold, points; mean over the 10 seeds [cluster 95% interval]; seeds up / down. **Bold = the interval excludes 0 (resolved).**", ""]
    for p, q in pairs:
        c = res["contrasts"][f"{p}-{q}"]
        Lt += [f"## {DISP[p]} − {DISP[q]}", "", "| set | d detection | seeds up / down | d padded-benign FPR |", "|---|---|---|---|"]
        for x in all_names:
            j = all_names.index(x)
            if np.isnan(c["detection"][j]):
                continue
            lo, hi = c["detection_ci"][0][j], c["detection_ci"][1][j]
            s = fmt(c["detection"][j], lo, hi)
            Lt.append(f"| {x} | {'**' + s + '**' if (lo > 0 or hi < 0) else s} | {c['seeds_up'][j]} / {c['seeds_down'][j]} | {fmt(c['fpr'][j], c['fpr_ci'][0][j], c['fpr_ci'][1][j], 2)} |")
        Lt.append("")
    open(os.path.join(a.out, "contrasts.md"), "w").write("\n".join(Lt) + "\n")
    # ---- claims (NOTES section 6)
    def val(p, q, x, key="detection"):
        j = all_names.index(x)
        c = res["contrasts"][f"{p}-{q}"]
        return c[key][j], c[f"{key}_ci"][0][j], c[f"{key}_ci"][1][j]
    claims = {}
    for new, ref in (("m3a", "m3"), ("r1da", "r1d"), ("r1dao", "r1d")):
        if new not in models:
            continue
        a_pt, a_lo, a_hi = val(new, ref, "app_rnd_1000")
        cl = res["contrasts"][f"{new}-{ref}"]["clean"]["pauc@0.01"]
        c_pt, c_lo, c_hi = val(new, ref, "random_100_prepend")
        j = all_names.index("app_rnd_1000")
        fpr_new = res["cells"][new]["fpr_mean"][j]
        a_ok, b_ok, c_ok, d_ok = a_lo > 0, not (cl["ci"][1] < 0), not (c_hi < -5), fpr_new <= 2.0
        verdict = "append weakness fixed" if (a_ok and b_ok and c_ok and d_ok) else ("no difference shown" if (not a_ok and a_hi >= 0 and b_ok and c_ok and d_ok) else "worse")
        failed = [nm for nm, ok in (("a: append-1000 detection not resolved higher", a_ok), ("b: clean pAUC resolved lower", b_ok), ("c: random-100 prepend resolved lower by more than 5 points", c_ok), ("d: padded-benign FPR under append-1000 above 2%", d_ok)) if not ok]
        claims[f"{new} vs {ref}"] = {"verdict": verdict, "failed_criteria": failed, "a_app_rnd_1000": {"diff": a_pt, "ci": [a_lo, a_hi], "resolved_higher": bool(a_ok)}, "b_clean_pauc": {"diff": cl["mean"], "ci": cl["ci"], "not_resolved_lower": bool(b_ok)},
                                     "c_random_100_prepend": {"diff": c_pt, "ci": [c_lo, c_hi], "not_lower_by_more_than_5": bool(c_ok)}, "d_fpr_app_rnd_1000_pct": fpr_new, "fpr_ok": bool(d_ok)}
    if "r1dao" in models and "r1da" in models:
        ok_sets = {}
        for x in ("app_rnd_1000", "app_nat_1000"):
            pt, lo, hi = val("r1dao", "r1da", x)
            ok_sets[x] = {"diff": pt, "ci": [lo, hi], "resolved_positive": bool(lo > 0)}
        cl = res["contrasts"]["r1dao-r1da"]["clean"]["pauc@0.01"]
        helps = all(v["resolved_positive"] for v in ok_sets.values()) and not (cl["ci"][1] < 0)
        claims["overlap"] = {"verdict": "overlap helps" if helps else "no difference shown or worse (see the intervals)", "sets": ok_sets, "clean_pauc": {"diff": cl["mean"], "ci": cl["ci"], "not_resolved_lower": bool(not (cl["ci"][1] < 0))},
                             "append_sets_all": {x: {"diff": val("r1dao", "r1da", x)[0], "ci": list(val("r1dao", "r1da", x)[1:])} for x in jobe_names if x.startswith("app_")}}
    res["claims"] = claims
    # ---- greedy
    Lg = ["# White-box greedy attacks (500 April malware reports, seeds 0-2; share still flagged at the model-seed's clean 1% threshold)", ""]
    gres = {}
    for kind, key, dirs in (("prepend (50 steps)", "wb_prepend", WB_PRE), ("append, window level (32 steps)", "wb_append", WB_APP)):
        Lg += [f"## {kind}", "", "| model | unedited | final (mean ± SD over seeds) | seeds | padded benign flagged after k appended blocks (append only) |", "|---|---|---|---|---|"]
        for m in models:
            files = sorted(glob.glob(os.path.join(dirs[m], f"wb_{m}_seed*.npz"))) if m in dirs else []
            for d in a.new:
                files += sorted(glob.glob(os.path.join(d, "**", key, f"wb_{m}_seed*.npz"), recursive=True))
            files = list(dict.fromkeys(files))
            if not files:
                continue
            W = [np.load(f) for f in files]
            fl = np.array([(w["best"] > float(w["t1"])).mean(1) * 100 for w in W])
            gres.setdefault(kind, {})[m] = {"flagged_unedited": float(fl[:, 0].mean()), "flagged_final_mean": float(fl[:, -1].mean()), "flagged_final_sd": float(fl[:, -1].std(ddof=1)) if len(fl) > 1 else 0.0, "n_seeds": len(W), "per_seed_final": fl[:, -1].tolist()}
            Lg.append(f"| {DISP[m]} | {fl[:, 0].mean():.1f} | {fl[:, -1].mean():.1f} ± {fl[:, -1].std(ddof=1) if len(fl) > 1 else 0:.1f} | {len(W)} | " + ("; ".join(f"k={k}: {np.mean([(w[f'ben_k{k}'] > float(w['t1'])).mean() * 100 for w in W]):.1f}%" for k in (8, 16, 32)) if "ben_k8" in W[0].files else "-") + " |")
        Lg.append("")
    res["greedy"] = gres
    open(os.path.join(a.out, "greedy.md"), "w").write("\n".join(Lg) + "\n")
    # ---- scores of the new cells (scores only) and results
    for m in new_fams:
        np.savez_compressed(os.path.join(a.out, f"scores_{m}.npz"), names=np.array(all_names), clean=Zc[m].astype(np.float32), **{f"seed{s}": ZS[m][s].astype(np.float32) for s in SEEDS})
    json.dump(res, open(os.path.join(a.out, "results.json"), "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    json.dump(chk, open(os.path.join(a.out, "checks_eval.json"), "w"), indent=1)
    print(json.dumps({k: v["verdict"] for k, v in claims.items()}, indent=1))


if __name__ == "__main__":
    main()
