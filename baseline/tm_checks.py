"""
M3-T checks of the representation builder (results/timeline_model/NOTES.md section 8), single process:

    python -m baseline.tm_checks --raw <dir with windows_emulation_trainset/> --store <dir with all.npz of gs-fix-inputs> --tokenizer <bpe50k_fix folder> --jobc <pass1.pkl of Job C, optional> --out results/timeline_model

(1) R0: the builder with all options off reproduces the existing call-store tokens (every piece) for 500 random January reports (numpy seed 21);
(2) T1 / T2: the API-name sequence equals R0's; the number of attached events equals Job C's matched events (`e_matched`) for the same report (500 reports, same seed, if --jobc is given); T2 differs from T1 only in the head.
Writes checks_representation.json; STOP.txt on a failure.
"""
import argparse
import json
import os
import pickle

import numpy as np

from baseline import callstore as CS, tm_build as B


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--store", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--jobc", default=None)
    ap.add_argument("--nebula", default=os.environ.get("NEBULA_ROOT", "/tmp/nebula_local"))
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    B._init(a.nebula, a.tokenizer)
    paths, classes, fams, _ = B.load_index(a.raw, "train")
    store = CS.CallStore.load(os.path.join(a.store, "all.npz"))
    rows = np.random.default_rng(21).choice(75298, a.n, replace=False)
    jobc = pickle.load(open(a.jobc, "rb"))["records"] if a.jobc else None
    bad = {"r0_tokens": [], "names": [], "t1_vs_jobc": [], "t2_vs_t1": []}
    stats = {"reports_with_attached_events": 0, "attached_events": 0}
    for r in rows:
        r = int(r)
        eps = B._loads()(open(paths[r], "rb").read())
        eps = eps["entry_points"] if isinstance(eps, dict) and "entry_points" in eps else eps
        reps, n_att = B.build_reports(eps)
        lens0, tok0, names0 = B.tokens_of(reps["r0"])
        i0, i1 = int(store.rep_seg[r]), int(store.rep_seg[r + 1])
        ref_lens = np.diff(store.seg_off[i0:i1 + 1]).tolist()
        ref_tok = store.report_tokens(r)
        if lens0 != ref_lens or not np.array_equal(tok0, ref_tok):
            bad["r0_tokens"].append(r)
        _, _, n1 = B.tokens_of(reps["t1"])
        _, _, n2 = B.tokens_of(reps["t2"])
        if n1 != names0 or n2 != names0:
            bad["names"].append(r)
        if jobc is not None and n_att != jobc[r]["e_matched"]:
            bad["t1_vs_jobc"].append((r, n_att, jobc[r]["e_matched"]))
        l1, t1, _ = B.tokens_of(reps["t1"])
        l2, t2, _ = B.tokens_of(reps["t2"])
        if l1[1:] != l2[1:] or not np.array_equal(t1[l1[0]:], t2[l2[0]:]):
            bad["t2_vs_t1"].append(r)
        stats["reports_with_attached_events"] += int(n_att > 0)
        stats["attached_events"] += n_att
    res = {"n": a.n, "seed": 21, **{k: len(v) for k, v in bad.items()}, "examples": {k: v[:5] for k, v in bad.items()}, **stats}
    json.dump(res, open(os.path.join(a.out, "checks_representation.json"), "w"), indent=1)
    print(json.dumps(res))
    if any(bad[k] for k in bad if k != "t1_vs_jobc") or (jobc is not None and bad["t1_vs_jobc"]):
        open(os.path.join(a.out, "STOP.txt"), "w").write(f"representation check failed: { {k: len(v) for k, v in bad.items()} }\n")
        raise SystemExit("STOP: representation check failed")


if __name__ == "__main__":
    main()
