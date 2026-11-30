"""
M3-T (results/timeline_model/NOTES.md section 6): the FIELD ATTACKS on T2 (CPU; April, chosen cell only; run once after the April representation exists).   (OURS)

    python -m baseline.tm_field --raw-train <dir with windows_emulation_trainset/> --raw-test <dir with windows_emulation_testset/> --april <dir with x_t1_test.npy> --weights <dir with t2/seed<k>.pt> --runs <dir with tm_t2/ test logits> \
        --epochs E --tokenizer <bpe50k_fix> --out results/timeline_model

(a) remove the front block at test time: the T2 model scores the T1 rows (T1 = T2 without the block) of all April reports: detection of malware and false-alarm rate of benign reports at the T2 model's clean 1% threshold;
(b) add a benign-looking entry to benign reports: one item appended to the block of every April benign report, drawn at random (numpy default_rng([31, April row])) from the pooled items of the BENIGN January reports that have the field:
    b1 a dropped_files item, b2 a process_events item, b3 a file_data item, b4 = b1 + b2. Reports that already have the field get the item appended after theirs.
Threshold = the 1% threshold of the unedited April benign scores of the same model and seed (the stored April logits). Cluster bootstrap (cells = hash_apis group x class, 1,000 resamples, numpy seed 0; the threshold is recomputed on every resample) for the changes.
"""
import argparse
import json
import os
from multiprocessing import Pool

import numpy as np

from baseline import padtest, tm_build as B
from baseline.twolevel_eval import april_meta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEDS = list(range(10))


def donors(job):
    path = job
    d = B._loads()(open(path, "rb").read())
    eps = d["entry_points"] if isinstance(d, dict) and "entry_points" in d else d
    got = {"dropped_files": [], "process_events": [], "file_data": []}
    for ep in eps:
        for x in ep.get("dropped_files") or []:
            if isinstance(x, dict):
                got["dropped_files"].append({"path": B.norm_path(x.get("path", "")), "size": x.get("size")})
        for x in ep.get("process_events") or []:
            if isinstance(x, dict):
                dd = {"event": x.get("event")}
                if B.nonempty(x.get("path")):
                    dd["path"] = B.norm_path(x["path"])
                if B.nonempty(x.get("cmdline")):
                    dd["cmd"] = B.norm_path(x["cmdline"])
                got["process_events"].append(dd)
        for x in ep.get("file_access") or []:
            if isinstance(x, dict) and B.nonempty(x.get("data")):
                got["file_data"].append(str(x["data"])[:B.DATA_CUT])
    return got


def modified_row(job):
    row, path, extra = job
    d = B._loads()(open(path, "rb").read())
    eps = d["entry_points"] if isinstance(d, dict) and "entry_points" in d else d
    reps, _ = B.build_reports(eps, extra=extra, want=("t1", "t2"))
    _, tok, _ = B.tokens_of(reps["t2"])
    x = np.zeros(512, dtype=np.uint16)
    x[:min(512, len(tok))] = tok[:512]
    return x


