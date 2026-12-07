"""
JOB E (results/dilution/NOTES.md sections 4, 6, 7): tables, cluster-bootstrap contrasts, verdict and checks from the stored SCORES of baseline/dil_score.py and baseline/dil_wb.py (CPU, no model, no edited report).   (OURS)

    python -m baseline.dil_eval --scores <dir with scores_r1d.npz scores_r1.npz scores_m3.npz scores_m4.npz and wb_*_seed*.npz> --meta results/dilution/sets_meta.npz --out results/dilution [--boot 1000]

Detection = share of April malware above the model-seed's clean 1% threshold (unedited April benign logit at rank floor(0.01 n), strictly above, fixed); padded-benign FPR = share of April benign above it after the same edit.
Bootstrap: cells (hash_apis group, class), resampled with replacement within class, numpy seed 0, ONE resample shared by every model, seed and set (as baseline/followups_ci.py); the threshold of every model and seed is
recomputed on every resample from the resampled unedited benign scores; value = mean over seeds; interval = 2.5 / 97.5 percentiles; the point values are asserted equal to the full-set values.
"""
import argparse
import glob
import json
import os

import numpy as np

FAMS = ["r1d", "r1", "m3", "m4"]
DISP = {"r1d": "R1-d", "r1": "R1-b", "m3": "M3", "m4": "M4"}
PAIRS = [("r1d", "r1"), ("r1d", "m3"), ("r1d", "m4")]
MARGIN, WB_MARGIN = 5.0, 10.0


def thr_of(z0, idx_b, fpr=0.01):
    zb = np.sort(z0[idx_b])[::-1]
    k = int(np.floor(fpr * len(zb)))
    return zb[k] if k < len(zb) else -np.inf


def det_fpr(Z, y, idx):
    """Z [seeds, sets, n] -> detection [sets], fpr [sets] (mean over seeds) on the report indices idx (with repeats)"""
    idx_m, idx_b = idx[y[idx] == 1], idx[y[idx] == 0]
    det = np.zeros(Z.shape[1])
    fpr = np.zeros(Z.shape[1])
    for s in range(Z.shape[0]):
        t = thr_of(Z[s, 0], idx_b)
        det += (Z[s][:, idx_m] > t).mean(1)
        fpr += (Z[s][:, idx_b] > t).mean(1)
    return det / Z.shape[0], fpr / Z.shape[0]


def per_seed(Z, y):
    idx = np.arange(Z.shape[2])
    out_d, out_f = [], []
    for s in range(Z.shape[0]):
        t = thr_of(Z[s, 0], idx[y == 0])
        out_d.append((Z[s][:, y == 1] > t).mean(1))
        out_f.append((Z[s][:, y == 0] > t).mean(1))
    return np.array(out_d), np.array(out_f)                     # [seeds, sets]


def load(scores_dir):
    Z, extra = {}, {}
    for f in FAMS:
        p = os.path.join(scores_dir, f"scores_{f}.npz")
        if not os.path.exists(p):
            continue
        d = np.load(p)
        seeds = sorted(int(k[4:]) for k in d.files if k.startswith("seed") and k[4:].isdigit())
        Z[f] = np.stack([d[f"seed{s}"] for s in seeds]).astype(np.float64)
        extra[f] = {"names": [str(x) for x in d["names"]], "tot": d["tot"], "seeds": seeds}
        if "nwin" in d.files:
            extra[f]["nwin"] = d["nwin"]
        mx = [k for k in d.files if k.startswith("seedmax")]
        if mx:
            extra[f]["max"] = np.stack([d[f"seedmax{s}"] for s in seeds]).astype(np.float64)
    return Z, extra


