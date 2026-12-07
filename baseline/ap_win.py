"""
JOB F (results/append_padding/NOTES.md sections 2 and 3): windows with a stride (512 = as baseline/r1.py, 256 = overlapping windows of R1d-AO) and the epoch builder with the append-inclusive padding plan.   (OURS; builds on baseline/r1.py, not changed)

Windows of a token sequence of T tokens (T = min(total, CUT = 32,768)), window j = tokens [stride j, stride j + 512), the last one zero-padded:
    stride 512: n = clip(ceil(T / 512), 1, 64)                    (the windows of r1.py, bit for bit)
    stride 256: n = 1 if T <= 512 else ceil((T - 512) / 256) + 1  (at most 127 within the cap)
"""
import numpy as np

from baseline.r1 import CHUNK, CUT, MAXW


def n_windows_s(total, stride=CHUNK):
    t = min(int(total), CUT)
    if stride == CHUNK:
        return int(np.clip(-(-t // CHUNK), 1, MAXW))
    assert stride in (128, 256), stride
    return 1 if t <= CHUNK else -(-(t - CHUNK) // stride) + 1


def windows_from_s(tokens, total, stride=CHUNK):
    """uint16 [n, 512] windows of a token sequence (zero padded at the end). tokens may be longer than the cap or shorter than `total` only if they hold the first min(total, CUT) tokens."""
    n = n_windows_s(total, stride)
    t = min(int(total), CUT, len(tokens))
    buf = np.zeros((n - 1) * stride + CHUNK, dtype=np.uint16)
    buf[:t] = tokens[:t]
    if stride == CHUNK:
        return buf.reshape(n, CHUNK)
    idx = np.arange(n)[:, None] * stride + np.arange(CHUNK)[None, :]
    return buf[idx]


def report_windows_s(store, r, stride=CHUNK):
    t = store.report_tokens(int(r))
    return windows_from_s(t, len(t), stride)


def edited_windows_s(store, r, added, gaps=None, stride=CHUNK):
    from baseline import callstore as CS
    tok, total = CS.build_fast(store, int(r), added, gaps, cut=CUT)
    return windows_from_s(tok, total, stride), int(total)


def windows_of_rows_s(store, rows, stride=CHUNK):
    Ws, counts = [], []
    for r in rows:
        w = report_windows_s(store, int(r), stride)
        Ws.append(w)
        counts.append(len(w))
    return np.concatenate(Ws), np.asarray(counts)


def build_epoch_ap(store, trn, seed, epoch, pool_rows, pool_n, plan_kind="ref", stride=CHUNK, p_pad=0.5):
    """windows [N, 512] uint16 and owner [N] (position in `trn`) of one epoch. plan_kind 'ref': make_pad.plan_train_row (stream 7000, prepend / insert 50/50, the references); 'append': make_pad.plan_train_row_append
    (stream 7500, prepend / insert / append 1/3 each). Padding is applied to the call list of the whole report, then the report is cut into windows of `stride`."""
    from baseline import make_pad
    Ws, owner, modes = [], [], {"none": 0, "prepend": 0, "insert": 0, "append": 0}
    for i, r in enumerate(trn):
        r = int(r)
        n = store.n_calls(r)
        plan = make_pad.plan_train_row(r, seed, epoch, n, pool_n, 7000, p_pad) if plan_kind == "ref" else make_pad.plan_train_row_append(r, seed, epoch, n, pool_n, 7500, p_pad)
        if plan is None:
            w = report_windows_s(store, r, stride)
            modes["none"] += 1
        else:
            added = [store.call(int(pool_rows[pr]), int(c)) for pr, c in plan["draws"]]
            w, _ = edited_windows_s(store, r, added, plan["gaps"] if plan["mode"] != "prepend" else None, stride)
            modes[plan["mode"]] += 1
        Ws.append(w)
        owner.append(np.full(len(w), i, dtype=np.int32))
    return np.concatenate(Ws), np.concatenate(owner), modes


def first_windows_epoch(store, trn, seed, epoch, pool_rows, pool_n, plan_kind="ref", p_pad=0.5):
    """the first 512-token row of every padded training report (M3 / M3-A): [N, 512] int32"""
    from baseline import callstore as CS, make_pad
    out = np.zeros((len(trn), CHUNK), dtype=np.int32)
    modes = {"none": 0, "prepend": 0, "insert": 0, "append": 0}
    for i, r in enumerate(trn):
        r = int(r)
        n = store.n_calls(r)
        plan = make_pad.plan_train_row(r, seed, epoch, n, pool_n, 7000, p_pad) if plan_kind == "ref" else make_pad.plan_train_row_append(r, seed, epoch, n, pool_n, 7500, p_pad)
        if plan is None:
            t = store.report_tokens(r)[:CHUNK]
            out[i, :len(t)] = t
            modes["none"] += 1
        else:
            added = [store.call(int(pool_rows[pr]), int(c)) for pr, c in plan["draws"]]
            tok, _ = CS.build_fast(store, r, added, plan["gaps"] if plan["mode"] != "prepend" else None, cut=CHUNK)
            out[i] = tok
            modes[plan["mode"]] += 1
    return out, modes
