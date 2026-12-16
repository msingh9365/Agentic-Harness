"""
JOB J evaluation = April opening 38 (results/families/NOTES.md section 4). Run ONCE after all final runs exist.   (OURS)

    python -m baseline.fam_eval --runs <dir with F/m1, F/m3> --lgbm <lgbm_mc_april.npz> --binary <dir with m1/, m3/ seed<k>_april.npy> --labels <labels.npz> --out results/families

Primary: April macro-F1 (8 classes, argmax), mean over 10 seeds; MC-M3 minus MC-M1 paired by seed; stratified (reports within class) and cluster ((hash_apis group, class) cells within class)
bootstrap, 1,000 resamples, numpy default_rng(0), the same resample count vectors for every model; resolved only if both 95% intervals exclude 0 AND >= 7 of 10 seeds the same way.
Secondary (descriptive): per-class recall / precision / F1, confusion matrix, malware-only macro-F1, balanced accuracy, ensemble, seen / unseen, padding sets (Q3), detection view (Q4).
"""
import argparse
import json
import os

import numpy as np

from baseline import common as C

K, NTE, SEEDS, B = 8, 17402, list(range(10)), 1000
CLASSES = ["benign", "backdoor", "coinminer", "dropper", "keylogger", "ransomware", "rat", "trojan"]
SETS = ["clean", "random_20_prepend", "random_100_prepend"]
APR_COUNTS = [8003, 1940, 1684, 252, 1041, 2139, 1258, 1085]


# ------------------------------------------------------------------------------------------------ metrics on count-weighted reports
def conf(y, p, w=None, k=K):
    return np.bincount(y * k + p, weights=w, minlength=k * k).reshape(k, k)


def f1s(cm):
    tp = np.diag(cm)
    rec = np.divide(tp, cm.sum(1), out=np.zeros(len(tp)), where=cm.sum(1) > 0)
    pre = np.divide(tp, cm.sum(0), out=np.zeros(len(tp)), where=cm.sum(0) > 0)
    f = np.divide(2 * pre * rec, pre + rec, out=np.zeros(len(tp)), where=(pre + rec) > 0)
    return f, rec, pre


def macro_f1(y, p, w=None, k=K):
    return float(f1s(conf(y, p, w, k))[0].mean())


def mal_pred(z):
    """argmax over the 7 malware logits, coded 0..6 (= class - 1)"""
    return z[..., 1:].argmax(-1)


def det_score(z):
    z = z.astype(np.float64)
    m = z[..., 1:].max(-1, keepdims=True)
    return (m[..., 0] + np.log(np.exp(z[..., 1:] - m).sum(-1))) - z[..., 0]


class WROC:
    """weighted ROC of one score vector: sort once, then pAUC@1e-2 for any count vector."""

    def __init__(self, s, yb):
        o = np.argsort(-s, kind="stable")
        self.o, self.yb = o, yb[o]
        ss = s[o]
        self.ends = np.r_[np.flatnonzero(np.diff(ss) != 0), len(ss) - 1]     # last index of each tied block

    def pauc(self, w=None, max_fpr=1e-2):
        w = np.ones(len(self.o)) if w is None else w[self.o]
        tp, fp = np.cumsum(w * self.yb)[self.ends], np.cumsum(w * (1 - self.yb))[self.ends]
        fpr, tpr = np.r_[0.0, fp / fp[-1]], np.r_[0.0, tp / tp[-1]]
        return C.pauc_from_roc(fpr, tpr, max_fpr)


def tpr_at(s, yb, fpr=1e-2):
    from sklearn.metrics import roc_curve
    f, t, _ = roc_curve(yb, s)
    return float(t[f <= fpr][-1])


