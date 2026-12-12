"""
JOB G Part 2 evaluation (April opening 36 = G2, TEST half only): detection against the number of labelled April reports.   (OURS)

    python -m baseline.dr_eval2 --runs <dir(s) holding p2/> --out results/drift [--boot 1000]

Reads p2/<model>/seed<k>.npz written by baseline/dr_train.py (TEST-row logits of every fine-tune, chosen rows, base logits) for seeds 0-4. Checks (STOP.txt and no table if one fails): split sha256 of
baseline/b1_split_data.npz, the chosen rows are ADAPT rows and never TEST rows, the 20% January sample hash is the same for both models of a seed, base logits equal the stored final logits (results/groupsplit/stage_fgh/
stage_i/logits_fixed_models.npz, 2e-3), no TEST AUC < 0.6. Metrics on logits (common.roc_summary): pAUC@1e-2 (primary), detection = TPR@1e-2 (threshold on the TEST benign scores), TPR@1e-3, AUC; on all TEST and TEST-unseen.
Contrasts (cluster bootstrap, cells = (hash_apis group, class), numpy default_rng(0), 1,000 resamples, thresholds recomputed; mean over 5 seeds paired by index; resolved = the 95% interval of pAUC@1e-2 excludes 0):
each (strategy, k) - control; uncertain - random and diverse - random at each k; M3 - M1 at every point; control - base.
"""
import argparse
import hashlib
import json
import os

import numpy as np

from baseline import common as C
from baseline.dr_train import KS, STRATS, load_b1, SPLIT_SHA
from baseline.twolevel_eval import cluster_bootstrap
from baseline.v2pe_report import md

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODELS = ["m1", "m3"]
SEEDS = [0, 1, 2, 3, 4]
MET = ["TPR@1e-3", "detection (TPR@1e-2)", "AUC", "pAUC@1e-2", "pAUC@1e-3"]
P = 3
LOGITS = os.path.join(ROOT, "results", "groupsplit", "stage_fgh", "stage_i", "logits_fixed_models.npz")
STRAT_NAME = {"random": "random", "uncertain": "uncertain", "diverse": "uncertain + diverse", "control": "control (k = 0)"}


def stop(out, msg):
    open(os.path.join(out, "STOP.txt"), "a").write(f"Part 2: {msg}\n")
    raise SystemExit("STOP: " + msg)


def find(runs, rel):
    f = [os.path.join(d, rel) for d in runs if os.path.exists(os.path.join(d, rel))]
    assert len(f) == 1, (rel, f)
    return f[0]


