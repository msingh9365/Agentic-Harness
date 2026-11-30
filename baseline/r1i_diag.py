"""
R1-IMPROVE Step 0 (CPU, January fold 9 only, no April): do R1's extra false alarms come from long benign reports (many windows = many chances for a high maximum)?   (OURS)

    python -m baseline.r1i_diag --store all.npz --split results/groupsplit/split.npz --split-hash results/groupsplit/split_hash.json \
        --r1 <dir with seed<k>_epoch2_val_logits.npy> --m3 <dir with seed<k>_epoch3_val_logits.npy> --out results/groupsplit/r1_improve/diag_windows.md

For every model and seed: threshold = the validation 1% threshold (benign logit at rank floor(0.01 n_benign), flagged if ABOVE it; baseline/padtest.thresholds). Benign validation reports are binned by number of
512-token windows (1, 2, 3-4, 5-8, 9-16, > 16; the same count as baseline/r1.py: ceil(tokens / 512), at most 64); the table gives the share above the threshold, mean over seeds, R1 (variant b, epoch 2, seeds 0-4) vs M3
(epoch-study M3 on the fold-9 training part, epoch 3, seeds 0-4). Descriptive only.
"""
import argparse
import json
import os

import numpy as np

BINS = [("1", 1, 1), ("2", 2, 2), ("3-4", 3, 4), ("5-8", 5, 8), ("9-16", 9, 16), (">16", 17, 64)]


def thresholds(z, y, fpr=0.01):
    neg = np.sort(np.asarray(z)[np.asarray(y) == 0])[::-1]
    k = int(np.floor(fpr * len(neg)))
    return neg[k] if k < len(neg) else -np.inf


def main():
    from baseline import callstore as CS, groupsplit
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--split-hash", required=True)
    ap.add_argument("--r1", required=True)
    ap.add_argument("--m3", required=True)
    ap.add_argument("--r1-epoch", type=int, default=2)
    ap.add_argument("--m3-epoch", type=int, default=3)
    ap.add_argument("--seeds", type=int, nargs="*", default=[0, 1, 2, 3, 4])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    store = CS.CallStore.load(a.store)
    y_all = np.load(a.labels)["y_train"]
    trn, val = groupsplit.val_slice(a.split, a.split_hash)
    assert (len(trn), len(val)) == (66580, 8718)
    yv = y_all[val]
    nw = np.array([int(np.clip(-(-len(store.report_tokens(int(r))) // 512), 1, 64)) for r in val])
    ben = yv == 0
    res = {}
    for name, d, ep in (("R1 (variant b, epoch %d)" % a.r1_epoch, a.r1, a.r1_epoch), ("M3 (fold-9 training part, epoch %d)" % a.m3_epoch, a.m3, a.m3_epoch)):
        per_seed = []
        for s in a.seeds:
            z = np.load(os.path.join(d, f"seed{s}_epoch{ep}_val_logits.npy")).astype(np.float64)
            assert len(z) == len(val)
            thr = thresholds(z, yv, 0.01)
            fa = z > thr
            row = [float(fa[ben & (nw >= lo) & (nw <= hi)].mean()) for _, lo, hi in BINS] + [float(fa[ben].mean())]
            per_seed.append(row)
        res[name] = np.array(per_seed)
    L = ["### Step 0: benign validation reports above the validation 1% threshold, by number of 512-token windows (January fold 9, no April)", "",
         f"Benign validation reports: {int(ben.sum())}; mean over seeds {a.seeds} (share of the bin above that model's own validation 1% threshold). Descriptive; the grid was fixed before this table.", "",
         "| windows | benign reports | " + " | ".join(res) + " | R1 - M3 (points) | seeds where R1 > M3 |", "|---|---|" + "---|" * (len(res) + 2)]
    names = list(res)
    for j, (b, lo, hi) in enumerate(BINS + [("all", 0, 99)]):
        n = int((ben & (nw >= lo) & (nw <= hi)).sum())
        r1, m3 = res[names[0]][:, j], res[names[1]][:, j]
        L.append(f"| {b} | {n} | {100 * r1.mean():.2f}% ± {100 * r1.std(ddof=1):.2f} | {100 * m3.mean():.2f}% ± {100 * m3.std(ddof=1):.2f} | {100 * (r1 - m3).mean():+.2f} | {int((r1 > m3).sum())} / {len(r1)} |")
    mal = yv == 1
    L += ["", "Share of ALL benign false alarms (flagged benign reports) that fall in reports with more than 8 windows, and the share of benign reports that have more than 8 windows:", ""]
    for nm, d, ep in zip(names, (a.r1, a.m3), (a.r1_epoch, a.m3_epoch)):
        sh = []
        for s in a.seeds:
            z = np.load(os.path.join(d, f"seed{s}_epoch{ep}_val_logits.npy")).astype(np.float64)
            fa = (z > thresholds(z, yv, 0.01)) & ben
            sh.append(float(fa[nw > 8].sum() / max(1, fa.sum())))
        L.append(f"- {nm}: {100 * np.mean(sh):.1f}% of the false alarms are in reports with > 8 windows; those reports are {100 * float((ben & (nw > 8)).sum() / ben.sum()):.1f}% of the benign validation reports.")
    # pAUC of the two models on the same validation reports (context: the January validation does not show the April clean gap)
    from sklearn.metrics import roc_curve
    L += ["", "Context (validation pAUC@1e-2, normalised, mean over seeds): "]
    for nm, d, ep in zip(names, (a.r1, a.m3), (a.r1_epoch, a.m3_epoch)):
        ps = []
        for s in a.seeds:
            z = np.load(os.path.join(d, f"seed{s}_epoch{ep}_val_logits.npy")).astype(np.float64)
            fpr, tpr, _ = roc_curve(yv, z)
            g = np.linspace(0, 0.01, 2001)
            ps.append(float(np.trapezoid(np.interp(g, fpr, tpr), g) / 0.01))
        L.append(f"- {nm}: {np.mean(ps):.3f} (SD {np.std(ps, ddof=1):.3f})")
    L += ["", "Window-count distribution of the benign validation reports and of the malware validation reports (share of reports): "]
    for lbl, m in (("benign", ben), ("malware", mal)):
        L.append(f"- {lbl}: " + ", ".join(f"{b}: {100 * float((m & (nw >= lo) & (nw <= hi)).sum() / m.sum()):.1f}%" for b, lo, hi in BINS))
    open(a.out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