# ------------------------------------------------------------------------------------------------ bootstrap count vectors
def boot_counts(y, groups, kind, rng):
    """[B, n] multiplicities of a stratified (reports within class) or cluster ((group, class) cells within class) resample."""
    n = len(y)
    out = np.zeros((B, n), dtype=np.float64)
    if kind == "strat":
        idx = [np.flatnonzero(y == c) for c in range(K)]
        for b in range(B):
            for ix in idx:
                out[b] += np.bincount(rng.choice(ix, len(ix)), minlength=n)
        return out
    cell = np.unique(np.c_[groups, y], axis=0, return_inverse=True)[1].ravel()
    cls_cells = []
    for c in range(K):
        cc = np.unique(cell[y == c])
        cls_cells.append(cc)
    n_cell = cell.max() + 1
    for b in range(B):
        mult = np.zeros(n_cell)
        for cc in cls_cells:
            mult += np.bincount(rng.choice(cc, len(cc)), minlength=n_cell)
        out[b] = mult[cell]
    return out


def ci(d):
    lo, hi = np.percentile(d, [2.5, 97.5])
    return [float(lo), float(hi)]


def stop(out, msg):
    open(os.path.join(out, "STOP.txt"), "a").write(msg + "\n")
    raise SystemExit("STOP: " + msg)


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--lgbm", required=True)
    ap.add_argument("--binary", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--test-unseen", default=None, help="tests only: a .npy boolean mask instead of nv_eval.unseen_mask()")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    y = np.load(a.labels)["ym_test"].astype(int)
    assert np.bincount(y, minlength=K).tolist() == APR_COUNTS
    yb = (y > 0).astype(int)
    groups = np.load(os.path.join(C.REPO_ROOT, "baseline", "dr_groups.npz"))["groups"].astype(np.int64)
    assert len(groups) == NTE
    if a.test_unseen:
        unseen = np.load(a.test_unseen)
    else:
        from baseline.nv_eval import unseen_mask
        unseen = unseen_mask()
    Z = {m: np.stack([np.load(os.path.join(a.runs, "F", m, f"seed{s}.npz"))["z"] for s in SEEDS]).astype(np.float64) for m in ("m1", "m3")}   # [10, 3, n, 8]
    for m in Z:
        assert Z[m].shape == (10, 3, NTE, K), Z[m].shape
        names = np.load(os.path.join(a.runs, "F", m, "seed0.npz"))["names"].tolist()
        assert names == SETS, names
    lg = np.load(a.lgbm)
    assert lg["names"].tolist() == SETS
    Z["lgbm"] = np.repeat(lg["z"].astype(np.float64)[None], 10, axis=0)
    BIN = {m: np.stack([np.load(os.path.join(a.binary, m, f"seed{s}_april.npy")).astype(np.float64).reshape(-1) for s in SEEDS]) for m in ("m1", "m3")}
    models = ("m1", "m3", "lgbm")
    label = {"m1": "MC-M1", "m3": "MC-M3", "lgbm": "LGBM-MC"}
    P = {m: Z[m].argmax(-1) for m in models}                                    # [10, 3, n]
    chk = {"april_counts": APR_COUNTS, "unseen_reports": int(unseen.sum()), "groups": int(groups.max() + 1)}

    # collapse guard
    from sklearn.metrics import roc_auc_score
    for m in ("m1", "m3"):
        for s in SEEDS:
            f = macro_f1(y, P[m][s, 0])
            auc = roc_auc_score(yb, det_score(Z[m][s, 0]))
            if f < 0.2 or auc < 0.6:
                stop(a.out, f"collapse guard: {m} seed {s} clean macro-F1 {f:.3f}, detection AUC {auc:.3f}")
    chk["collapse_guard"] = "passed"

    R = {"models": label, "point": {}, "contrasts": {}, "detection": {}}
    subsets = {"all": np.ones(NTE, bool), "seen": ~unseen, "unseen": unseen}
    # point estimates
    for m in models:
        R["point"][m] = {}
        for si, sn in enumerate(SETS):
            for sub, mask in subsets.items():
                if si and sub != "all":
                    continue
                ym = y[mask]
                per = []
                for s in SEEDS:
                    cm = conf(ym, P[m][s, si][mask])
                    f, rec, pre = f1s(cm)
                    mal = y[mask] > 0
                    fm = macro_f1(ym[mal] - 1, mal_pred(Z[m][s, si][mask][mal]), k=K - 1)
                    per.append({"macro_f1": float(f.mean()), "f1": f.tolist(), "recall": rec.tolist(), "precision": pre.tolist(), "balanced_acc": float(rec.mean()),
                                "malware_only_macro_f1": fm, "cm_rownorm": (cm / np.maximum(cm.sum(1, keepdims=True), 1)).tolist()})
                ens = Z[m][:, si][:, mask].mean(0)
                cme = conf(ym, ens.argmax(-1))
                fe = f1s(cme)
                key = f"{sn}/{sub}"
                R["point"][m][key] = {
                    "n": int(mask.sum()),
                    "macro_f1_seeds": [p["macro_f1"] for p in per], "macro_f1_mean": float(np.mean([p["macro_f1"] for p in per])), "macro_f1_sd": float(np.std([p["macro_f1"] for p in per], ddof=1)),
                    "malware_only_macro_f1_mean": float(np.mean([p["malware_only_macro_f1"] for p in per])), "balanced_acc_mean": float(np.mean([p["balanced_acc"] for p in per])),
                    "f1_mean": np.mean([p["f1"] for p in per], 0).tolist(), "recall_mean": np.mean([p["recall"] for p in per], 0).tolist(),
                    "precision_mean": np.mean([p["precision"] for p in per], 0).tolist(), "recall_sd": np.std([p["recall"] for p in per], 0, ddof=1).tolist(),
                    "cm_rownorm_mean": np.mean([p["cm_rownorm"] for p in per], 0).tolist(),
                    "ensemble_macro_f1": float(fe[0].mean()), "ensemble_recall": fe[1].tolist()}

    # bootstrap (same count vectors for every model and contrast)
    rng = np.random.default_rng(0)
    W = {"strat": boot_counts(y, groups, "strat", rng), "cluster": boot_counts(y, groups, "cluster", rng)}
    chk["bootstrap"] = {"resamples": B, "seed": 0, "order": "stratified first, then cluster, one generator"}

    def boot_mf1(m, si, mask, w):
        ym = y[mask]
        return np.array([[macro_f1(ym, P[m][s, si][mask], w[b][mask]) for s in SEEDS] for b in range(B)]).mean(1)     # [B] seed-mean

    pairs = [("m3", "m1"), ("lgbm", "m1"), ("lgbm", "m3")]
    for si, sn in enumerate(SETS):
        for sub, mask in subsets.items():
            if si and sub != "all":
                continue
            key = f"{sn}/{sub}"
            bm = {kind: {m: boot_mf1(m, si, mask, W[kind]) for m in models} for kind in W}
            for x1, x0 in pairs:
                d_seed = np.array(R["point"][x1][key]["macro_f1_seeds"]) - np.array(R["point"][x0][key]["macro_f1_seeds"])
                ent = {"diff": float(d_seed.mean()), "seeds_up": int((d_seed > 0).sum()), "seeds_down": int((d_seed < 0).sum())}
                for kind in W:
                    ent[f"ci_{kind}"] = ci(bm[kind][x1] - bm[kind][x0])
                same = max(ent["seeds_up"], ent["seeds_down"]) >= 7 if x1 != "lgbm" else True
                excl = all(lo > 0 or hi < 0 for lo, hi in (ent["ci_strat"], ent["ci_cluster"]))
                ent["resolved"] = bool(excl and same and (np.sign(ent["ci_strat"][0]) == np.sign(ent["ci_cluster"][0])))
                R["contrasts"][f"{x1}-{x0}|{key}"] = ent
            print(f"bootstrap done: {key}", flush=True)

    # Q4 detection view (clean set): 8-class detection score vs the binary final models
    Wc = W["cluster"]
    for m in ("m1", "m3"):
        sc = det_score(Z[m][:, 0])                                              # [10, n]
        pa_mc = np.array([WROC(sc[s], yb).pauc() for s in SEEDS])
        pa_bi = np.array([WROC(BIN[m][s], yb).pauc() for s in SEEDS])
        r_mc, r_bi = [WROC(sc[s], yb) for s in SEEDS], [WROC(BIN[m][s], yb) for s in SEEDS]
        bd = np.array([np.mean([r_mc[s].pauc(Wc[b]) - r_bi[s].pauc(Wc[b]) for s in SEEDS]) for b in range(B)])
        d = pa_mc - pa_bi
        R["detection"][m] = {"pauc_8class_mean": float(pa_mc.mean()), "pauc_binary_mean": float(pa_bi.mean()), "diff": float(d.mean()), "ci_cluster": ci(bd),
                             "seeds_up": int((d > 0).sum()), "seeds_down": int((d < 0).sum()),
                             "tpr1_8class_mean": float(np.mean([tpr_at(sc[s], yb) for s in SEEDS])), "tpr1_binary_mean": float(np.mean([tpr_at(BIN[m][s], yb) for s in SEEDS])),
                             "auc_8class_mean": float(np.mean([roc_auc_score(yb, sc[s]) for s in SEEDS]))}
    sl = det_score(Z["lgbm"][0, 0])
    R["detection"]["lgbm"] = {"pauc_8class": WROC(sl, yb).pauc(), "tpr1_8class": tpr_at(sl, yb)}
    json.dump(R, open(os.path.join(a.out, "results.json"), "w"), indent=1)
    json.dump(chk, open(os.path.join(a.out, "checks.json"), "w"), indent=1)
    write_tables(R, a.out)
    fig(R, a.out)
    print("done", flush=True)


def pts(v):
    return f"{100 * v:.1f}"


def write_tables(R, out):
    L = ["# Job J: April results (April opening 38)", "", "Macro-F1 etc. in points (x100), mean over 10 seeds (LGBM-MC: one deterministic model). Intervals: 95% bootstrap of the seed-mean difference, 1,000 resamples.", ""]
    L += ["## Q1 / Q2: macro-F1 (8 classes)", "", "| set | MC-M1 | MC-M3 | LGBM-MC | MC-M1 ens | MC-M3 ens | malware-only MC-M1 / MC-M3 / LGBM |", "|---|---|---|---|---|---|---|"]
    for key in ["clean/all", "clean/seen", "clean/unseen", "random_20_prepend/all", "random_100_prepend/all"]:
        p = {m: R["point"][m][key] for m in ("m1", "m3", "lgbm")}
        L.append(f"| {key} (n {p['m1']['n']:,}) | {pts(p['m1']['macro_f1_mean'])} ± {pts(p['m1']['macro_f1_sd'])} | {pts(p['m3']['macro_f1_mean'])} ± {pts(p['m3']['macro_f1_sd'])} | {pts(p['lgbm']['macro_f1_mean'])} | "
                 f"{pts(p['m1']['ensemble_macro_f1'])} | {pts(p['m3']['ensemble_macro_f1'])} | {pts(p['m1']['malware_only_macro_f1_mean'])} / {pts(p['m3']['malware_only_macro_f1_mean'])} / {pts(p['lgbm']['malware_only_macro_f1_mean'])} |")
    L += ["", "## Contrasts of macro-F1 (points)", "", "| contrast | set | difference | stratified CI | cluster CI | seeds up / down | resolved |", "|---|---|---|---|---|---|---|"]
    for k, e in R["contrasts"].items():
        c, s = k.split("|")
        c = c.replace("m3", "MC-M3").replace("m1", "MC-M1").replace("lgbm", "LGBM-MC")
        L.append(f"| {c} | {s} | {100 * e['diff']:+.1f} | [{100 * e['ci_strat'][0]:+.1f}, {100 * e['ci_strat'][1]:+.1f}] | [{100 * e['ci_cluster'][0]:+.1f}, {100 * e['ci_cluster'][1]:+.1f}] | "
                 f"{e['seeds_up']} / {e['seeds_down']} | {'**yes**' if e['resolved'] else 'no'} |")
    for key in ["clean/all", "clean/seen", "clean/unseen", "random_20_prepend/all", "random_100_prepend/all"]:
        L += ["", f"## Per class, {key} (recall / precision / F1, points)", "", "| class | April n (whole April) | MC-M1 | MC-M3 | LGBM-MC |", "|---|---|---|---|---|"]
        for c in range(K):
            row = [f"{pts(R['point'][m][key]['recall_mean'][c])} / {pts(R['point'][m][key]['precision_mean'][c])} / {pts(R['point'][m][key]['f1_mean'][c])}" for m in ("m1", "m3", "lgbm")]
            L.append(f"| {CLASSES[c]} | {APR_COUNTS[c]:,} | " + " | ".join(row) + " |")
    L += ["", "## Confusion matrices, clean/all (row = true class, % of the row, mean over seeds)", ""]
    for m in ("m1", "m3", "lgbm"):
        cm = np.array(R["point"][m]["clean/all"]["cm_rownorm_mean"])
        L += [f"**{R['models'][m]}**", "", "| true \\ predicted | " + " | ".join(CLASSES) + " |", "|---|" + "---|" * K]
        L += [f"| {CLASSES[i]} | " + " | ".join(f"{100 * v:.0f}" for v in cm[i]) + " |" for i in range(K)]
        L.append("")
    L += ["## Q4: the 8-class model as a detector (clean April; descriptive)", "", "| model | pAUC@1e-2 8-class | pAUC@1e-2 binary final | diff | cluster CI | seeds up / down | detection at 1% FPR 8-class / binary |", "|---|---|---|---|---|---|---|"]
    for m in ("m1", "m3"):
        d = R["detection"][m]
        L.append(f"| {m.upper()} | {pts(d['pauc_8class_mean'])} | {pts(d['pauc_binary_mean'])} | {100 * d['diff']:+.1f} | [{100 * d['ci_cluster'][0]:+.1f}, {100 * d['ci_cluster'][1]:+.1f}] | {d['seeds_up']} / {d['seeds_down']} | "
                 f"{pts(d['tpr1_8class_mean'])} / {pts(d['tpr1_binary_mean'])} |")
    L.append(f"| LGBM-MC | {pts(R['detection']['lgbm']['pauc_8class'])} | (C1' binary: 48.3) | | | | {pts(R['detection']['lgbm']['tpr1_8class'])} |")
    open(os.path.join(out, "tables.md"), "w").write("\n".join(L) + "\n")


def fig(R, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.4))
    for ax, m in zip(axs, ("m1", "m3", "lgbm")):
        cm = np.array(R["point"][m]["clean/all"]["cm_rownorm_mean"])
        ax.imshow(cm, cmap="Blues", vmin=0, vmax=1)
        for i in range(K):
            for j in range(K):
                ax.text(j, i, f"{100 * cm[i, j]:.0f}", ha="center", va="center", fontsize=8, color="white" if cm[i, j] > 0.55 else "black")
        ax.set_xticks(range(K), CLASSES, rotation=45, ha="right", fontsize=8)
        ax.set_yticks(range(K), CLASSES, fontsize=8)
        ax.set_title(f"{R['models'][m]}: macro-F1 {100 * R['point'][m]['clean/all']['macro_f1_mean']:.1f}", fontsize=10)
        ax.set_xlabel("predicted")
    axs[0].set_ylabel("true class")
    fig.suptitle("April 2022, row-normalised confusion (% of each true class; mean over 10 seeds)", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig_confusion.png"), dpi=130)


if __name__ == "__main__":
    main()
