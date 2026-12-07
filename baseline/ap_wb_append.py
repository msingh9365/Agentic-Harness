"""
JOB F (results/append_padding/NOTES.md section 5): the window-level greedy APPEND attack of Job E (baseline/dil_wb.py) with the window layout of the family: r1da (stride 512), r1dao (stride 256); report logit = log-mean-exp over windows.   (OURS)
Same attack: at every step a whole benign block of at least 512 tokens is appended after the last call; 500 malware reports, 200 candidates per step, at most 32 steps. With stride 256 the windows that cannot change any more are those that
end inside the prefix before the append point (floor((A - 512) / 256) + 1 for a prefix of A >= 512 tokens), the window count is ceil((T - 512) / 256) + 1 capped at 127; everything else is dil_wb.py.

    python -m baseline.ap_wb_append --family r1dao --seed 0 --search <dir with r1dao/seed0.pt ...> --out out
    python -m baseline.ap_wb_append --plan --families r1da r1dao --seeds 0 1 2 --search ... --out out        # one process per GPU

500 April malware reports (default_rng(31).choice, as twolevel_attack.greedy); 200 candidate blocks per step (default_rng(41 + step)); at most 32 steps; a report stops when its best logit is at or below the clean 1% threshold of the model
and seed (unedited April benign), or when the part in front of the tail piece has reached the 32,768-token cap. The report logit of a candidate is computed exactly from the logits of the windows that cannot change any more
(fully before the append point; scored once) and the logits of the windows from the first changeable one on (scored for every candidate). Padded benign: the first k = 8, 16, 32 blocks chosen for malware report i are appended to the
i-th report of default_rng(32).choice(benign, 500), scored in full. Output wb_<family>_seed<k>.npz: raw / best [steps + 1, 500] logits, t1, sel, ben_ids, n_picked, nwin (windows at the end), ben_k<k>, active [steps + 1].
Checks: the unedited scores of the whole April set equal the stored April logits (tolerance 1e-4); the incremental score after the last pick of 20 attacked reports equals the score of the whole edited report (tolerance 1e-3).
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np

STEPS, N_CAND, N_WB, SEL_SEED, CAND_SEED, BEN_SEED, BLOCK_TOK = 32, 200, 500, 31, 41, 32, 512
BEN_K = (8, 16, 32)
TOL = 1e-4


def candidates(store, pool, pool_n, step):
    """200 blocks of benign calls (token arrays) of at least 512 tokens: uniform pool report, uniform start call, consecutive calls until 512 tokens; if the report ends first, a new uniform report and start"""
    rng = np.random.default_rng(CAND_SEED + step)
    out = []
    for _ in range(N_CAND):
        parts, tok = [], 0
        while tok < BLOCK_TOK:
            r = int(rng.integers(len(pool)))
            i = int(rng.integers(pool_n[r]))
            while i < pool_n[r] and tok < BLOCK_TOK:
                c = store.call(int(pool[r]), i)
                parts.append(c)
                tok += len(c)
                i += 1
        out.append(np.concatenate(parts))
    return out


def lse(z):
    z = np.asarray(z, dtype=np.float64)
    if len(z) == 0:
        return -np.inf
    m = z.max()
    return float(m + np.log(np.exp(z - m).sum()))


def run(a):
    import torch
    from baseline import callstore as CS, common as C, dil_inputs, gs_attack as GA, padtest, pe
    from baseline import ap_fam
    from baseline.ap_win import n_windows_s, windows_from_s
    from baseline.r1 import CHUNK, CUT, MAXW, report_max, score_windows
    from baseline.r1i import report_lme
    C.setup_nebula(require_patched=True)
    store, y_test, ntr, pool, pool_n = dil_inputs.load_inputs(a.store, a.tokens, a.ranking, a.split_dir)
    tokens = a.tokens or C.find_dir_with("all.npz")
    vocab = json.load(open(os.path.join(tokens, "variants", "bpe50k_fix", "vocab.json")))
    fam, seed, dev = a.family, a.seed, a.device
    m = pe.build_chunks(len(vocab), pe_mode="paper", pool_mode="attn")
    m.load_state_dict(torch.load(GA.find_file(fam, f"seed{seed}.pt", a.search), map_location="cpu", weights_only=True))
    m = m.to(dev).eval()
    stv = ap_fam.FAMS[fam][1]
    assert ap_fam.FAMS[fam][0] == "lme", fam
    wmax = 64 if stv == 512 else 127

    def pool_fn(z, counts):
        return report_lme(z, counts)

    def nfix(A):
        """number of windows that end inside a prefix of A tokens"""
        return 0 if A < CHUNK else min((A - CHUNK) // stv + 1, wmax)
    os.makedirs(a.out, exist_ok=True)

    def full_scores(toks_totals):
        Ws, counts = [], []
        for tok, total in toks_totals:
            w = windows_from_s(tok[:min(total, CUT)], total, stv)
            Ws.append(w)
            counts.append(len(w))
        z = score_windows(m, np.concatenate(Ws), dev, bs=2048)
        return pool_fn(z, np.asarray(counts)).astype(np.float64)

    # ---- unedited scores of all April reports: check and threshold
    if a.limit_test:
        y_test = y_test[:a.limit_test]
    n = len(y_test)
    z0 = np.zeros(n)
    for c0 in range(0, n, 512):
        z0[c0:c0 + 512] = full_scores([CS.build_fast(store, ntr + t, [], None, cut=CUT) for t in range(c0, min(c0 + 512, n))])
    ref = np.load(GA.find_file(fam, f"seed{seed}_april.npy", a.search)).astype(np.float64).reshape(-1)[:n]
    d0 = float(np.abs(ref - z0).max())
    if d0 >= TOL:
        open(os.path.join(a.out, "STOP.txt"), "a").write(f"{fam} seed {seed}: unedited scores differ from the stored April logits by {d0:.2e}\n")
        raise SystemExit("STOP: unedited check failed")
    t1 = padtest.thresholds(z0, y_test, 0.01)
    if a.smoke_thr is not None:
        t1 = a.smoke_thr                                                    # smoke test only: forces the greedy to pick blocks
    mal = np.where(y_test == 1)[0]
    sel = np.sort(np.random.default_rng(SEL_SEED).choice(mal, a.n_wb, replace=False))
    ben = np.where(y_test == 0)[0]
    ben_ids = np.random.default_rng(BEN_SEED).choice(ben, a.n_wb, replace=False)
    print(f"[{fam} seed {seed}] unedited check ok (max difference {d0:.2e}); threshold {t1:.4f}; {int((z0[sel] > t1).sum())} of {len(sel)} attacked reports flagged", flush=True)

    # ---- state of every attacked report: pre = tokens before the tail, zfix = logits of the windows completely inside pre
    pres, tails, zfix, picked = [], [], [], [[] for _ in sel]
    for t in sel:
        r = ntr + int(t)
        s0, nc = int(store.rep_seg[r]), store.n_calls(r)
        pre = np.asarray(store.seg_tok[int(store.seg_off[s0]):int(store.seg_off[s0 + nc + 1])])
        pres.append(pre)
        tails.append(np.asarray(store.tail(r)))
    def fixed_windows(pre, f0=0):
        f = nfix(len(pre))
        if f <= f0:
            return np.zeros(0)
        W = pre[np.arange(f0, f)[:, None] * stv + np.arange(CHUNK)[None, :]]
        return score_windows(m, W, dev, bs=2048).astype(np.float64)
    zfix = [fixed_windows(p) for p in pres]
    cur = z0[sel].copy()
    best = cur.copy()
    raws, bests, actives = [cur.copy()], [best.copy()], [int((best > t1).sum())]
    active = best > t1
    capped = np.array([len(p) >= CUT for p in pres])
    active &= ~capped
    t_start = time.time()
    for step in range(a.steps):
        idx = np.where(active)[0]
        if len(idx) == 0:
            raws.append(cur.copy()); bests.append(best.copy()); actives.append(0)
            continue
        cand = candidates(store, pool, pool_n, step)
        L = np.array([len(c) for c in cand], dtype=np.int64)
        B = np.zeros((N_CAND, int(L.max())), dtype=np.uint16)
        for k_, c in enumerate(cand):
            B[k_, :len(c)] = c
        new_cur = cur.copy()
        for g0 in range(0, len(idx), a.group):
            gi = idx[g0:g0 + a.group]
            Ws, meta = [], []
            for i in gi:
                pre, tail, zf = pres[i], tails[i], zfix[i]
                A, f = len(pre), len(zfix[i])
                p = A - f * stv
                seq_len = p + L + len(tail)                                      # per candidate
                nw = np.array([n_windows_s(f * stv + int(q), stv) for q in seq_len]) - f
                nw = np.maximum(nw, 1)
                nmax = int(nw.max())
                width = max((nmax - 1) * stv + CHUNK, p + B.shape[1] + len(tail)) + CHUNK
                M = np.zeros((N_CAND, width), dtype=np.uint16)
                M[:, :p] = pre[f * stv:]
                M[:, p:p + B.shape[1]] = B
                cols = (p + L)[:, None] + np.arange(len(tail))[None, :]
                M[np.arange(N_CAND)[:, None], cols] = tail[None, :]
                # candidate k keeps tokens up to the cap: tokens beyond (MAXW - f) windows are cut, columns after the end of a candidate are zero already
                M = M[:, np.arange(nmax)[:, None] * stv + np.arange(CHUNK)[None, :]]                     # [N_CAND, nmax, 512]
                keep = np.arange(nmax)[None, :] < nw[:, None]
                Ws.append(M[keep])
                meta.append((i, nw, f, zf))
            z_all = score_windows(m, np.concatenate(Ws), dev, bs=2048).astype(np.float64)
            pos = 0
            for (i, nw, f, zf), W in zip(meta, Ws):
                zc = z_all[pos:pos + len(W)]
                pos += len(W)
                starts = np.concatenate([[0], np.cumsum(nw)[:-1]])
                mx = np.maximum.reduceat(zc, starts)
                s_new = np.add.reduceat(np.exp(zc - np.repeat(mx, nw)), starts)
                lse_new = mx + np.log(s_new)
                lse_all = np.logaddexp(lse(zf), lse_new)
                val = lse_all - np.log(f + nw)
                c_star = int(np.argmin(val))
                new_cur[i] = val[c_star]
                picked[i].append(cand[c_star])
                # new fixed windows = those of the chosen candidate that lie completely inside the new prefix
                zc_star = zc[starts[c_star]:starts[c_star] + nw[c_star]]
                pre2 = np.concatenate([pres[i], cand[c_star]])
                f2 = nfix(len(pre2))
                add = f2 - f
                if add > 0:
                    zfix[i] = np.concatenate([zfix[i], zc_star[:add]])
                pres[i] = pre2[:CUT] if len(pre2) >= CUT else pre2
                if len(pre2) >= CUT:
                    capped[i] = True
        cur = new_cur
        best = np.minimum(best, cur)
        active = active & (best > t1) & ~capped
        raws.append(cur.copy()); bests.append(best.copy()); actives.append(int(active.sum()))
        print(f"[{fam} seed {seed}] step {step + 1}: active {int(active.sum())}, flagged@1% {float((best > t1).mean()):.3f}, capped {int(capped.sum())} ({time.time() - t_start:.0f}s)", flush=True)
    n_picked = np.array([len(p) for p in picked])
    # ---- exactness check: the final logit of a few attacked reports from a full scoring of the edited report
    chk_i = [i for i in range(len(sel)) if n_picked[i] > 0][:20]
    ex = []
    for i in chk_i:
        r = ntr + int(sel[i])
        edited, total = CS.build_fast(store, r, [], None, cut=CUT)
        s0, nc = int(store.rep_seg[r]), store.n_calls(r)
        parts = [np.asarray(store.seg_tok[int(store.seg_off[s0]):int(store.seg_off[s0 + nc + 1])])] + picked[i] + [np.asarray(store.tail(r))]
        full = np.concatenate(parts)
        tok = np.zeros(CUT, dtype=np.uint16)
        tok[:min(len(full), CUT)] = full[:CUT]
        ex.append((i, tok, len(full)))
    zfull = full_scores([(t_, tt) for _, t_, tt in ex]) if ex else np.zeros(0)
    # the report logit after ALL picked blocks (not the best one): raws[-1] only for reports that were still active at the end or stopped; compare with the logit at the step each stopped
    last_step = {}
    for i, _, _ in ex:
        last_step[i] = n_picked[i]
    diffs = [float(abs(zfull[k] - raws[last_step[i]][i])) for k, (i, _, _) in enumerate(ex)]
    dmax = max(diffs) if diffs else 0.0
    print(f"[{fam} seed {seed}] exactness: full scoring of the edited report vs the incremental score, max difference {dmax:.2e} over {len(ex)} reports", flush=True)
    if dmax >= 1e-3:
        open(os.path.join(a.out, "STOP.txt"), "a").write(f"{fam} seed {seed}: incremental score differs from full scoring by {dmax:.2e}\n")
        raise SystemExit("STOP: exactness check failed")
    # ---- padded benign
    outd = {}
    for k in BEN_K:
        items = []
        for i in range(len(sel)):
            r = ntr + int(ben_ids[i])
            s0, nc = int(store.rep_seg[r]), store.n_calls(r)
            full = np.concatenate([np.asarray(store.seg_tok[int(store.seg_off[s0]):int(store.seg_off[s0 + nc + 1])])] + picked[i][:k] + [np.asarray(store.tail(r))])
            tok = np.zeros(CUT, dtype=np.uint16)
            tok[:min(len(full), CUT)] = full[:CUT]
            items.append((tok, len(full)))
        outd[f"ben_k{k}"] = np.concatenate([full_scores(items[j:j + 100]) for j in range(0, len(items), 100)]).astype(np.float32)
    nwin = np.array([n_windows_s(len(pres[i]) + len(tails[i]), stv) for i in range(len(sel))])
    np.savez_compressed(os.path.join(a.out, f"wb_{fam}_seed{seed}.npz"), raw=np.array(raws, dtype=np.float32), best=np.array(bests, dtype=np.float32), t1=t1, sel=sel, ben_ids=ben_ids, n_picked=n_picked,
                        active=np.array(actives), capped=capped, nwin=nwin, z0=z0[sel].astype(np.float32), unedited_check_max_diff=d0, exactness_max_diff=dmax, **outd)
    print("done", fam, seed, flush=True)


def plan(a):
    import torch
    n_gpu = max(1, torch.cuda.device_count())
    jobs = [(f, s) for s in a.seeds for f in a.families if not os.path.exists(os.path.join(a.out, f"wb_{f}_seed{s}.npz"))]
    running, t0 = {}, time.time()
    os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
    while jobs or running:
        for g in range(n_gpu):
            if g not in running and jobs:
                f, s = jobs.pop(0)
                log = open(os.path.join(a.out, "logs", f"wb_{f}_seed{s}.log"), "a")
                cmd = [sys.executable, "-m", "baseline.ap_wb_append", "--family", f, "--seed", str(s), "--search", a.search, "--out", a.out, "--device", a.device, "--steps", str(a.steps), "--n-wb", str(a.n_wb), "--group", str(a.group)]
                running[g] = (subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), f"{f} seed {s}", log)
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: started {f} seed {s}", flush=True)
        for g, (p, name, log) in list(running.items()):
            if p.poll() is not None:
                log.close()
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: {name} exited with {p.returncode}", flush=True)
                print("".join(open(log.name).readlines()[-3:])[-500:], flush=True)
                if p.returncode:
                    for q, _, _ in running.values():
                        if q.poll() is None:
                            q.terminate()
                    raise SystemExit(f"{name} failed")
                del running[g]
        time.sleep(10)
    print(f"all white-box runs finished in {(time.time() - t0) / 60:.1f} min", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", default="r1dao", choices=["r1da", "r1dao", "r1d"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--families", nargs="*", default=["r1da", "r1dao"])
    ap.add_argument("--seeds", type=int, nargs="*", default=[0, 1, 2])
    ap.add_argument("--search", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--store", default=None)
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--ranking", default=None)
    ap.add_argument("--split-dir", default=None)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--steps", type=int, default=STEPS)
    ap.add_argument("--n-wb", type=int, default=N_WB)
    ap.add_argument("--group", type=int, default=16)
    ap.add_argument("--smoke-thr", type=float, default=None)
    ap.add_argument("--limit-test", type=int, default=0, help="smoke test only")
    a = ap.parse_args()
    return plan(a) if a.plan else run(a)


if __name__ == "__main__":
    main()