def fmt_ci(pt, lo, hi, d=1):
    return f"{pt:+.{d}f} [{lo:+.{d}f}, {hi:+.{d}f}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    from baseline.twolevel_eval import april_meta
    ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    y = np.load(os.path.join(ROOT, "results", "logits", "labels.npz"))["y_test"].astype(int)
    _, _, groups = april_meta()
    Z, extra = load(a.scores)
    fams = [f for f in FAMS if f in Z]
    names = extra[fams[0]]["names"]
    S, n = len(names), len(y)
    meta = np.load(a.meta)
    assert [str(x) for x in meta["names"]] == names and len(y) == Z[fams[0]].shape[2]
    res = {"names": names, "n_malware": int((y == 1).sum()), "n_benign": int((y == 0).sum()), "seeds": {f: extra[f]["seeds"] for f in fams}}
    chk = {}
    # ---- checks
    for f in fams:
        assert (extra[f]["tot"] == meta["tot"]).all(), f"{f}: token totals differ from sets_meta (original + added tokens)"
        if "nwin" in extra[f]:
            nw_exp = np.clip(-(-extra[f]["tot"] // 512), 1, 64)
            assert (extra[f]["nwin"] == nw_exp).all(), f"{f}: number of windows != min(64, ceil(total / 512))"
            assert extra[f]["nwin"].max() <= 64
    chk["token_totals_equal_sets_meta"] = True
    chk["windows_equal_min64_ceil_total_over_512_and_at_most_64"] = bool("r1d" in extra and "nwin" in extra["r1d"])
    if "m3" in Z:
        same = ~meta["first512_changed"]                                    # [sets, n]
        diff = np.abs(Z["m3"] - Z["m3"][:, :1, :])                          # [seeds, sets, n]
        chk["m3_identical_where_first_512_tokens_unchanged"] = bool((diff[:, same] == 0).all()) if same.any() else True
        chk["m3_share_of_reports_with_changed_first_window_by_set"] = {nm: float(meta["first512_changed"][j].mean()) for j, nm in enumerate(names)}
        chk["m3_max_abs_change_where_first_window_unchanged"] = float(diff[:, same].max()) if same.any() else 0.0
    for f in fams:
        d_, _ = per_seed(Z[f], y)
        from sklearn.metrics import roc_auc_score
        chk[f"{f}_unedited_auc_min"] = float(min(roc_auc_score(y, Z[f][s, 0]) for s in range(Z[f].shape[0])))
    # ---- point values
    point = {f: per_seed(Z[f], y) for f in fams}                            # det, fpr [seeds, sets]
    full_idx = np.arange(n)
    for f in fams:
        d, fp = det_fpr(Z[f], y, full_idx)
        assert np.allclose(d, point[f][0].mean(0)) and np.allclose(fp, point[f][1].mean(0))
    # ---- bootstrap
    members = {}
    for c in (0, 1):
        idx = np.where(y == c)[0]
        u, inv = np.unique(groups[idx], return_inverse=True)
        members[c] = [idx[inv == k] for k in range(len(u))]
    rng = np.random.default_rng(0)
    D = np.zeros((a.boot, len(fams), S))
    F = np.zeros((a.boot, len(fams), S))
    for b in range(a.boot):
        sel = np.concatenate([np.concatenate([members[c][i] for i in rng.integers(0, len(members[c]), len(members[c]))]) for c in (0, 1)])
        for k, f in enumerate(fams):
            D[b, k], F[b, k] = det_fpr(Z[f], y, sel)
        if b % 100 == 0:
            print(f"bootstrap {b}/{a.boot}", flush=True)
    fi = {f: k for k, f in enumerate(fams)}
    res["bootstrap"] = {"resamples": a.boot, "seed": 0, "groups": int(len(set(groups)))}
    pct = lambda x: np.percentile(x, [2.5, 97.5], axis=0)
    # per model cells
    cells = {}
    for f in fams:
        d_ci, f_ci = pct(D[:, fi[f]]) * 100, pct(F[:, fi[f]]) * 100
        cells[f] = {"detection_mean": (point[f][0].mean(0) * 100).tolist(), "detection_sd": (point[f][0].std(0, ddof=1) * 100).tolist(), "detection_ci": d_ci.tolist(),
                    "fpr_mean": (point[f][1].mean(0) * 100).tolist(), "fpr_sd": (point[f][1].std(0, ddof=1) * 100).tolist(), "fpr_ci": f_ci.tolist(),
                    "fall_from_unedited": ((point[f][0].mean(0) - point[f][0].mean(0)[0]) * 100).tolist(),
                    "fall_ci": (pct(D[:, fi[f]] - D[:, fi[f], :1]) * 100).tolist()}
        mal, ben = y == 1, y == 0
        dz = Z[f] - Z[f][:, :1, :]
        cells[f]["dlogit_malware"] = dz[:, :, mal].mean(2).mean(0).tolist()
        cells[f]["dlogit_benign"] = dz[:, :, ben].mean(2).mean(0).tolist()
    res["cells"] = cells
    # ---- contrasts
    contr = {}
    for p, q in PAIRS:
        if p not in fi or q not in fi:
            continue
        dd = (D[:, fi[p]] - D[:, fi[q]]) * 100
        ff = (F[:, fi[p]] - F[:, fi[q]]) * 100
        pt_d = (point[p][0].mean(0) - point[q][0].mean(0)) * 100
        pt_f = (point[p][1].mean(0) - point[q][1].mean(0)) * 100
        up = ((point[p][0] - point[q][0]) > 0).sum(0)
        dn = ((point[p][0] - point[q][0]) < 0).sum(0)
        contr[f"{p}-{q}"] = {"detection": pt_d.tolist(), "detection_ci": pct(dd).tolist(), "fpr": pt_f.tolist(), "fpr_ci": pct(ff).tolist(), "seeds_up": up.tolist(), "seeds_down": dn.tolist()}
    res["contrasts"] = contr
    # ---- R1-d decomposition
    if "r1d" in Z and "nwin" in extra["r1d"]:
        nwv = extra["r1d"]["nwin"].astype(np.float64)
        C = -np.log(nwv / nwv[:1, :])                                       # window-count term [sets, n]
        dz = Z["r1d"] - Z["r1d"][:, :1, :]
        dec = {}
        for cls, mk in (("malware", y == 1), ("benign", y == 0)):
            tot_ = dz[:, :, mk].mean(2).mean(0)
            cnt = C[:, mk].mean(1)
            share = [float(cnt[j] / tot_[j]) if abs(tot_[j]) > 0.05 else None for j in range(S)]
            dec[cls] = {"mean_change": tot_.tolist(), "count_term": cnt.tolist(), "content_term": (tot_ - cnt).tolist(), "share_count_term": share}
            if "max" in extra["r1d"]:
                dec[cls]["max_window_change"] = (extra["r1d"]["max"] - extra["r1d"]["max"][:, :1, :])[:, :, mk].mean(2).mean(0).tolist()
        dec["mean_windows_edited_malware"] = nwv[:, y == 1].mean(1).tolist()
        res["r1d_decomposition"] = dec
    # ---- verdict, part 1 (sets 1 to 3)
    verdict = {"rule_margin_points": MARGIN, "sets": {}}
    breaks = []
    if "r1d-r1" in contr:
        c = contr["r1d-r1"]
        for j, nm in enumerate(names):
            if nm == "unedited":
                continue
            lo, hi = c["detection_ci"][0][j], c["detection_ci"][1][j]
            ok = not (hi < -MARGIN)
            verdict["sets"][nm] = {"diff": c["detection"][j], "ci": [lo, hi], "ok": bool(ok)}
            if not ok:
                breaks.append((nm, c["detection"][j], lo, hi))
    verdict["sets_ok_all"] = len(breaks) == 0
    verdict["breaking_sets"] = breaks
    # ---- white-box greedy (set 4)
    wb = {}
    for f in ("r1d", "r1"):
        fs = sorted(glob.glob(os.path.join(a.scores, f"wb_{f}_seed*.npz")))
        if fs:
            wb[f] = [np.load(p) for p in fs]
    if "r1d" in wb and "r1" in wb:
        ns = min(len(wb["r1d"]), len(wb["r1"]))
        gres = {}
        steps = wb["r1d"][0]["best"].shape[0]
        for f in ("r1d", "r1"):
            fl = np.array([(w["best"] > float(w["t1"])).mean(1) * 100 for w in wb[f][:ns]])       # [seeds, steps + 1]
            gres[f] = {"flagged_mean": fl.mean(0).tolist(), "flagged_sd": fl.std(0, ddof=1).tolist() if ns > 1 else [0.0] * steps, "flagged_per_seed": fl.tolist(),
                       "active": np.array([w["active"] for w in wb[f][:ns]]).tolist(), "capped": [int(w["capped"].sum()) for w in wb[f][:ns]],
                       "nwin_final_mean": [float(w["nwin"].mean()) for w in wb[f][:ns]], "n_picked_mean": [float(w["n_picked"].mean()) for w in wb[f][:ns]],
                       "ben_fpr": {k: [float((w[f"ben_k{k}"] > float(w["t1"])).mean() * 100) for w in wb[f][:ns]] for k in (8, 16, 32)},
                       "unedited_flagged_share": float(fl[:, 0].mean()), "exactness_max_diff": [float(w["exactness_max_diff"]) for w in wb[f][:ns]], "unedited_check_max_diff": [float(w["unedited_check_max_diff"]) for w in wb[f][:ns]]}
        final = {f: float(np.mean([fl[-1] for fl in gres[f]["flagged_per_seed"]])) for f in ("r1d", "r1")}
        # cluster interval (descriptive): the same resamples, the 500 attacked reports weighted by their multiplicity
        rng = np.random.default_rng(0)
        draws = []
        for b in range(a.boot):
            sel = np.concatenate([np.concatenate([members[c][i] for i in rng.integers(0, len(members[c]), len(members[c]))]) for c in (0, 1)])
            cnt = np.bincount(sel, minlength=n).astype(np.float64)
            v = {}
            for f in ("r1d", "r1"):
                acc = 0.0
                for w in wb[f][:ns]:
                    cm = cnt[w["sel"]]
                    acc += (((w["best"][-1] > float(w["t1"])) * cm).sum() / cm.sum()) * 100 if cm.sum() > 0 else np.nan
                v[f] = acc / ns
            draws.append(v["r1d"] - v["r1"])
        gres["diff_final"] = final["r1d"] - final["r1"]
        gres["diff_final_ci"] = np.nanpercentile(draws, [2.5, 97.5]).tolist()
        gres["seeds_used"] = ns
        gres["rule_margin_points"] = WB_MARGIN
        gres["ok"] = bool(final["r1d"] >= final["r1"] - WB_MARGIN)
        res["greedy"] = gres
        verdict["greedy_ok"] = gres["ok"]
    verdict["dilution_safe"] = bool(verdict["sets_ok_all"] and verdict.get("greedy_ok", False))
    res["verdict"] = verdict
    res["checks"] = chk
    os.makedirs(a.out, exist_ok=True)
    json.dump(res, open(os.path.join(a.out, "results.json"), "w"), indent=1)
    json.dump(chk, open(os.path.join(a.out, "checks_eval.json"), "w"), indent=1)
    write_md(a.out, res, fams, names)


def write_md(out, res, fams, names):
    cells, contr = res["cells"], res["contrasts"]
    S = len(names)
    L = ["# Attacks: detection at the clean 1% threshold, padded-benign false-alarm rate, logit change (April, 10 seeds)", "",
         "Detection = % of the 9,399 April malware reports above the model-seed's clean 1% threshold (fixed, from the unedited April benign scores); padded-benign FPR = % of the 8,003 April benign reports above it after the same edit. Mean ± SD over the 10 seeds. Details of the edits: `sets.md`.", "",
         "## Detection (%)", "", "| set | " + " | ".join(DISP[f] for f in fams) + " |", "|---|" + "---|" * len(fams)]
    for j, nm in enumerate(names):
        L.append(f"| {nm} | " + " | ".join(f"{cells[f]['detection_mean'][j]:.1f} ± {cells[f]['detection_sd'][j]:.1f}" for f in fams) + " |")
    L += ["", "## How far each model falls from its own unedited detection (points; cluster 95% interval of the seed mean)", "", "| set | " + " | ".join(DISP[f] for f in fams) + " |", "|---|" + "---|" * len(fams)]
    for j, nm in enumerate(names):
        if j == 0:
            continue
        L.append(f"| {nm} | " + " | ".join(fmt_ci(cells[f]["fall_from_unedited"][j], cells[f]["fall_ci"][0][j], cells[f]["fall_ci"][1][j]) for f in fams) + " |")
    L += ["", "## Padded-benign false-alarm rate (%)", "", "| set | " + " | ".join(DISP[f] for f in fams) + " |", "|---|" + "---|" * len(fams)]
    for j, nm in enumerate(names):
        L.append(f"| {nm} | " + " | ".join(f"{cells[f]['fpr_mean'][j]:.2f} ± {cells[f]['fpr_sd'][j]:.2f}" for f in fams) + " |")
    L += ["", "## Mean change of the report logit (edited minus unedited; malware / benign; mean over seeds)", "", "| set | " + " | ".join(DISP[f] for f in fams) + " |", "|---|" + "---|" * len(fams)]
    for j, nm in enumerate(names):
        if j == 0:
            continue
        L.append(f"| {nm} | " + " | ".join(f"{cells[f]['dlogit_malware'][j]:+.2f} / {cells[f]['dlogit_benign'][j]:+.2f}" for f in fams) + " |")
    if "r1d_decomposition" in res:
        dec = res["r1d_decomposition"]
        L += ["", "## R1-d: how much of the logit change is the window count and how much is content", "",
              "Window-count term = -log(windows after / windows before); content term = change of log(sum of exp(window logits)); mean over reports of the class and over seeds. Share = count term / total change (blank when the total is within 0.05 of 0). 'max window' = change of the highest window logit.", "",
              "| set | windows after (malware mean) | malware: total change | count term | content term | share count | change of max window | benign: total change | count term | content term | share count |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for j, nm in enumerate(names):
            if j == 0:
                continue
            m_, b_ = dec["malware"], dec["benign"]
            sh = lambda x: "" if x is None else f"{100 * x:.0f}%"
            L.append(f"| {nm} | {dec['mean_windows_edited_malware'][j]:.1f} | {m_['mean_change'][j]:+.2f} | {m_['count_term'][j]:+.2f} | {m_['content_term'][j]:+.2f} | {sh(m_['share_count_term'][j])} | {m_.get('max_window_change', [float('nan')] * S)[j]:+.2f} | "
                     f"{b_['mean_change'][j]:+.2f} | {b_['count_term'][j]:+.2f} | {b_['content_term'][j]:+.2f} | {sh(b_['share_count_term'][j])} |")
    open(os.path.join(out, "attacks.md"), "w").write("\n".join(L) + "\n")
    # contrasts
    L = ["# Cluster-bootstrap contrasts (points; detection and padded-benign FPR; mean over 10 seeds; cells = (hash_apis group, class), 1,000 resamples, numpy seed 0, thresholds recomputed on every resample)", ""]
    for key, c in contr.items():
        p, q = key.split("-")
        L += [f"## {DISP[p]} minus {DISP[q]}", "", "| set | detection difference [95% interval] | seeds up / down | padded-benign FPR difference [95% interval] |", "|---|---|---|---|"]
        for j, nm in enumerate(names):
            L.append(f"| {nm} | {fmt_ci(c['detection'][j], c['detection_ci'][0][j], c['detection_ci'][1][j])} | {c['seeds_up'][j]} / {c['seeds_down'][j]} | {fmt_ci(c['fpr'][j], c['fpr_ci'][0][j], c['fpr_ci'][1][j], 2)} |")
        L.append("")
    v = res["verdict"]
    L += ["## Verdict rule (NOTES.md section 7)", "", f"Part 1: in every edit set 1 to 3, the interval of R1-d minus R1-b detection must not lie entirely below -{MARGIN:.0f} points. Sets that break it: " + ("none" if not v["breaking_sets"] else "; ".join(f"{nm} {d:+.1f} [{lo:+.1f}, {hi:+.1f}]" for nm, d, lo, hi in v["breaking_sets"])) + ".", ""]
    if "greedy" in res:
        g = res["greedy"]
        L += [f"Part 2: set 4 after {len(g['r1d']['flagged_mean']) - 1} steps: R1-d {g['r1d']['flagged_mean'][-1]:.1f}% still flagged, R1-b {g['r1']['flagged_mean'][-1]:.1f}% (R1-d minus R1-b {g['diff_final']:+.1f} points, cluster interval [{g['diff_final_ci'][0]:+.1f}, {g['diff_final_ci'][1]:+.1f}], {g['seeds_used']} seeds; descriptive); rule: R1-d >= R1-b - {WB_MARGIN:.0f} points: {'met' if g['ok'] else 'NOT met'}.", ""]
    L += [f"**Verdict: R1-d is {'dilution-safe' if v['dilution_safe'] else 'NOT dilution-safe'} by the pre-registered rule.**", ""]
    open(os.path.join(out, "contrasts.md"), "w").write("\n".join(L) + "\n")
    if "greedy" in res:
        g = res["greedy"]
        steps = len(g["r1d"]["flagged_mean"]) - 1
        L = ["# Window-level greedy (set 4): share of the 500 attacked April malware reports still flagged at the clean 1% threshold", "",
             "Each step appends, after the last call, the one of 200 candidate benign windows (a run of benign calls of at least 512 tokens) that lowers the model's report logit most; white-box, 3 seeds of each model; running minimum of the logit (as in the earlier greedy attacks); a report stops when it is below the threshold or has reached the 64-window cap.", "",
             "| step | R1-d flagged (% ± SD over seeds) | R1-b flagged (% ± SD) | R1-d active reports (mean) | R1-b active reports (mean) |", "|---|---|---|---|---|"]
        for k in sorted(set([0, 1, 2, 3, 4, 6, 8, 12, 16, 20, 24, 28, steps])):
            if k > steps:
                continue
            L.append(f"| {k} | {g['r1d']['flagged_mean'][k]:.1f} ± {g['r1d']['flagged_sd'][k]:.1f} | {g['r1']['flagged_mean'][k]:.1f} ± {g['r1']['flagged_sd'][k]:.1f} | {np.mean([a_[k] for a_ in g['r1d']['active']]):.0f} | {np.mean([a_[k] for a_ in g['r1']['active']]):.0f} |")
        L += ["", f"After {steps} steps: R1-d minus R1-b = {g['diff_final']:+.1f} points (cluster interval [{g['diff_final_ci'][0]:+.1f}, {g['diff_final_ci'][1]:+.1f}], descriptive, {g['seeds_used']} seeds). Rule (R1-d at least R1-b - {WB_MARGIN:.0f} points): {'met' if g['ok'] else 'NOT met'}.", "",
              "| | R1-d | R1-b |", "|---|---|---|",
              f"| unedited: flagged of the 500 (%) | {g['r1d']['unedited_flagged_share']:.1f} | {g['r1']['unedited_flagged_share']:.1f} |",
              f"| windows of the attacked reports at the end (mean over reports; per seed) | {', '.join(f'{x:.1f}' for x in g['r1d']['nwin_final_mean'])} | {', '.join(f'{x:.1f}' for x in g['r1']['nwin_final_mean'])} |",
              f"| blocks appended per report (mean; per seed) | {', '.join(f'{x:.1f}' for x in g['r1d']['n_picked_mean'])} | {', '.join(f'{x:.1f}' for x in g['r1']['n_picked_mean'])} |",
              f"| reports stopped at the 64-window cap (per seed) | {g['r1d']['capped']} | {g['r1']['capped']} |"]
        for k in (8, 16, 32):
            L.append(f"| padded-benign FPR after {k} blocks (%; per seed) | {', '.join(f'{x:.2f}' for x in g['r1d']['ben_fpr'][k] if True)} | {', '.join(f'{x:.2f}' for x in g['r1']['ben_fpr'][k])} |")
        L += ["", f"Checks: unedited scores = stored April logits (max difference over the seeds: R1-d {max(g['r1d']['unedited_check_max_diff']):.1e}, R1-b {max(g['r1']['unedited_check_max_diff']):.1e}); incremental greedy score = full scoring of the edited report (max difference R1-d {max(g['r1d']['exactness_max_diff']):.1e}, R1-b {max(g['r1']['exactness_max_diff']):.1e})."]
        open(os.path.join(out, "greedy.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
