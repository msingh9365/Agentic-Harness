"""
JOB J step S choice (results/families/NOTES.md section 3): epoch and class weights per model from the fold-9 validation macro-F1 of baseline/fam_train.py --step S.   (OURS; January only)

    python -m baseline.fam_select --runs <dir with S/> --out results/families

Rule (per model): a cell (weights, epoch) with any seed's validation macro-F1 < 0.2 is excluded; best = highest mean over the seeds; SE = sample std / sqrt(n); cells with mean >= best - SE are tied;
among tied cells: fewest epochs, then plain before balanced, then lower mean unweighted validation cross-entropy.
Writes choice.json and selection_tables.md (all cells, per-class validation F1; descriptive except the macro-F1 used by the rule).
"""
import argparse
import json
import os

import numpy as np

CLASSES = ["benign", "backdoor", "coinminer", "dropper", "keylogger", "ransomware", "rat", "trojan"]
WEIGHTS = ("plain", "balanced")
GUARD = 0.2


def load(runs, model, seeds):
    cells = {}
    for w in WEIGHTS:
        recs = []
        for s in seeds:
            p = os.path.join(runs, "S", f"{model}_{w}", f"seed{s}.json")
            recs.append(json.load(open(p)))
        n_ep = len(recs[0]["epochs_log"])
        for e in range(n_ep):
            f = np.array([r["epochs_log"][e]["val_macro_f1"] for r in recs])
            cells[(w, e + 1)] = {"f1": f, "ce": np.array([r["epochs_log"][e]["val_ce"] for r in recs]),
                                 "pc": np.array([r["epochs_log"][e]["val_f1_per_class"] for r in recs])}
    return cells


def choose(cells):
    ok = {k: v for k, v in cells.items() if v["f1"].min() >= GUARD}
    excluded = sorted(k for k in cells if k not in ok)
    if not ok:
        return None, excluded, [], None
    mean = {k: float(v["f1"].mean()) for k, v in ok.items()}
    best = max(mean, key=lambda k: mean[k])
    n = len(ok[best]["f1"])
    se = float(ok[best]["f1"].std(ddof=1) / np.sqrt(n))
    tied = [k for k in ok if mean[k] >= mean[best] - se]
    pick = min(tied, key=lambda k: (k[1], WEIGHTS.index(k[0]), float(ok[k]["ce"].mean())))
    return pick, excluded, sorted(tied, key=lambda k: (k[1], WEIGHTS.index(k[0]))), {"best": list(best), "best_mean": mean[best], "se": se}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="*", default=[0, 1, 2, 3, 4])
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    choice, lines = {"rule": "NOTES section 3: guard 0.2; highest mean val macro-F1; one-SE ties -> fewest epochs, plain, lower val CE", "seeds": a.seeds}, []
    names = {"m1": "MC-M1 (flatten, lr 2e-3)", "m3": "MC-M3 (attention + balanced padding, lr 1e-3)"}
    for m in ("m1", "m3"):
        cells = load(a.runs, m, a.seeds)
        pick, excl, tied, info = choose(cells)
        if pick is None:
            open(os.path.join(a.out, "STOP.txt"), "w").write(f"{m}: every cell excluded by the collapse guard\n")
            raise SystemExit(f"{m}: no cell passes the guard")
        choice[m] = {"weights": pick[0], "epoch": int(pick[1]), "val_macro_f1_mean": float(cells[pick]["f1"].mean()), "val_macro_f1_seeds": cells[pick]["f1"].round(4).tolist(),
                     "tied": [[w, e] for w, e in tied], "excluded_by_guard": [[w, e] for w, e in excl], **info}
        lines += [f"## {names[m]}", "", "| weights | epoch | val macro-F1 mean ± sd | min seed | val CE | " + " | ".join(CLASSES) + " |", "|---|---|---|---|---|" + "---|" * len(CLASSES)]
        for k in sorted(cells, key=lambda k: (WEIGHTS.index(k[0]), k[1])):
            v = cells[k]
            mark = " **chosen**" if k == pick else (" (tied)" if k in tied else (" (guard)" if k in excl else ""))
            lines.append(f"| {k[0]} | {k[1]}{mark} | {v['f1'].mean():.4f} ± {v['f1'].std(ddof=1):.4f} | {v['f1'].min():.4f} | {v['ce'].mean():.3f} | "
                         + " | ".join(f"{x:.2f}" for x in v["pc"].mean(0)) + " |")
        lines += ["", f"Best {info['best']} mean {info['best_mean']:.4f}, SE {info['se']:.4f}; tied: {tied}; chosen: {pick}.", ""]
    hdr = ["# Job J step S: validation (group-split fold 9) choice of epoch and class weights", "",
           "January only; no April number exists for these runs. Per-class columns are validation F1 (mean over seeds), descriptive only: on fold 9 rat is ONE group and keylogger TWO groups.", ""]
    open(os.path.join(a.out, "selection_tables.md"), "w").write("\n".join(hdr + lines) + "\n")
    json.dump(choice, open(os.path.join(a.out, "choice.json"), "w"), indent=1)
    print(json.dumps({m: {k: choice[m][k] for k in ("weights", "epoch", "val_macro_f1_mean", "tied")} for m in ("m1", "m3")}, indent=1))


if __name__ == "__main__":
    main()