def pts(v, d=2):
    return f"{100 * v:+.{d}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    assert hashlib.sha256(open(os.path.join(os.path.dirname(__file__), "b1_split_data.npz"), "rb").read()).hexdigest() == SPLIT_SHA
    adapt, test, unseen, groups_all = load_b1()
    y_all = np.load(os.path.join(ROOT, "results", "logits", "labels.npz"))["y_test"].astype(int)
    y, groups = y_all[test], groups_all[test]
    st = np.load(LOGITS)
    ref = {"m1": st["f1_test"][:5].astype(np.float64), "m3": st["f3_test"][:5].astype(np.float64)}
    configs = [("control", 0)] + [(s, k) for k in KS for s in STRATS]
    Z, chk = {}, {"jan20_sha": {}, "test_auc_min": {}, "base_diff": {}}
    from sklearn.metrics import roc_auc_score
    for m in MODELS:
        for s in SEEDS:
            r = np.load(find(a.runs, f"p2/{m}/seed{s}.npz"))
            j = json.load(open(find(a.runs, f"p2/{m}/seed{s}.json")))
            chk["jan20_sha"].setdefault(str(s), {})[m] = j["jan20_sha256"]
            d = float(np.abs(r["base_logits_test"].astype(np.float64) - ref[m][s][test]).max())
            chk["base_diff"][f"{m}_s{s}"] = d
            if d > 2e-3:
                stop(a.out, f"base logits of {m} seed {s} differ from the stored final logits ({d:.2e})")
            assert np.array_equal(r["unseen"], unseen)
            Z.setdefault((m, "base", 0), []).append(r["base_logits_test"].astype(np.float64))
            for strat, k in configs:
                z = r[f"z_{strat}_{k}"].astype(np.float64)
                sel = r[f"sel_{strat}_{k}"]
                if len(sel) != (0 if k == 0 else k) or (k and (not set(sel.tolist()) <= set(adapt.tolist()) or set(sel.tolist()) & set(test.tolist()))):
                    stop(a.out, f"chosen rows of {m} seed {s} {strat} {k} are not ADAPT rows")
                if z.shape != (len(test),) or not np.isfinite(z).all():
                    stop(a.out, f"bad logits {m} seed {s} {strat} {k}")
                auc = float(roc_auc_score(y, z))
                chk["test_auc_min"][f"{m}_s{s}_{strat}_{k}"] = auc
                if auc < 0.6:
                    stop(a.out, f"collapse: {m} seed {s} {strat} {k} TEST AUC {auc:.3f} < 0.6")
                Z.setdefault((m, strat, k), []).append(z)
    for s in SEEDS:
        if len(set(chk["jan20_sha"][str(s)].values())) != 1:
            stop(a.out, f"the 20% January sample differs between the models of seed {s}")
    chk["all_ok"] = True
    json.dump(chk, open(os.path.join(a.out, "checks_labels.json"), "w"), indent=1)
    Z = {k: np.stack(v) for k, v in Z.items()}
    np.savez_compressed(os.path.join(a.out, "scores_labels_test.npz"), **{f"{m}_{s}_{k}": z.astype(np.float32) for (m, s, k), z in Z.items()}, test_rows=test, unseen=unseen)
    keys = [(m, "base", 0) for m in MODELS] + [(m, s, k) for m in MODELS for (s, k) in configs]
    pairs = []
    for m in MODELS:
        pairs += [((m, s, k), (m, "control", 0)) for (s, k) in configs[1:]]
        pairs += [((m, s, k), (m, "random", k)) for k in KS for s in ("uncertain", "diverse")]
        pairs += [((m, "control", 0), (m, "base", 0))]
    pairs += [(("m3", s, k), ("m1", s, k)) for (s, k) in [("base", 0)] + configs]
    out_res = {}
    L = ["# Part 2: a small labelling budget (April opening 36; TEST half only; 5 seeds; mean ± SD)", "",
         "Fine-tuning of the final M1 / M3 (1/10 of the original lr, 1 epoch) on a random 20% of January + k labelled ADAPT reports (repeated about 1,500 / k times). Control = the same without ADAPT reports. Base = the final model without fine-tuning.",
         "Detection = TPR at the 1% FPR threshold set on the TEST benign scores. Points x100 in the contrast tables.", ""]
    for name, mask in (("all TEST", np.ones(len(test), dtype=bool)), ("TEST-unseen", unseen)):
        ys, gs = y[mask], groups[mask]
        print(f"bootstrap on {name}: {int(mask.sum())} reports ({int(ys.sum())} malware)", flush=True)
        T = {k: np.array([C.roc_summary(ys, z[mask]) for z in Z[k]]) for k in keys}
        cd = cluster_bootstrap(ys, gs, {k: Z[k][:, mask] for k in keys}, pairs, a.boot)
        rows = []
        for m in MODELS:
            for k_ in [(m, "base", 0), (m, "control", 0)] + [(m, s, k) for k in KS for s in STRATS]:
                t = T[k_]
                rows.append([m.upper(), "base (no fine-tuning)" if k_[1] == "base" else STRAT_NAME[k_[1]], k_[2] or "-", f"{t[:, P].mean():.3f} ± {t[:, P].std(ddof=1):.3f}", f"{t[:, 1].mean():.3f} ± {t[:, 1].std(ddof=1):.3f}",
                             f"{t[:, 0].mean():.3f} ± {t[:, 0].std(ddof=1):.3f}", f"{t[:, 2].mean():.4f} ± {t[:, 2].std(ddof=1):.4f}"])
        L += [f"## {name}: {int(mask.sum())} reports ({int(ys.sum())} malicious, {len(set(gs.tolist()))} groups)", "",
              md(rows, ["model", "strategy", "k", "pAUC@1e-2", "detection", "TPR@1e-3", "AUC"]), ""]
        rows, cl = [], {}
        for (n_, b_) in pairs:
            dd = T[n_] - T[b_]
            lo, hi = np.percentile(cd[(n_, b_)], [2.5, 97.5], axis=0)
            up, dn = int((dd[:, P] > 0).sum()), int((dd[:, P] < 0).sum())
            outc = "**RESOLVED " + ("higher" if dd[:, P].mean() > 0 else "lower") + "**" if (lo[P] > 0 or hi[P] < 0) else "not resolved"
            lab = lambda k_: f"{k_[0].upper()} {k_[1] if k_[1] in ('base', 'control') else STRAT_NAME[k_[1]]}{'' if k_[1] in ('base', 'control') else ' k=' + str(k_[2])}"
            rows.append([lab(n_), lab(b_), f"{pts(dd[:, P].mean())} [{pts(lo[P])}, {pts(hi[P])}]", f"{up} up / {dn} down", outc, f"{pts(dd[:, 1].mean())} [{pts(lo[1])}, {pts(hi[1])}]"])
            cl[f"{n_[0]}|{n_[1]}|{n_[2]} - {b_[0]}|{b_[1]}|{b_[2]}"] = {"mean": {MET[i]: float(dd[:, i].mean()) for i in range(5)}, "ci": {MET[i]: [float(lo[i]), float(hi[i])] for i in range(5)}, "seeds_up": up, "seeds_down": dn, "outcome": outc}
        L += [f"### Paired contrasts on {name} (points; cluster 95% interval; resolved = the pAUC@1e-2 interval excludes 0)", "",
              md(rows, ["A", "minus B", "pAUC@1e-2 difference [95% CI]", "seeds", "outcome", "detection difference [CI]"]), ""]
        out_res[name] = {"table": {f"{k[0]}|{k[1]}|{k[2]}": {MET[i]: T[k][:, i].tolist() for i in range(5)} for k in keys}, "contrasts": cl}
    open(os.path.join(a.out, "labels_tables.md"), "w").write("\n".join(L))
    json.dump(out_res, open(os.path.join(a.out, "results_labels.json"), "w"), indent=1)
    figure(out_res, os.path.join(a.out, "fig_labels_vs_k.png"))
    print("\n".join(L[:60]))


