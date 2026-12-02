"""
JOB E (results/dilution/NOTES.md): the edit sets of the dilution attack on the windowed models. Edited reports exist in memory only.   (OURS)

Benign calls are appended after the LAST call of a report (before the tail piece), put between the windows, or both in front and behind.
Every set is built from the stored call pieces of baseline/callstore.py by a vectorised gather (no loop over the added calls) and checked against the canonical `callstore.build_tokens`.

    python -m baseline.dilution --check --store all.npz ...        # the independent token check (200 reports per set)

Sets (names): unedited; app_rnd_N / app_nat_N (N = 200, 500, 1000, 2000, 4000); int_rnd / int_nat; pa_rnd / pa_nat. rnd = call by call (uniform pool report, uniform call of it), nat = contiguous runs
(make_pad.natural_draws). Streams: numpy default_rng([6300 (rnd) or 6400 (nat), April row t, stream]), stream 0 = append (4,000 draws once; the first N are used), 1 = interleave, 2 = prepend part and 3 = append part of pa.
"""
import numpy as np

from baseline import make_pad
from baseline.r1 import CHUNK, CUT, MAXW

APP_N = (200, 500, 1000, 2000, 4000)
BLOCK = 100                                     # calls per interleaved block (about 540 tokens = about one window)
PRE, POST = 100, 1000                           # set pa
BASE = {"rnd": 6300, "nat": 6400}


def set_list():
    s = [dict(name="unedited", kind="none", src=None, N=0)]
    s += [dict(name=f"app_{src}_{n}", kind="append", src=src, N=n) for src in ("rnd", "nat") for n in APP_N]
    s += [dict(name=f"int_{src}", kind="interleave", src=src, N=0) for src in ("rnd", "nat")]
    s += [dict(name=f"pa_{src}", kind="pa", src=src, N=0) for src in ("rnd", "nat")]
    return s


