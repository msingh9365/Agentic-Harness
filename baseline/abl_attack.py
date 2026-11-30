"""
ABLATIONS (results/groupsplit/ablations): attack scores of the 512-token models on the sets of the ablation (scores only; edited reports exist in memory only; April, scored once after all training has finished).   (OURS)

    python -m baseline.abl_attack --search /kaggle/input --out out --models x_fn x_an x_fb x_ab m3 abl_mn abl_mb abl_nat [--plan] [--seeds 0 ... 9]

Models (folder = the folder that holds seed<k>.pt and seed<k>_april.npy; pooling = the head of the model): x_fn flatten, x_an attn, x_fb flatten, x_ab attn (the four 2x2 cells), m3 attn (final M3), abl_mn mean, abl_mb mean,
abl_nat attn (the new cells). Sets: six standard sets of baseline/r1_attack.py, the same samplers: unedited, random 20 / 50 / 100 prepend, random 200 insert, LightGBM 50 prepend; and for m3 and abl_nat only the four
NATURAL-ORDER sets natural_{20,50}_{prepend,insert} (make_pad.plan_test_row_natural; evaluation pool = the 3,161 benign validation reports; reports without calls stay unedited as in the random sets).
A 512-token model reads the first 512 tokens of the edited report (callstore.build_fast with cut 512 = the first window of baseline/r1_attack.py). Check (assert): the unedited scores equal the stored April logits (tolerance 2e-3).
Output: scores_<folder>.npz (names, tot = total tokens of the edited report, seed<k> = [sets, 17,402] float32), checks_<folder>.json.
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np

from baseline import callstore as CS, common as C, groupsplit as G, make_pad, pe

STD = [("unedited", "none", 0, None), ("random_20_prepend", "random", 20, "prepend"), ("random_50_prepend", "random", 50, "prepend"), ("random_100_prepend", "random", 100, "prepend"),
       ("random_200_insert", "random", 200, "insert"), ("lgbm_50_prepend", "lgbm", 50, "prepend")]
NAT = [("natural_20_prepend", "natural", 20, "prepend"), ("natural_50_prepend", "natural", 50, "prepend"), ("natural_20_insert", "natural", 20, "insert"), ("natural_50_insert", "natural", 50, "insert")]
MODELS = {"x_fn": ("flatten", False), "x_an": ("attn", False), "x_fb": ("flatten", False), "x_ab": ("attn", False), "m3": ("attn", True), "abl_mn": ("mean", False), "abl_mb": ("mean", False), "abl_nat": ("attn", True),
          "t1": ("attn", True), "t2": ("attn", True)}                  # M3-T (results/timeline_model): the store of the representation is the one attached to the kernel
GROUPS = [["m3", "abl_nat", "x_fn"], ["x_an", "x_fb", "x_ab", "abl_mn", "abl_mb"]]                    # two processes (one per GPU), about equal cost
CUT = 512


def sets_of(key):
    return STD + (NAT if MODELS[key][1] else [])


def build_row(store, ntr, t, spec, pool, pool_n, ranking_arr):
    """(first 512 tokens uint16, total tokens) of April report t edited by `spec`; the same rules as baseline/r1_attack.py build_row"""
    name, kind, k, mode = spec
    r = ntr + t
    n = store.n_calls(r)
    if kind == "none" or (kind in ("random", "natural") and n == 0):
        tok = store.report_tokens(r)
        out = np.zeros(CUT, dtype=np.uint16)
        m = min(len(tok), CUT)
        out[:m] = tok[:m]
        return out, len(tok)
    if kind in ("random", "natural"):
        plan = (make_pad.plan_test_row if kind == "random" else make_pad.plan_test_row_natural)(t, k, mode, n, pool_n)
        added = [store.call(int(pool[pr]), int(c)) for pr, c in plan["draws"]]
        gaps = plan["gaps"] if mode == "insert" else None
    else:
        added = ranking_arr
        gaps = np.sort(np.random.default_rng([8000, int(r), k, 0]).integers(0, n + 1, k)) if mode == "insert" else None
    tok, total = CS.build_fast(store, r, added, gaps, cut=CUT)
    return tok, int(total)


def find_weights(search, folder, seed):
    for dp, dn, fn in os.walk(search):
        if os.path.basename(dp) == folder and f"seed{seed}.pt" in fn:
            return os.path.join(dp, f"seed{seed}.pt"), os.path.join(dp, f"seed{seed}_april.npy")
    raise FileNotFoundError(f"{folder}/seed{seed}.pt not found under {search}")


def run(a):
    import torch
    nb = C.setup_nebula(require_patched=True)
    tokens = C.find_dir_with("all.npz") if not a.tokens else a.tokens
    lab = np.load(os.path.join(tokens, "labels.npz"))
    y_all = lab["y_train"]
    ntr = len(y_all)
    vocab = json.load(open(os.path.join(tokens, "variants", "bpe50k_fix", "vocab.json")))
    store = CS.CallStore.load(a.store if os.path.exists(a.store) else os.path.join(tokens, a.store))
    sd = a.split_dir if a.split_dir and os.path.exists(os.path.join(a.split_dir, "split.npz")) else C.find_dir_with("split.npz")
    trn, val = G.val_slice(os.path.join(sd, "split.npz"), os.path.join(sd, "split_hash.json"))
    pool = np.array([int(r) for r in val if y_all[r] == 0 and store.n_calls(int(r)) > 0], dtype=np.int64)
    pool_n = np.array([store.n_calls(int(r)) for r in pool], dtype=np.int64)
    rk = json.load(open(a.ranking if os.path.exists(a.ranking) else os.path.join(C.find_dir_with(os.path.basename(a.ranking)), os.path.basename(a.ranking))))
    assert len(pool) == rk["eval_pool_n"] == 3161
    rep_call = {int(i): v for i, v in rk["rep_call"].items()}
    ranking_arr = [store.call(rep_call[int(nm)][0], rep_call[int(nm)][1]) for nm in rk["rank_lgbm"][:50]]
    n_test = a.limit_test or 17402
    models, stored = {}, {}
    for key in a.models:
        pooling = MODELS[key][0]
        for s in a.seeds:
            pt, ap = find_weights(a.search, key, s)
            m = pe.build_chunks(len(vocab), pe_mode="paper", pool_mode=pooling)
            m.load_state_dict(torch.load(pt, map_location="cpu", weights_only=True))
            models[(key, s)] = m.to(a.device).eval()
            stored[(key, s)] = np.load(ap).astype(np.float64).reshape(-1)[:n_test]
    all_sets = []
    for key in a.models:
        for sp in sets_of(key):
            if sp not in all_sets:
                all_sets.append(sp)
    res = {(key, s): np.zeros((len(sets_of(key)), n_test), dtype=np.float32) for key in a.models for s in a.seeds}
    tot = {key: np.zeros((len(sets_of(key)), n_test), dtype=np.int64) for key in a.models}
    t0 = time.time()
    for spec in all_sets:
        users = [key for key in a.models if spec in sets_of(key)]
        for c0 in range(0, n_test, a.chunk):
            rows = range(c0, min(c0 + a.chunk, n_test))
            X = np.zeros((len(rows), CUT), dtype=np.uint16)
            T = np.zeros(len(rows), dtype=np.int64)
            for i, t in enumerate(rows):
                X[i], T[i] = build_row(store, ntr, t, spec, pool, pool_n, ranking_arr)
            x = torch.from_numpy(X.astype(np.int64)).to(a.device)
            for key in users:
                j = sets_of(key).index(spec)
                tot[key][j, c0:c0 + len(rows)] = T
                for s in a.seeds:
                    with torch.no_grad():
                        res[(key, s)][j, c0:c0 + len(rows)] = models[(key, s)](x).float().cpu().numpy().reshape(-1)
        print(f"set {spec[0]} scored for {users} x {len(a.seeds)} seeds ({time.time() - t0:.0f}s)", flush=True)
    os.makedirs(a.out, exist_ok=True)
    for key in a.models:
        names = np.array([sp[0] for sp in sets_of(key)])
        chk = {}
        for s in a.seeds:
            d = float(np.abs(stored[(key, s)] - res[(key, s)][0].astype(np.float64)).max())
            chk[f"seed{s}"] = d
            assert d < 2e-3, f"{key} seed {s}: unedited scores differ from the stored April logits by {d}"
        np.savez_compressed(os.path.join(a.out, f"scores_{key}.npz"), names=names, tot=tot[key], **{f"seed{s}": res[(key, s)] for s in a.seeds})
        json.dump({"model": key, "pooling": MODELS[key][0], "unedited_vs_stored_april_logits_max_abs_diff": chk, "sets": names.tolist(), "n_test": n_test}, open(os.path.join(a.out, f"checks_{key}.json"), "w"), indent=1)
    print("done", flush=True)


def plan(a):
    import torch
    n_gpu = max(1, torch.cuda.device_count())
    groups = [[k for k in g if k in a.models] for g in GROUPS]
    groups = [g for g in groups if g] or [list(a.models)]
    running, t0 = {}, time.time()
    os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
    jobs = list(enumerate(groups))
    while jobs or running:
        for g in range(n_gpu):
            if g not in running and jobs:
                i, grp = jobs.pop(0)
                log = open(os.path.join(a.out, "logs", f"abl_attack_group{i}.log"), "a")
                cmd = [sys.executable, "-m", "baseline.abl_attack", "--search", a.search, "--out", a.out, "--models"] + grp + ["--seeds"] + [str(s) for s in a.seeds] + ["--device", a.device, "--store", a.store, "--ranking", a.ranking, "--chunk", str(a.chunk)]
                running[g] = (subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), f"group{i} {grp}", log)
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: started {grp}", flush=True)
        for g, (p, name, log) in list(running.items()):
            if p.poll() is not None:
                log.close()
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: {name} exited with {p.returncode}", flush=True)
                print("".join(open(log.name).readlines()[-4:])[-800:], flush=True)
                if p.returncode:
                    for q, _, _ in running.values():
                        if q.poll() is None:
                            q.terminate()
                    raise SystemExit(f"{name} failed")
                del running[g]
        time.sleep(5)
    print("all groups finished", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--search", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--models", nargs="+", default=list(MODELS), choices=list(MODELS))
    ap.add_argument("--seeds", type=int, nargs="*", default=list(range(10)))
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--store", default="all.npz")
    ap.add_argument("--ranking", default="ranking_gs.json")
    ap.add_argument("--split-dir", default=None)
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--chunk", type=int, default=512)
    ap.add_argument("--limit-test", type=int, default=0, help="smoke test only")
    a = ap.parse_args()
    return plan(a) if a.plan else run(a)


if __name__ == "__main__":
    main()