def figure(res, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    col = {"random": "#4C78A8", "uncertain": "#E58606", "diverse": "#5BA553"}                       # distinct hue, lightness and marker per strategy
    mk = {"random": "o", "uncertain": "s", "diverse": "^"}
    fig, axs = plt.subplots(2, 2, figsize=(10.5, 7.5), sharex=True)
    for ri, name in enumerate(["all TEST", "TEST-unseen"]):
        for ci, m in enumerate(MODELS):
            ax = axs[ri, ci]
            tab = res[name]["table"]
            ctrl = np.array(tab[f"{m}|control|0"]["pAUC@1e-2"])
            base = np.array(tab[f"{m}|base|0"]["pAUC@1e-2"])
            ax.axhline(base.mean(), color="#555555", ls=":", lw=1.2)
            ax.text(515, base.mean(), "base", va="center", fontsize=8, color="#333333")
            xs = [0] + list(KS)
            for s in STRATS:
                v = [np.array(tab[f"{m}|control|0"]["pAUC@1e-2"])] + [np.array(tab[f"{m}|{s}|{k}"]["pAUC@1e-2"]) for k in KS]
                ax.errorbar(xs, [x.mean() for x in v], yerr=[x.std(ddof=1) for x in v], color=col[s], marker=mk[s], ms=6, lw=1.8, capsize=3, label=STRAT_NAME[s])
            ax.set_title(f"{m.upper()} on {name}", fontsize=11)
            ax.set_xticks(xs)
            ax.set_xticklabels(["0\n(control)", "50", "200", "500"])
            ax.set_xlim(-25, 560)
            ax.grid(axis="y", color="#dddddd", lw=0.6)
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)
            if ci == 0:
                ax.set_ylabel("pAUC@1e-2 (normalised)")
            if ri == 1:
                ax.set_xlabel("labelled April reports k")
    axs[0, 0].legend(frameon=False, fontsize=9, loc="best")
    fig.suptitle("Detection against the number of labelled April reports (mean ± SD over 5 seeds; dotted = base model)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=160)


if __name__ == "__main__":
    main()
