"""
JOB F (results/append_padding/NOTES.md section 3): the validation sets (clean, R20, R100, A200, A1000, IL) of a January fold, built in memory from the call store, and their scoring for one model (scores only).   (OURS)

Edited reports exist in memory only. Sets (every validation report of the fold, malware and benign alike; pool = the benign reports with >= 1 call of the fold's TRAINING part):
    R20, R100   prepend 20 / 100 pool calls, default_rng([8200, row]), per call a uniform pool report, then a uniform call of it (the draws of baseline/r1.val_robust_windows / inmem_pad.val_robust_set)
    A200, A1000 append 200 / 1,000 pool calls after the last call: default_rng([8300, row]), integers(0, |pool|, 1000) then integers(0, n_calls of that pool report); A200 = the first 200 (nested)
    IL          Job E interleave: blocks of 100 pool calls at the first call boundary at or after the start of every ORIGINAL 512-window j = 1 .. w0 - 1 and one block after the last call; default_rng([8400, row]) draws 100 w0 calls
A report without calls stays unedited in A and IL (as the Job E sets); R20 / R100 edit it too (as the stored R20 / R100 of the earlier jobs).
"""
import numpy as np

from baseline import callstore as CS
from baseline.ap_win import windows_from_s
from baseline.r1 import CHUNK, CUT

SETS = ("clean", "R20", "R100", "A200", "A1000", "IL")
BLOCK = 100


def _draw_calls(store, rng, pool_rows, pool_n, k, interleaved):
    """k pool calls (token arrays). interleaved=True: one (report, call) pair after the other from the generator (the old R20 / R100 draw); False: all report indices first, then all call indices (A / IL)"""
    if interleaved:
        out = []
        for _ in range(k):
            pr = int(rng.integers(len(pool_rows)))
            out.append(store.call(int(pool_rows[pr]), int(rng.integers(pool_n[pr]))))
        return out
    pi = rng.integers(0, len(pool_rows), size=k)
    ci = rng.integers(0, pool_n[pi])
    return [store.call(int(pool_rows[p]), int(c)) for p, c in zip(pi, ci)]


def il_gaps(store, r):
    """gaps of the interleave set (the boundaries of Job E): w0 gaps, the last = n_calls; and w0"""
    from baseline import dilution as D
    n = store.n_calls(r)
    cum, w0 = D.boundaries(store, r)
    return [min(n, int(np.searchsorted(cum, CHUNK * j, side="left"))) for j in range(1, w0)] + [n], w0


def build_row_sets(store, r, pool_rows, pool_n, names=SETS):
    """{set: (tokens uint16 [min(total, CUT)], total tokens uncapped, number of added calls)} of report r"""
    n = store.n_calls(r)
    res = {}

    def put(name, added, gaps):
        tok, total = CS.build_fast(store, r, added, gaps, cut=CUT)
        res[name] = (tok[:min(total, CUT)].copy(), int(total), len(added))
    if "clean" in names:
        put("clean", [], None)
    for k in (20, 100):
        if f"R{k}" in names:
            put(f"R{k}", _draw_calls(store, np.random.default_rng([8200, r]), pool_rows, pool_n, k, True), None)
    if "A200" in names or "A1000" in names:
        if n == 0:
            for nm in ("A200", "A1000"):
                if nm in names:
                    put(nm, [], None)
        else:
            added = _draw_calls(store, np.random.default_rng([8300, r]), pool_rows, pool_n, 1000, False)
            for nm, k in (("A200", 200), ("A1000", 1000)):
                if nm in names:
                    put(nm, added[:k], np.full(k, n, dtype=np.int64))
    if "IL" in names:
        if n == 0:
            put("IL", [], None)
        else:
            gaps, w0 = il_gaps(store, r)
            added = _draw_calls(store, np.random.default_rng([8400, r]), pool_rows, pool_n, BLOCK * w0, False)
            put("IL", added, np.repeat(np.asarray(gaps, dtype=np.int64), BLOCK))
    return res


def build_val_sets(store, val, pool_rows, pool_n, names=SETS):
    """{set: dict(tok=[arrays], total=int64 [n], added=int64 [n])} over the validation rows `val`"""
    out = {nm: dict(tok=[], total=[], added=[]) for nm in names}
    for r in val:
        res = build_row_sets(store, int(r), pool_rows, pool_n, names)
        for nm in names:
            t, tot, na = res[nm]
            out[nm]["tok"].append(t)
            out[nm]["total"].append(tot)
            out[nm]["added"].append(na)
    for nm in names:
        out[nm]["total"] = np.asarray(out[nm]["total"], dtype=np.int64)
        out[nm]["added"] = np.asarray(out[nm]["added"], dtype=np.int64)
    return out


def score_sets(model, kind, sets, dev, stride=CHUNK, chunk=256, bs=2048):
    """report logits of every set for one model. kind: 'first' (M3: the first 512 tokens only) or 'lme' (log-mean-exp over the windows of `stride`). Identical windows inside a chunk are scored once.
    Returns ({set: float32 [n]}, stats dict)"""
    from baseline.r1 import score_windows
    from baseline.r1i import report_lme
    names = list(sets)
    n = len(sets[names[0]]["tok"])
    res = {nm: np.zeros(n, dtype=np.float32) for nm in names}
    n_all = n_uniq = 0
    for c0 in range(0, n, chunk):
        c1 = min(c0 + chunk, n)
        keys, uniq, ids, counts = {}, [], [], []
        for nm in names:
            for i in range(c0, c1):
                tok, total = sets[nm]["tok"][i], int(sets[nm]["total"][i])
                w = windows_from_s(tok, total, stride)[:1] if kind == "first" else windows_from_s(tok, total, stride)
                ix = np.empty(len(w), dtype=np.int64)
                for j in range(len(w)):
                    b = w[j].tobytes()
                    u = keys.get(b)
                    if u is None:
                        u = keys[b] = len(uniq)
                        uniq.append(w[j])
                    ix[j] = u
                ids.append(ix)
                counts.append(len(w))
        Wu = np.stack(uniq)
        z = score_windows(model, Wu, dev, bs=bs)[np.concatenate(ids)]
        counts = np.asarray(counts)
        n_all += int(counts.sum())
        n_uniq += len(Wu)
        rep = z if kind == "first" else report_lme(z, counts)
        rep = rep.reshape(len(names), c1 - c0)
        for a, nm in enumerate(names):
            res[nm][c0:c1] = rep[a]
    return res, {"windows_total": int(n_all), "windows_scored": int(n_uniq)}


def set_record(zs, yv, thr):
    """detection (malware above thr) and padded-benign FPR of every non-clean set"""
    rec = {}
    for nm, z in zs.items():
        if nm == "clean":
            continue
        rec[nm] = {"det": float((z[yv == 1] > thr).mean()), "fpr": float((z[yv == 0] > thr).mean())}
    return rec
