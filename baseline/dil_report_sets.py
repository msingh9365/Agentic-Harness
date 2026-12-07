"""JOB E: results/dilution/sets.md from sets_meta.npz (token counts only, no model).   (OURS)

    python -m baseline.dil_report_sets --meta results/dilution/sets_meta.npz --out results/dilution
"""
import argparse
import json
import os

import numpy as np

from baseline.r1 import CHUNK, MAXW, CUT


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    d = np.load(a.meta)
    names, tot, added, c512, c4096, y = [str(x) for x in d["names"]], d["tot"], d["added_calls"], d["first512_changed"], d["first4096_changed"], d["y"]
    n = tot.shape[1]
    nw = np.clip(-(-tot // CHUNK), 1, MAXW)
    nw_uncapped = -(-tot // CHUNK)
    t0, w0 = tot[0], nw[0]
    rows, js = [], {}
    for j, nm in enumerate(names):
        cap = nw_uncapped[j] > MAXW                                  # the report would have more than 64 windows: windows beyond are cut
        at = tot[j] - t0                                             # added tokens
        wa = nw[j] - w0
        r = dict(set=nm, calls_added=float(added[j].mean()), tokens_mean=float(tot[j].mean()), tokens_median=float(np.median(tot[j])), windows_mean=float(nw[j].mean()), windows_median=float(np.median(nw[j])),
                 windows_added_mean=float(wa.mean()), windows_added_median=float(np.median(wa)), cap_reports=int((nw[j] == MAXW).sum()), cap_share=float((nw[j] == MAXW).mean()), cut_reports=int(cap.sum()), cut_share=float(cap.mean()),
                 windows_cut_mean=float((nw_uncapped[j] - nw[j]).mean()), benign_token_share=float((at / np.maximum(tot[j], 1)).mean()), first512_changed=float(c512[j].mean()), first4096_changed=float(c4096[j].mean()))
        rows.append(r)
        js[nm] = r
    L = ["# The edit sets (April, all 17,402 reports; token counts only, no model; `baseline/dilution.py`, `baseline/dil_sets.py`)", "",
         f"Original reports: mean {t0.mean():.0f} tokens (median {np.median(t0):.0f}), mean {w0.mean():.2f} windows (median {np.median(w0):.0f}); {int((t0 <= 512).sum())} of {n} ({100 * (t0 <= 512).mean():.1f}%) have at most 512 tokens (one window); none has more than {int(w0.max())} windows. "
         f"Cap: a report is cut at {CUT:,} tokens = {MAXW} windows; appended windows beyond it have no effect. 'cap' = reports that end with exactly {MAXW} windows; 'cut' = reports whose edit would give more than {MAXW} windows (a part of the added calls is cut).", "",
         "| set | calls added (mean) | windows after edit (mean / median) | windows added (mean / median) | reports at the 64-window cap | reports with added windows cut | windows cut (mean) | benign share of tokens | first 512 tokens changed (M3 window) | first 4,096 tokens changed (M4 window) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['set']} | {r['calls_added']:.0f} | {r['windows_mean']:.1f} / {r['windows_median']:.0f} | {r['windows_added_mean']:.1f} / {r['windows_added_median']:.0f} | {r['cap_reports']} ({100 * r['cap_share']:.1f}%) | {r['cut_reports']} ({100 * r['cut_share']:.1f}%) | {r['windows_cut_mean']:.2f} | {100 * r['benign_token_share']:.1f}% | {100 * r['first512_changed']:.1f}% | {100 * r['first4096_changed']:.1f}% |")
    L += ["", "Windows added by set 1 (append), mean over all reports: " + ", ".join(f"{r['set']} {r['windows_added_mean']:.1f}" for r in rows if r["set"].startswith("app_")), "",
          "M3 reads the first 512 tokens: an edit after the last call changes its input only for the reports that have fewer than 512 tokens in front of the edit (the 'first 512 tokens changed' column of the append sets). M4 reads the first 4,096 tokens: the same for reports shorter than that.", ""]
    open(os.path.join(a.out, "sets.md"), "w").write("\n".join(L))
    json.dump(js, open(os.path.join(a.out, "sets_stats.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