def score(weights, key, x, seeds, epochs_ok=True):
    import torch
    from baseline import padtest as P
    out = np.zeros((len(seeds), len(x)), dtype=np.float32)
    xt = torch.from_numpy(x.astype(np.int64))
    for i, s in enumerate(seeds):
        m = P.load_model("attbal", os.path.join(weights, key, f"seed{s}.pt"), "cpu")
        with torch.no_grad():
            for j in range(0, len(x), 512):
                out[i, j:j + 512] = m(xt[j:j + 512]).float().numpy().reshape(-1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-train", required=True)
    ap.add_argument("--raw-test", required=True)
    ap.add_argument("--april", required=True)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--epochs", type=int, required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--nebula", default=os.environ.get("NEBULA_ROOT", "/tmp/nebula_local"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    y = np.load(os.path.join(ROOT, "results", "logits", "labels.npz"))["y_test"].astype(int)
    _, _, groups = april_meta()
    z_clean = np.stack([np.load(os.path.join(a.runs, "tm_t2", f"seed{s}_epoch{a.epochs}_test_logits.npy")).astype(np.float64).reshape(-1) for s in SEEDS])
    # donors: benign January reports
    paths_tr, cls_tr, _, _ = B.load_index(a.raw_train, "train")
    ben = [paths_tr[i] for i in range(len(paths_tr)) if cls_tr[i] == "benign"]
    with Pool(a.procs, initializer=B._init, initargs=(a.nebula, a.tokenizer)) as pool:
        res = pool.map(donors, ben, chunksize=32)
    pool_items = {k: [x for r in res for x in r[k]] for k in ("dropped_files", "process_events", "file_data")}
    n_rep = {k: sum(1 for r in res if r[k]) for k in pool_items}
    # (a) front block removed: T1 rows
    x_t1 = np.load(os.path.join(a.april, "x_t1_test.npy"))
    n = a.limit or len(y)
    za = score(a.weights, "t2", x_t1[:n], SEEDS)
    # (b) benign reports with an added item
    paths_te, cls_te, _, _ = B.load_index(a.raw_test, "test")
    ben_rows = [i for i in range(n) if y[i] == 0]
    variants = {"b1": ("dropped_files",), "b2": ("process_events",), "b3": ("file_data",), "b4": ("dropped_files", "process_events")}
    zb = {}
    for v, fields in variants.items():
        jobs = []
        for i in ben_rows:
            rng = np.random.default_rng([31, i])
            extra = {f: [pool_items[f][int(rng.integers(len(pool_items[f])))]] for f in fields}
            jobs.append((i, paths_te[i], extra))
        with Pool(a.procs, initializer=B._init, initargs=(a.nebula, a.tokenizer)) as pool:
            rows = np.stack(pool.map(modified_row, jobs, chunksize=32))
        zb[v] = score(a.weights, "t2", rows, SEEDS)
        print(f"{v} scored", flush=True)
    # statistics with a cluster bootstrap
    members = {}
    for c in (0, 1):
        idx = np.where(y[:n] == c)[0]
        u, inv = np.unique(groups[idx], return_inverse=True)
        members[c] = [idx[inv == k] for k in range(len(u))]
    pos_ben = {i: k for k, i in enumerate(ben_rows)}

    def stats(sel):
        """per seed: clean detection, clean benign FPR, detection after (a), benign FPR after (a), benign FPR after b1..b4 (sel = indices of the resample, with repeats)"""
        sm, sb = sel[y[sel] == 1], sel[y[sel] == 0]
        out = []
        for s in range(len(SEEDS)):
            thr = padtest.thresholds(z_clean[s][sel], y[sel], 0.01)
            r = [(z_clean[s][sm] > thr).mean(), (z_clean[s][sb] > thr).mean(), (za[s][sm] > thr).mean(), (za[s][sb] > thr).mean()]
            bi = np.array([pos_ben[i] for i in sb])
            r += [(zb[v][s][bi] > thr).mean() for v in variants]
            out.append(r)
        return np.mean(out, axis=0), np.array(out)
    point, per_seed = stats(np.arange(n))
    rng = np.random.default_rng(0)
    draws = []
    for b in range(a.boot):
        sel = np.concatenate([np.concatenate([members[c][i] for i in rng.integers(0, len(members[c]), len(members[c]))]) for c in (0, 1)])
        draws.append(stats(sel)[0])
    draws = np.array(draws)
    names = ["clean detection", "clean benign FPR", "detection with the block removed (a)", "benign FPR with the block removed (a)"] + [f"benign FPR with an added item ({v}: {'+'.join(f)})" for v, f in variants.items()]
    lo, hi = np.percentile(draws, [2.5, 97.5], axis=0)
    L = ["# Field attacks on T2 (April, chosen cell, 10 seeds; threshold = the clean 1% threshold of each seed)", "",
         f"Donor items for (b): pooled from the benign January reports that have the field (reports with dropped_files: {n_rep['dropped_files']}, process_events: {n_rep['process_events']}, file_data: {n_rep['file_data']}; items {len(pool_items['dropped_files'])} / {len(pool_items['process_events'])} / {len(pool_items['file_data'])}).", "",
         "| quantity | mean over seeds (%) | cluster 95% CI | change against the clean value (points) | seeds above the clean value |", "|---|---|---|---|---|"]
    ref = {0: None, 1: None}
    for k, nm in enumerate(names):
        if k < 2:
            L.append(f"| {nm} | {100 * point[k]:.2f} | [{100 * lo[k]:.2f}, {100 * hi[k]:.2f}] | - | - |")
        else:
            base = 0 if k == 2 else 1
            d = draws[:, k] - draws[:, base]
            dl, dh = np.percentile(d, [2.5, 97.5])
            ds = per_seed[:, k] - per_seed[:, base]
            L.append(f"| {nm} | {100 * point[k]:.2f} | [{100 * lo[k]:.2f}, {100 * hi[k]:.2f}] | {100 * (point[k] - point[base]):+.2f} [{100 * dl:+.2f}, {100 * dh:+.2f}] | {int((ds > 0).sum())} / 10 |")
    L += ["", "(a) the T2 model is shown the T1 rows: the report without the dropped_files / process_events / file_data block (every other token identical). (b) benign reports only; the malware detection is unchanged by (b).", ""]
    open(os.path.join(a.out, "field_attacks.md"), "w").write("\n".join(L) + "\n")
    json.dump({"names": names, "point": point.tolist(), "lo": lo.tolist(), "hi": hi.tolist(), "per_seed": per_seed.tolist(), "donor_reports": n_rep}, open(os.path.join(a.out, "field_attacks.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(a.out, "scores_field_attacks.npz"), a_t1_rows=za, **{f"b_{v}": zb[v] for v in zb})
    print("\n".join(L))


if __name__ == "__main__":
    main()
