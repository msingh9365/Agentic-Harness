"""
JOB H evaluation (April opening 37): the "unfamiliar report" alarm on the 42 LOFO models and the 6 final models.   (OURS; plan: results/novelty/NOTES.md section 3)

    python -m baseline.nv_eval --runs <dir(s) holding nv/> --out results/novelty [--boot 1000] [--fake]

Checks first (checks_novelty.json; STOP.txt if a stop-check fails): H1 (LOFO April logits = Job G's scores_lofo.npz, <= 1e-4; failure recorded, not a stop), reference logits = stored
(<= 1e-4, recorded), run jsons (0 reports of f in training and in R, benign 24,668, R size, embedding size 64, embed-pass logits = predict logits), arrays finite (17,402,),
April AUC of the logits >= 0.6 for every model (STOP otherwise).
Thresholds (padtest.thresholds): t_q = April-benign score at rank floor(q n_benign) in descending order; flagged = score ABOVE t_q.  Combined alarm = logit > t_0.5% OR N > t_0.5%.
Cluster bootstrap (cells = (hash_apis group, class), resampled within class, default_rng(0), 1,000 draws; ONE draw of the whole April set serves all models; thresholds recomputed on the
resampled benign); value = mean over seeds 0-2; resolved = the 95% percentile interval excludes 0.
"""
import argparse
import json
import os

import numpy as np
from scipy.stats import rankdata

from baseline import common as C
from baseline.twolevel_eval import april_meta

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FAM = {1: "backdoor", 2: "coinminer", 3: "dropper", 4: "keylogger", 5: "ransomware", 6: "rat", 7: "trojan"}
JAN = {1: 11061, 2: 6891, 3: 8243, 4: 4378, 5: 9627, 6: 1697, 7: 8733}
MODELS, SEEDS, NS = ["m1", "m3"], [0, 1, 2], ["n0", "n1", "n2"]
NNAME = {"n0": "N0 (-|logit|)", "n1": "N1 (kNN, k=10)", "n2": "N2 (Mahalanobis)"}
# quantities per (model, target, seed); target = held-out family f (LOFO) or unseen / seen malware (reference)
Q = (["alone1"] + [f"comb_{n}" for n in NS] + [f"benrate_{n}" for n in NS] + [f"flag1_{n}" for n in NS] + [f"auc_{n}" for n in NS]
     + ["oth_alone1"] + [f"oth_comb_{n}" for n in NS])
QI = {q: i for i, q in enumerate(Q)}


def thr(s, q):
    s = np.sort(s)[::-1]
    k = int(np.floor(q * len(s)))
    return s[k] if k < len(s) else -np.inf


