"""
M3-T: descriptive statistics of the representations (results/timeline_model/representation.md; January rows only).   (OURS)

    python -m baseline.tm_stats --jan <dir with store_t1_train.npz, store_t2_train.npz> --r0 <dir with all.npz of gs-fix-inputs> --raw <raw trainset dir> --tokenizer <bpe50k_fix> --out results/timeline_model
"""
import argparse
import json
import os

import numpy as np

from baseline import callstore as CS, tm_build as B


def stats(store, n):
    ro, off = store.rep_seg, store.seg_off
    head = np.array([int(off[ro[r] + 1] - off[ro[r]]) for r in range(n)])
    calls_len = np.concatenate([np.diff(off[ro[r] + 1:ro[r + 1] - 1 + 1]) for r in range(n)])
    inside = np.zeros(n, dtype=np.int64)
    for r in range(n):
        L = np.diff(off[ro[r] + 1:ro[r + 1]])                          # lengths of calls + tail
        cum = head[r] + np.cumsum(L[:-1])
        inside[r] = int((cum <= 512).sum())
    return head, calls_len, inside


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jan", required=True)
    ap.add_argument("--r0", required=True)
    ap.add_argument("--raw", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--nebula", default=os.environ.get("NEBULA_ROOT", "/tmp/nebula_local"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    n = 75298
    S = {"R0": CS.CallStore.load(os.path.join(a.r0, "all.npz")), "T1": CS.CallStore.load(os.path.join(a.jan, "store_t1_train.npz")), "T2": CS.CallStore.load(os.path.join(a.jan, "store_t2_train.npz"))}
    R, ins = {}, {}
    for k, st in S.items():
        head, cl, inside = stats(st, n)
        R[k] = {"median_tokens_per_call": float(np.median(cl)), "mean_tokens_per_call": float(cl.mean()), "calls_total": int(len(cl)), "head_tokens_median": float(np.median(head)), "head_tokens_mean": float(head.mean()),
                "head_share_of_window_mean": float(np.minimum(head / 512, 1).mean()), "head_share_of_window_median": float(np.median(np.minimum(head / 512, 1))), "reports_head_ge_512": float((head >= 512).mean()),
                "median_calls_in_window": float(np.median(inside)), "mean_calls_in_window": float(inside.mean())}
        ins[k] = inside
        R[k]["head"] = head
    for k in ("T1", "T2"):
        R[k]["share_reports_with_fewer_calls_in_window_than_R0"] = float((ins[k] < ins["R0"]).mean())
        R[k]["share_reports_with_more_calls_in_window_than_R0"] = float((ins[k] > ins["R0"]).mean())
    x0 = np.load(os.path.join(a.r0, "variants", "bpe50k_fix", "x_train.npy"))
    for k in ("T1", "T2"):
        xk = np.load(os.path.join(a.jan, f"x_{k.lower()}_train.npy"))
        R[k]["share_reports_first512_differs_from_R0"] = float((xk != x0).any(axis=1).mean())
    R["T2"]["share_reports_first512_differs_from_T1"] = float((np.load(os.path.join(a.jan, "x_t2_train.npy")) != np.load(os.path.join(a.jan, "x_t1_train.npy"))).any(axis=1).mean())
    d2 = R["T2"]["head"] - R["T1"]["head"]
    R["T2"]["reports_with_block"] = float((d2 > 0).mean())
    R["T2"]["block_tokens_median_when_present"] = float(np.median(d2[d2 > 0])) if (d2 > 0).any() else 0.0
    R["T2"]["head_share_mean_when_block_present"] = float(np.minimum(R["T2"]["head"][d2 > 0] / 512, 1).mean())
    for k in R:
        R[k].pop("head")
    json.dump(R, open(os.path.join(a.out, "representation_stats.json"), "w"), indent=1)
    # examples (single report, truncated)
    B._init(a.nebula, a.tokenizer)
    paths, classes, fams, _ = B.load_index(a.raw, "train")
    ex = {}
    for r in range(n):
        eps = B._loads()(open(paths[r], "rb").read())
        eps = eps["entry_points"] if isinstance(eps, dict) and "entry_points" in eps else eps
        reps, n_att = B.build_reports(eps, want=("t1", "t2"))
        if "call" not in ex:
            for c in reps["t1"]["apis"]:
                if "evt" in c and c["evt"].get("event") == "write" and "createfile" not in c["api_name"].lower():
                    ex["call"] = (r, c)
                    break
        if "reg" not in ex:
            for c in reps["t1"]["apis"]:
                if "evt" in c and c["evt"].get("event") == "open_key":
                    ex["reg"] = (r, c)
                    break
        if "block" not in ex and all(k in reps["t2"] for k in ("dropped_files", "process_events", "file_data")):
            ex["block"] = (r, {k: reps["t2"][k] for k in ("dropped_files", "process_events", "file_data")})
        if len(ex) == 3:
            break
    L = ["# Representations R0, T1, T2 (January, all 75,298 reports; `baseline/tm_build.py`, `baseline/tm_stats.py`)", "",
         "R0 = the Nebula-filtered report. T1 = events attached to their calls (key `evt`, Job C's matching), unmatched events stay in the front blocks. T2 = T1 + `dropped_files`, `process_events`, `file_data` (first 8 items each) before `apis`. Format in `NOTES.md` section 2. Tokenizer bpe50k_fix, unchanged.", "",
         "| | R0 | T1 | T2 |", "|---|---|---|---|"]
    f = lambda key, fmt: " | ".join(fmt.format(R[k][key]) for k in ("R0", "T1", "T2"))
    L += [f"| median tokens per call | {f('median_tokens_per_call', '{:.0f}')} |", f"| mean tokens per call | {f('mean_tokens_per_call', '{:.1f}')} |", f"| calls in total | {f('calls_total', '{:,}')} |",
          f"| tokens in front of the first call: median | {f('head_tokens_median', '{:.0f}')} |", f"| tokens in front of the first call: mean | {f('head_tokens_mean', '{:.1f}')} |",
          f"| share of the 512-token window taken by that part: mean | {' | '.join('{:.1%}'.format(R[k]['head_share_of_window_mean']) for k in ('R0', 'T1', 'T2'))} |",
          f"| share of the window: median | {' | '.join('{:.1%}'.format(R[k]['head_share_of_window_median']) for k in ('R0', 'T1', 'T2'))} |",
          f"| reports whose front part alone fills the window (>= 512 tokens) | {' | '.join('{:.2%}'.format(R[k]['reports_head_ge_512']) for k in ('R0', 'T1', 'T2'))} |",
          f"| calls completely inside the 512-token window: median | {f('median_calls_in_window', '{:.0f}')} |", f"| calls completely inside the window: mean | {f('mean_calls_in_window', '{:.1f}')} |", "",
          f"Reports with fewer calls inside the window than in R0: T1 {R['T1']['share_reports_with_fewer_calls_in_window_than_R0']:.1%}, T2 {R['T2']['share_reports_with_fewer_calls_in_window_than_R0']:.1%} (more calls: T1 {R['T1']['share_reports_with_more_calls_in_window_than_R0']:.1%}, T2 {R['T2']['share_reports_with_more_calls_in_window_than_R0']:.1%}; T1 moves events out of the front blocks, so a report with many events can gain room). "
          f"**Share of reports whose first 512 tokens (the model input) differ from R0: T1 {R['T1']['share_reports_first512_differs_from_R0']:.1%}, T2 {R['T2']['share_reports_first512_differs_from_R0']:.1%}** (T2 against T1: {R['T2']['share_reports_first512_differs_from_T1']:.1%}); every other report has an input identical to R0's. "
          f"T2 block: present in {R['T2']['reports_with_block']:.1%} of the reports, median {R['T2']['block_tokens_median_when_present']:.0f} tokens when present; where present it takes {R['T2']['head_share_mean_when_block_present']:.1%} of the window on average (front part in total).", "",
          "## Three short examples (single records of January reports; normalised strings; cut at 15 lines)", ""]
    for key, ttl in (("call", "a call with an attached write event (T1 and T2)"), ("reg", "a registry call with its key attached (T1 and T2)"), ("block", "the T2 block of a report that has all three fields (inserted before `apis`)")):
        if key in ex:
            r, obj = ex[key]
            txt = json.dumps(obj, ensure_ascii=False)
            L += [f"**{ttl}** (row {r})", "", "    " + txt[:600], ""]
    L += ["Check (`checks_representation.json`): R0 is reproduced token for token for 500 random reports; T1 and T2 have the API-name sequence of R0; T1 attaches exactly the events that Job C counted as matched; T2 differs from T1 only in the front piece."]
    open(os.path.join(a.out, "representation.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:22]))


if __name__ == "__main__":
    main()