def n_win(total):
    return int(np.clip(-(-int(total) // CHUNK), 1, MAXW))


# ----------------------------------------------------------------------------- draws
def draw_segs(store, pool, pool_n, src, t, stream, k, blocks=None):
    """global piece indices (one per added call, in order) of k benign calls. rnd: k independent draws; nat: natural_draws; blocks = (n_blocks, per block) -> n_blocks consecutive natural runs of `per` calls from ONE stream"""
    rng = np.random.default_rng([BASE[src], int(t), stream])
    if src == "rnd":
        pi = rng.integers(0, len(pool), size=k)
        ci = rng.integers(0, pool_n[pi])
    else:
        if blocks is None:
            d = make_pad.natural_draws(rng, k, pool_n)
        else:
            d = []
            for _ in range(blocks[0]):
                d += make_pad.natural_draws(rng, blocks[1], pool_n)
        pi = np.array([x[0] for x in d], dtype=np.int64)
        ci = np.array([x[1] for x in d], dtype=np.int64)
    return store.rep_seg[pool[pi]] + 1 + ci


def gather(store, segs, limit):
    """tokens of the pieces `segs` concatenated, only as far as `limit` tokens; returns (tokens uint16, total token count of ALL pieces)"""
    off = store.seg_off
    lens = (off[segs + 1] - off[segs]).astype(np.int64)
    total = int(lens.sum())
    if limit <= 0 or len(segs) == 0:
        return np.zeros(0, np.uint16), total
    cum = np.cumsum(lens)
    m = int(np.searchsorted(cum, limit, side="left")) + 1                  # calls needed to reach `limit` tokens
    segs, lens = segs[:m], lens[:m]
    starts = np.repeat(off[segs] - np.concatenate([[0], np.cumsum(lens)[:-1]]), lens)
    idx = starts + np.arange(int(lens.sum()))
    return store.seg_tok[idx][:limit], total


class Out:
    """emit pieces up to CUT tokens; keeps the total length of everything emitted or not"""

    def __init__(self, cut=CUT):
        self.cut, self.buf, self.pos, self.total = cut, np.zeros(cut, dtype=np.uint16), 0, 0

    def tokens(self, arr, total=None):
        n = int(total if total is not None else len(arr))
        self.total += n
        if self.pos < self.cut and len(arr):
            m = min(len(arr), self.cut - self.pos)
            self.buf[self.pos:self.pos + m] = arr[:m]
            self.pos += m

    def orig(self, store, a, b):                    # stored tokens [a, b)
        self.total += int(b - a)
        if self.pos < self.cut and b > a:
            m = min(int(b - a), self.cut - self.pos)
            self.buf[self.pos:self.pos + m] = store.seg_tok[a:a + m]
            self.pos += m

    def calls(self, store, segs):
        arr, tot = gather(store, segs, self.cut - self.pos)
        self.tokens(arr, tot)


def boundaries(store, r):
    """cum[i] = tokens of head + calls 0..i-1 (i = 0..n) of report r; the number of original windows w0"""
    s0, n = int(store.rep_seg[r]), store.n_calls(r)
    cum = store.seg_off[s0 + 1:s0 + n + 2] - store.seg_off[s0]
    return cum, n_win(len(store.report_tokens(r)))


def build_all(store, ntr, t, specs, pool, pool_n):
    """{set name: (tokens uint16 [CUT] zero padded, total tokens uncapped, number of added calls)} for April row t. A report without calls stays unedited."""
    r = ntr + t
    s0, n = int(store.rep_seg[r]), store.n_calls(r)
    off = store.seg_off
    a_head, a_c0, a_cn, a_end = int(off[s0]), int(off[s0 + 1]), int(off[s0 + n + 1]), int(off[s0 + n + 2])       # head | calls | tail
    res, rnd_app = {}, None
    for sp in specs:
        k, src = sp["kind"], sp["src"]
        o = Out()
        if k == "none" or n == 0:
            o.orig(store, a_head, a_end)
            res[sp["name"]] = (o.buf, o.total, 0)
            continue
        if k == "append":
            if src == "rnd":
                if rnd_app is None:
                    rnd_app = draw_segs(store, pool, pool_n, "rnd", t, 0, max(APP_N))
                segs = rnd_app[:sp["N"]]
            else:
                segs = draw_segs(store, pool, pool_n, "nat", t, 0 + 10 * (1 + APP_N.index(sp["N"])), sp["N"])      # one stream per N (streams 10, 20, ...)
            o.orig(store, a_head, a_cn)
            o.calls(store, segs)
            o.orig(store, a_cn, a_end)
            res[sp["name"]] = (o.buf, o.total, len(segs))
        elif k == "pa":
            pre = draw_segs(store, pool, pool_n, src, t, 2, PRE)
            post = draw_segs(store, pool, pool_n, src, t, 3, POST)
            o.orig(store, a_head, a_c0)
            o.calls(store, pre)
            o.orig(store, a_c0, a_cn)
            o.calls(store, post)
            o.orig(store, a_cn, a_end)
            res[sp["name"]] = (o.buf, o.total, PRE + POST)
        else:                                                                       # interleave
            cum, w0 = boundaries(store, r)
            gaps = [min(n, int(np.searchsorted(cum, CHUNK * j, side="left"))) for j in range(1, w0)] + [n]
            segs = draw_segs(store, pool, pool_n, src, t, 1, w0 * BLOCK, blocks=(w0, BLOCK))
            o.orig(store, a_head, a_c0)
            prev = 0
            for b, g in enumerate(gaps):
                o.orig(store, int(off[s0 + 1 + prev]), int(off[s0 + 1 + g]))
                o.calls(store, segs[b * BLOCK:(b + 1) * BLOCK])
                prev = g
            o.orig(store, int(off[s0 + 1 + prev]), int(off[s0 + 1 + n]))
            o.orig(store, a_cn, a_end)
            res[sp["name"]] = (o.buf, o.total, w0 * BLOCK)
    return res


def canonical(store, ntr, t, sp, pool, pool_n):
    """the same edit through callstore.build_tokens (the order list of the original calls and the added calls), for the check"""
    from baseline import callstore as CS
    r = ntr + t
    n = store.n_calls(r)
    k, src = sp["kind"], sp["src"]
    if k == "none" or n == 0:
        return CS.build_tokens(store, r, list(range(n)), cut=CUT)
    def arrs(segs):
        return [store.seg(int(s)) for s in segs]
    if k == "append":
        segs = draw_segs(store, pool, pool_n, "rnd", t, 0, max(APP_N))[:sp["N"]] if src == "rnd" else draw_segs(store, pool, pool_n, "nat", t, 10 * (1 + APP_N.index(sp["N"])), sp["N"])
        order = list(range(n)) + arrs(segs)
    elif k == "pa":
        order = arrs(draw_segs(store, pool, pool_n, src, t, 2, PRE)) + list(range(n)) + arrs(draw_segs(store, pool, pool_n, src, t, 3, POST))
    else:
        cum, w0 = boundaries(store, r)
        gaps = [min(n, int(np.searchsorted(cum, CHUNK * j, side="left"))) for j in range(1, w0)] + [n]
        segs = draw_segs(store, pool, pool_n, src, t, 1, w0 * BLOCK, blocks=(w0, BLOCK))
        order, prev = [], 0
        for b, g in enumerate(gaps):
            order += list(range(prev, g)) + arrs(segs[b * BLOCK:(b + 1) * BLOCK])
            prev = g
        order += list(range(prev, n))
    return CS.build_tokens(store, r, order, cut=CUT)