def auc_fast(pos, neg):
    r = rankdata(np.concatenate([pos, neg]))
    return (r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def quantities(sc, ben, tgt, oth):
    """sc: dict of April score arrays (z, n0, n1, n2) restricted to the drawn reports; ben / tgt / oth: boolean masks over them. Returns a vector over Q."""
    v = np.full(len(Q), np.nan)
    z = sc["z"]
    t1, t05 = thr(z[ben], 0.01), thr(z[ben], 0.005)
    v[QI["alone1"]] = np.mean(z[tgt] > t1)
    if oth is not None:
        v[QI["oth_alone1"]] = np.mean(z[oth] > t1)
    for n in NS:
        s = sc[n]
        u05, u1 = thr(s[ben], 0.005), thr(s[ben], 0.01)
        comb = (z > t05) | (s > u05)
        v[QI[f"comb_{n}"]] = np.mean(comb[tgt])
        v[QI[f"benrate_{n}"]] = np.mean(comb[ben])
        v[QI[f"flag1_{n}"]] = np.mean(s[tgt] > u1)
        v[QI[f"auc_{n}"]] = auc_fast(s[tgt], s[ben])
        if oth is not None:
            v[QI[f"oth_comb_{n}"]] = np.mean(comb[oth])
    return v


def stop(out, msg):
    open(os.path.join(out, "STOP.txt"), "a").write(f"{msg}\n")
    raise SystemExit("STOP: " + msg)


def find(runs, rel):
    f = [os.path.join(d, rel) for d in runs if os.path.exists(os.path.join(d, rel))]
    assert len(f) == 1, (rel, f)
    return f[0]


def unseen_mask():
    import pandas as pd
    from baseline import groupsplit as G
    jt = G.january_table()
    h_jan = set(np.asarray(jt["train"]["hash_apis"]).astype(str).tolist())
    h_apr = np.asarray(jt["test"]["hash_apis"]).astype(str)
    u = np.array([h not in h_jan for h in h_apr])
    sp = np.load(os.path.join(ROOT, "baseline", "b1_split_data.npz"))
    assert np.array_equal(u[sp["test"]], sp["test_unseen"].astype(bool)), "unseen mask differs from the B1 split's test_unseen"
    return u


def ci(d):
    lo, hi = np.percentile(d, [2.5, 97.5])
    return float(lo), float(hi)


def fmtp(v):
    return f"{100 * v:+.1f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--fake", action="store_true", help="plumbing test on fake scores (no run directory read for scores); writes to --out")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    y = np.load(os.path.join(ROOT, "results", "logits", "labels.npz"))["y_test"].astype(int)
    fam_names, _, groups = april_meta()
    code = np.zeros(len(y), dtype=int)
    for c, n in FAM.items():
        code[fam_names == n] = c
    assert np.array_equal(y, (code > 0).astype(int)) and len(y) == 17402
    assert np.bincount(code, minlength=8).tolist() == [8003, 1940, 1684, 252, 1041, 2139, 1258, 1085]
    unseen = unseen_mask()
    jobg = np.load(os.path.join(ROOT, "results", "drift", "scores_lofo.npz"))
    st = np.load(os.path.join(ROOT, "results", "groupsplit", "stage_fgh", "stage_i", "logits_fixed_models.npz"))
    stored_ref = {"m1": st["f1_test"][:3].astype(np.float64), "m3": st["f3_test"][:3].astype(np.float64)}
    # ------------------------------------------------------------------ load + checks
    S, chk = {}, {"h1": {}, "ref_stored": {}, "runs": {}, "april_auc": {}, "zero_vectors_april": {}}
    rng_fake = np.random.default_rng(123)
    tags = [(f"{m}_f{f}_s{s}", m, f, s) for m in MODELS for f in FAM for s in SEEDS] + [(f"ref_{m}_s{s}", m, 0, s) for m in MODELS for s in SEEDS]
    for tag, m, f, s in tags:
        if a.fake:
            z = (jobg[tag] if f else stored_ref[m][s]).astype(np.float32)
            emb_noise = rng_fake.normal(size=len(y)).astype(np.float32)
            d = {"z": z, "n0": -np.abs(z), "n1": (0.2 * emb_noise + 0.5 * (code == f) * (f > 0)).astype(np.float32), "n2": (emb_noise + 0.3 * y).astype(np.float32)}
            j = {"family_reports_in_training": 0, "family_reports_in_R": 0, "benign_in_training": 24668, "n_train": 75298 - JAN.get(f, 0), "n_R": 75298 - JAN.get(f, 0),
                 "benign_in_R": 24668, "emb_dim": 64, "embed_logit_max_diff": 0.0, "zero_vectors_april": 0, "stored_logits_max_diff": 0.0}
        else:
            npz = np.load(find(a.runs, f"nv/{tag}.npz"))
            d = {k: npz[k].astype(np.float64) for k in ("z", "n0", "n1", "n2")}
            j = json.load(open(find(a.runs, f"nv/{tag}.json")))
        ok = all(v.shape == (17402,) and np.isfinite(v).all() for v in d.values()) and j["emb_dim"] == 64 and j["embed_logit_max_diff"] <= 1e-5
        ok = ok and np.allclose(d["n0"], -np.abs(d["z"]), atol=1e-6)
        if f:
            ok = ok and j["family_reports_in_training"] == 0 and j["family_reports_in_R"] == 0 and j["benign_in_training"] == 24668 and j["n_train"] == 75298 - JAN[f] and j["n_R"] == j["n_train"]
            h = float(np.abs(d["z"].astype(np.float64) - jobg[tag].astype(np.float64)).max())
            chk["h1"][tag] = {"max_abs_diff": h, "ok": bool(h <= 1e-4)}
        else:
            ok = ok and j["n_R"] == 75298 and j["benign_in_R"] == 24668
            h = float(np.abs(d["z"].astype(np.float64) - stored_ref[m][s]).max())
            chk["ref_stored"][tag] = {"max_abs_diff": h, "kernel_value": j.get("stored_logits_max_diff"), "ok": bool(h <= 1e-4)}
        chk["runs"][tag] = bool(ok)
        chk["zero_vectors_april"][tag] = j.get("zero_vectors_april")
        if not ok:
            json.dump(chk, open(os.path.join(a.out, "checks_novelty.json"), "w"), indent=1)
            stop(a.out, f"run check failed for {tag}")
        auc = float(C.roc_summary(y, d["z"])[2])
        chk["april_auc"][tag] = auc
        if auc < 0.6:
            json.dump(chk, open(os.path.join(a.out, "checks_novelty.json"), "w"), indent=1)
            stop(a.out, f"collapse: {tag} April AUC {auc:.3f} < 0.6")
        S[tag] = d
    chk["h1_all_ok"] = all(v["ok"] for v in chk["h1"].values())
    chk["h1_failed"] = [k for k, v in chk["h1"].items() if not v["ok"]]
    chk["ref_all_ok"] = all(v["ok"] for v in chk["ref_stored"].values())
    # threshold rule = roc_summary's detection at 1% (asserted on the logits of every model) and benign flag rate <= 1%
    for tag in S:
        z = S[tag]["z"]
        for f in ([int(tag.split("_f")[1][0])] if "_f" in tag else [None]):
            sel = (code == f) | (code == 0) if f else np.ones(len(y), bool)
            t = thr(z[sel & (y == 0)], 0.01)
            det = np.mean(z[sel & (y == 1)] > t)
            assert abs(det - C.roc_summary(y[sel], z[sel])[1]) < 1e-12, tag
            assert np.mean(z[y == 0] > t) <= 0.01
    chk["threshold_rule_equals_roc_summary"] = True
    chk["thresholds_on_april_benign_only"] = True
    chk["self_match_exclusion"] = "not needed: R holds January rows only, novelty is computed for April rows only"
    chk["all_ok"] = True
    json.dump(chk, open(os.path.join(a.out, "checks_novelty.json"), "w"), indent=1)
    if not a.fake:
        np.savez_compressed(os.path.join(a.out, "scores_novelty.npz"), **{f"{t}_{k}": S[t][k].astype(np.float32) for t in S for k in ("z", "n0", "n1", "n2")})

    # ------------------------------------------------------------------ point estimates and bootstrap
    targets_ref = {"unseen": unseen & (y == 1), "seen": (~unseen) & (y == 1)}

    def evaluate(idx):
        """[model, target(7 families + unseen + seen), seed, Q] on the reports idx (with repeats)"""
        cs, ys = code[idx], y[idx]
        ben = ys == 0
        out = np.full((2, 9, 3, len(Q)), np.nan)
        for mi, m in enumerate(MODELS):
            for fi, f in enumerate(FAM):
                tgt, oth = cs == f, (ys == 1) & (cs != f)
                for s in SEEDS:
                    sc = {k: v[idx] for k, v in S[f"{m}_f{f}_s{s}"].items()}
                    out[mi, fi, s] = quantities(sc, ben, tgt, oth)
            for ti, t in enumerate(["unseen", "seen"]):
                tgt = targets_ref[t][idx]
                for s in SEEDS:
                    sc = {k: v[idx] for k, v in S[f"ref_{m}_s{s}"].items()}
                    out[mi, 7 + ti, s] = quantities(sc, ben, tgt, None)
        return out

    P = evaluate(np.arange(len(y)))
    pauc = {}
    for mi, m in enumerate(MODELS):
        for f in FAM:
            sel = (code == f) | (code == 0)
            for s in SEEDS:
                for n in NS + ["z"]:
                    pauc[(m, f, s, n)] = float(C.roc_summary(y[sel], S[f"{m}_f{f}_s{s}"][n][sel])[3])
        for t in ("unseen", "seen"):
            sel = targets_ref[t] | (y == 0)
            for s in SEEDS:
                for n in NS + ["z"]:
                    pauc[(m, t, s, n)] = float(C.roc_summary(y[sel], S[f"ref_{m}_s{s}"][n][sel])[3])
    members = {}
    for c in (0, 1):
        idx = np.where(y == c)[0]
        u, inv = np.unique(groups[idx], return_inverse=True)
        members[c] = [idx[inv == k] for k in range(len(u))]
    rng = np.random.default_rng(0)
    B = np.zeros((a.boot, 2, 9, len(Q)))                                    # mean over seeds per draw
    for b in range(a.boot):
        sel_all = np.concatenate([np.concatenate([members[c][i] for i in rng.integers(0, len(members[c]), len(members[c]))]) for c in (0, 1)])
        B[b] = evaluate(sel_all).mean(2)
        if b % 100 == 0:
            print(f"  cluster bootstrap {b}/{a.boot}", flush=True)
    PM = P.mean(2)                                                          # [model, target, Q]

    # ------------------------------------------------------------------ contrasts
    R = {"contrasts": {}, "point": {}, "pauc": {}, "checks": {"h1_all_ok": chk["h1_all_ok"], "h1_failed": chk["h1_failed"], "ref_all_ok": chk["ref_all_ok"]}}

    def contrast(name, pt_seeds, draws):
        """pt_seeds: per-seed point values (3,), draws: (boot,) of the seed-mean contrast"""
        lo, hi = ci(draws)
        est = float(np.mean(pt_seeds))
        rec = {"est": est, "lo": lo, "hi": hi, "resolved": bool(lo > 0 or hi < 0), "seeds_up": int((pt_seeds > 0).sum()), "seeds_down": int((pt_seeds < 0).sum())}
        R["contrasts"][name] = rec
        return rec

    def diff(mi, ti, qa, qb):
        return P[mi, ti, :, QI[qa]] - P[mi, ti, :, QI[qb]], B[:, mi, ti, QI[qa]] - B[:, mi, ti, QI[qb]]

    def diff_mean7(mi, qa, qb):
        return (P[mi, :7, :, QI[qa]] - P[mi, :7, :, QI[qb]]).mean(0), (B[:, mi, :7, QI[qa]] - B[:, mi, :7, QI[qb]]).mean(1)

    for mi, m in enumerate(MODELS):
        for n in NS:
            for fi, f in enumerate(FAM):
                contrast(f"C_comb_minus_alone|{m}|{n}|{FAM[f]}", *diff(mi, fi, f"comb_{n}", "alone1"))
                contrast(f"side_comb_minus_alone|{m}|{n}|{FAM[f]}", *diff(mi, fi, f"oth_comb_{n}", "oth_alone1"))
            contrast(f"C_comb_minus_alone|{m}|{n}|mean7", *diff_mean7(mi, f"comb_{n}", "alone1"))
            contrast(f"side_comb_minus_alone|{m}|{n}|mean7", *diff_mean7(mi, f"oth_comb_{n}", "oth_alone1"))
            for ti, t in enumerate(["unseen", "seen"]):
                contrast(f"ref_comb_minus_alone|{m}|{n}|{t}", *diff(mi, 7 + ti, f"comb_{n}", "alone1"))
        for n in ("n1", "n2"):
            for fi, f in enumerate(FAM):
                contrast(f"C_auc_minus_n0|{m}|{n}|{FAM[f]}", *diff(mi, fi, f"auc_{n}", "auc_n0"))
            contrast(f"C_auc_minus_n0|{m}|{n}|mean7", *diff_mean7(mi, f"auc_{n}", "auc_n0"))
            for ti, t in enumerate(["unseen", "seen"]):
                contrast(f"ref_auc_minus_n0|{m}|{n}|{t}", *diff(mi, 7 + ti, f"auc_{n}", "auc_n0"))
    for n in NS:
        g = lambda mi, fi: (P[mi, fi, :, QI[f"comb_{n}"]] - P[mi, fi, :, QI["alone1"]], B[:, mi, fi, QI[f"comb_{n}"]] - B[:, mi, fi, QI["alone1"]])
        for fi, f in enumerate(FAM):
            (p3, b3), (p1, b1) = g(1, fi), g(0, fi)
            contrast(f"C_m3_minus_m1|{n}|{FAM[f]}", p3 - p1, b3 - b1)
        (p3, b3), (p1, b1) = diff_mean7(1, f"comb_{n}", "alone1"), diff_mean7(0, f"comb_{n}", "alone1")
        contrast(f"C_m3_minus_m1|{n}|mean7", p3 - p1, b3 - b1)
    for mi, m in enumerate(MODELS):
        for ti, t in enumerate(list(FAM.values()) + ["ref_unseen", "ref_seen"]):
            R["point"][f"{m}|{t}"] = {q: {"mean": float(P[mi, ti, :, QI[q]].mean()), "sd": float(P[mi, ti, :, QI[q]].std(ddof=1)), "seeds": P[mi, ti, :, QI[q]].tolist()} for q in Q if not np.isnan(P[mi, ti, 0, QI[q]])}
    R["pauc"] = {f"{m}|{FAM.get(t, t)}|s{s}|{n}": v for (m, t, s, n), v in pauc.items()}
    json.dump(R, open(os.path.join(a.out, "results.json"), "w"), indent=1)

    # ------------------------------------------------------------------ tables
    def cstr(name, d=1):
        c = R["contrasts"][name]
        return (f"{100 * c['est']:+.{d}f} [{100 * c['lo']:+.{d}f}, {100 * c['hi']:+.{d}f}]", f"{c['seeds_up']} up / {c['seeds_down']} down",
                ("**resolved " + ("+" if c["est"] > 0 else "-") + "**") if c["resolved"] else "not resolved")

    def pm(mi, ti, q):
        v = P[mi, ti, :, QI[q]]
        return f"{100 * v.mean():.1f} ± {100 * v.std(ddof=1):.1f}"

    L = ["# Job H: unfamiliar-report alarm, tables (April opening 37; 3 seeds; values in %, mean ± SD over seeds; contrasts in points with the 95% cluster interval)", "",
         "All thresholds are set on the 8,003 April benign reports (as every earlier April table). Alone = logit above its 1% threshold. Combined = logit above its 0.5% threshold OR novelty above its 0.5% threshold.", ""]
    for mi, m in enumerate(MODELS):
        L += [f"## {m.upper()}: detection of the held-out family (main claim C1 = combined N1 minus alone)", "",
              "| held-out family | April reports | alone @1% | combined N1 | C1: N1 minus alone | seeds | | combined N2 | N2 minus alone | seeds | | combined N0 | N0 minus alone | benign flag rate N1 / N2 / N0 |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for fi, f in enumerate(FAM):
            c1, c2, c0 = cstr(f"C_comb_minus_alone|{m}|n1|{FAM[f]}"), cstr(f"C_comb_minus_alone|{m}|n2|{FAM[f]}"), cstr(f"C_comb_minus_alone|{m}|n0|{FAM[f]}")
            L.append(f"| {FAM[f]} | {int((code == f).sum())} | {pm(mi, fi, 'alone1')} | {pm(mi, fi, 'comb_n1')} | {c1[0]} | {c1[1]} | {c1[2]} | {pm(mi, fi, 'comb_n2')} | {c2[0]} | {c2[1]} | {c2[2]} | {pm(mi, fi, 'comb_n0')} | {c0[0]} ({c0[2]}) | "
                     f"{100 * P[mi, fi, :, QI['benrate_n1']].mean():.2f} / {100 * P[mi, fi, :, QI['benrate_n2']].mean():.2f} / {100 * P[mi, fi, :, QI['benrate_n0']].mean():.2f} |")
        c1, c2, c0 = cstr(f"C_comb_minus_alone|{m}|n1|mean7"), cstr(f"C_comb_minus_alone|{m}|n2|mean7"), cstr(f"C_comb_minus_alone|{m}|n0|mean7")
        L += [f"| **mean of 7** | | {100 * P[mi, :7, :, QI['alone1']].mean():.1f} | {100 * P[mi, :7, :, QI['comb_n1']].mean():.1f} | **{c1[0]}** | {c1[1]} | {c1[2]} | {100 * P[mi, :7, :, QI['comb_n2']].mean():.1f} | {c2[0]} | {c2[1]} | {c2[2]} | "
              f"{100 * P[mi, :7, :, QI['comb_n0']].mean():.1f} | {c0[0]} ({c0[2]}) | |", ""]
        L += [f"## {m.upper()}: separation of the held-out family from April benign by the novelty score", "",
              "| held-out family | AUC N0 | AUC N1 | AUC N2 | N1 minus N0 (AUC points) | | N2 minus N0 | | pAUC@1e-2 N0 / N1 / N2 (logit) | novelty flag rate @1% N0 / N1 / N2 |", "|---|---|---|---|---|---|---|---|---|---|"]
        for fi, f in enumerate(FAM):
            a1, a2 = cstr(f"C_auc_minus_n0|{m}|n1|{FAM[f]}"), cstr(f"C_auc_minus_n0|{m}|n2|{FAM[f]}")
            pa = " / ".join(f"{np.mean([pauc[(m, f, s, n)] for s in SEEDS]):.3f}" for n in NS) + f" ({np.mean([pauc[(m, f, s, 'z')] for s in SEEDS]):.3f})"
            fl = " / ".join(f"{100 * P[mi, fi, :, QI[f'flag1_{n}']].mean():.1f}" for n in NS)
            L.append(f"| {FAM[f]} | {P[mi, fi, :, QI['auc_n0']].mean():.3f} | {P[mi, fi, :, QI['auc_n1']].mean():.3f} | {P[mi, fi, :, QI['auc_n2']].mean():.3f} | {a1[0]} {a1[1]} | {a1[2]} | {a2[0]} {a2[1]} | {a2[2]} | {pa} | {fl} |")
        a1, a2 = cstr(f"C_auc_minus_n0|{m}|n1|mean7"), cstr(f"C_auc_minus_n0|{m}|n2|mean7")
        L += [f"| **mean of 7** | {P[mi, :7, :, QI['auc_n0']].mean():.3f} | {P[mi, :7, :, QI['auc_n1']].mean():.3f} | {P[mi, :7, :, QI['auc_n2']].mean():.3f} | {a1[0]} {a1[1]} | {a1[2]} | {a2[0]} {a2[1]} | {a2[2]} | | |", ""]
        L += [f"## {m.upper()}: side effect on the OTHER (seen) families' April malware", "", "| held-out family | alone @1% | combined N1 | N1 minus alone | | combined N2 | N2 minus alone | |", "|---|---|---|---|---|---|---|---|"]
        for fi, f in enumerate(FAM):
            s1, s2 = cstr(f"side_comb_minus_alone|{m}|n1|{FAM[f]}"), cstr(f"side_comb_minus_alone|{m}|n2|{FAM[f]}")
            L.append(f"| {FAM[f]} | {pm(mi, fi, 'oth_alone1')} | {pm(mi, fi, 'oth_comb_n1')} | {s1[0]} {s1[1]} | {s1[2]} | {pm(mi, fi, 'oth_comb_n2')} | {s2[0]} {s2[1]} | {s2[2]} |")
        s1, s2 = cstr(f"side_comb_minus_alone|{m}|n1|mean7"), cstr(f"side_comb_minus_alone|{m}|n2|mean7")
        L += [f"| **mean of 7** | | | {s1[0]} {s1[1]} | {s1[2]} | | {s2[0]} {s2[1]} | {s2[2]} |", ""]
    L += ["## M3 minus M1 on the gain of the combined alarm (C4)", "", "| held-out family | N1: M3 minus M1 | | N2: M3 minus M1 | |", "|---|---|---|---|---|"]
    for f in list(FAM.values()) + ["mean7"]:
        c1, c2 = cstr(f"C_m3_minus_m1|n1|{f}"), cstr(f"C_m3_minus_m1|n2|{f}")
        L.append(f"| {f if f != 'mean7' else '**mean of 7**'} | {c1[0]} {c1[1]} | {c1[2]} | {c2[0]} {c2[1]} | {c2[2]} |")
    L += ["", "## Final models (all of January, seeds 0-2): April-unseen vs April-seen malware (hash_apis in the January set or not)", "",
          f"April malware: unseen {int(targets_ref['unseen'].sum())}, seen {int(targets_ref['seen'].sum())}; thresholds on all April benign.", "",
          "| model | malware | alone @1% | combined N1 | N1 minus alone | | combined N2 | N2 minus alone | | AUC N0 / N1 / N2 | benign flag rate N1 / N2 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for mi, m in enumerate(MODELS):
        for ti, t in enumerate(["unseen", "seen"]):
            c1, c2 = cstr(f"ref_comb_minus_alone|{m}|n1|{t}"), cstr(f"ref_comb_minus_alone|{m}|n2|{t}")
            au = " / ".join(f"{P[mi, 7 + ti, :, QI[f'auc_{n}']].mean():.3f}" for n in NS)
            L.append(f"| {m.upper()} | {t} | {pm(mi, 7 + ti, 'alone1')} | {pm(mi, 7 + ti, 'comb_n1')} | {c1[0]} {c1[1]} | {c1[2]} | {pm(mi, 7 + ti, 'comb_n2')} | {c2[0]} {c2[1]} | {c2[2]} | {au} | "
                     f"{100 * P[mi, 7 + ti, :, QI['benrate_n1']].mean():.2f} / {100 * P[mi, 7 + ti, :, QI['benrate_n2']].mean():.2f} |")
    L += ["", f"Checks: H1 all within 1e-4: {chk['h1_all_ok']} (failed: {chk['h1_failed'] or 'none'}); reference logits = stored: {chk['ref_all_ok']}; lowest April AUC of any model {min(chk['april_auc'].values()):.3f}."]
    open(os.path.join(a.out, "novelty_tables.md"), "w").write("\n".join(L) + "\n")

    # ------------------------------------------------------------------ figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    xs = np.arange(7)
    for mi, (m, ax) in enumerate(zip(MODELS, axes)):
        for k, (q, lab, col) in enumerate([("alone1", "malware score alone (1% FPR)", "#7f7f7f"), ("comb_n1", "combined, N1 kNN (0.5% + 0.5%)", "#1f77b4"), ("comb_n2", "combined, N2 Mahalanobis (0.5% + 0.5%)", "#ff7f0e")]):
            v = P[mi, :7, :, QI[q]] * 100
            ax.bar(xs + (k - 1) * 0.27, v.mean(1), 0.27, yerr=v.std(1, ddof=1), label=lab, color=col, capsize=2)
        ax.set_xticks(xs)
        ax.set_xticklabels(list(FAM.values()), rotation=30)
        ax.set_title(f"{m.upper()}: detection of the never-seen family (April)")
        ax.grid(axis="y", alpha=0.3)
    axes[0].set_ylabel("detection of held-out family (%)")
    axes[0].legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(a.out, "fig_detection.png"), dpi=150)
    print("done:", os.path.join(a.out, "novelty_tables.md"))


if __name__ == "__main__":
    main()
