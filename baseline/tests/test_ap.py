"""tests of baseline/make_pad.plan_train_row_append, baseline/ap_win.py (stride windows, epoch builder) and baseline/ap_sets.py (validation sets) on a tiny synthetic call store (CPU)"""
import numpy as np
import pytest

from baseline import ap_sets, ap_win, callstore as CS, make_pad, r1


def tiny_store(n_rep=12, seed=0):
    """reports with head, 1-60 calls of 3-12 tokens each, tail; pieces in the callstore layout"""
    rg = np.random.default_rng(seed)
    toks, lens, nseg = [], [], []
    for _ in range(n_rep):
        nc = int(rg.integers(0, 61))
        L = [int(rg.integers(2, 6))] + [int(rg.integers(3, 13)) for _ in range(nc)] + [int(rg.integers(2, 5))]
        for l in L:
            toks.append(rg.integers(1, 50000, size=l).astype(np.uint16))
        lens += L
        nseg.append(len(L))
    return CS.CallStore(np.concatenate(toks), np.concatenate([[0], np.cumsum(lens)]).astype(np.int64), np.concatenate([[0], np.cumsum(nseg)]).astype(np.int64), np.zeros(len(lens), dtype=np.int32), ["x"])


def test_plan_append_modes_and_gaps():
    pool_n = np.array([5, 7, 3])
    modes, none = {"prepend": 0, "insert": 0, "append": 0}, 0
    for row in range(3000):
        p = make_pad.plan_train_row_append(row, 0, 1, 20, pool_n)
        if p is None:
            none += 1
            continue
        modes[p["mode"]] += 1
        assert 1 <= p["k"] <= 50 and len(p["draws"]) == p["k"]
        if p["mode"] == "append":
            assert (p["gaps"] == 20).all() and len(p["gaps"]) == p["k"]
        elif p["mode"] == "insert":
            assert (np.diff(p["gaps"]) >= 0).all() and p["gaps"].min() >= 0 and p["gaps"].max() <= 20
        else:
            assert p["gaps"] is None
    assert abs(none / 3000 - 0.5) < 0.03
    tot = sum(modes.values())
    for m in modes.values():
        assert abs(m / tot - 1 / 3) < 0.04
    assert make_pad.plan_train_row_append(1, 0, 1, 0, pool_n) is None                      # no calls: never edited
    a, b = make_pad.plan_train_row_append(5, 1, 2, 20, pool_n), make_pad.plan_train_row_append(5, 1, 2, 20, pool_n)
    assert (a is None and b is None) or (a["draws"] == b["draws"] and a["mode"] == b["mode"])


def test_append_position_equals_canonical_build_tokens():
    st = tiny_store()
    pool_rows = np.array([0, 1, 2, 3])
    pool_rows = np.array([r for r in pool_rows if st.n_calls(int(r)) > 0])
    pool_n = np.array([st.n_calls(int(r)) for r in pool_rows])
    n_app = 0
    for r in range(4, 12):
        n = st.n_calls(r)
        for seed in range(6):
            p = make_pad.plan_train_row_append(r, seed, 1, n, pool_n)
            if p is None or p["mode"] != "append":
                continue
            added = [st.call(int(pool_rows[a]), int(c)) for a, c in p["draws"]]
            tok, total = CS.build_fast(st, r, added, p["gaps"], cut=r1.CUT)
            ref, rtot = CS.build_tokens(st, r, list(range(n)) + added, cut=r1.CUT)
            assert total == rtot == len(st.report_tokens(r)) + sum(len(a) for a in added)
            assert np.array_equal(tok, ref)
            n_app += 1
    assert n_app > 0


def test_stride_windows():
    rg = np.random.default_rng(0)
    for T in [1, 511, 512, 513, 700, 1024, 1025, 5000, 32768, 40000]:
        tok = rg.integers(1, 5000, size=min(T, 32768)).astype(np.uint16)
        w5, w2 = ap_win.windows_from_s(tok, T, 512), ap_win.windows_from_s(tok, T, 256)
        assert np.array_equal(w5, r1.windows_from(tok, T))
        Te = min(T, 32768)
        assert len(w2) == (1 if Te <= 512 else -(-(Te - 512) // 256) + 1) == ap_win.n_windows_s(T, 256)
        assert len(w2) <= 127
        flat = np.zeros((len(w2) - 1) * 256 + 512, dtype=np.uint16)
        flat[:Te] = tok[:Te]
        for j in range(len(w2)):
            assert np.array_equal(w2[j], flat[256 * j:256 * j + 512])
        assert (w2[::2][:, :256] == w5[:len(w2[::2])][:, :256]).all() if len(w2[::2]) <= len(w5) else True
    assert ap_win.n_windows_s(10 ** 6, 256) == 127 and ap_win.n_windows_s(10 ** 6, 512) == 64


def test_epoch_builder_ref_equals_r1_build_epoch():
    st = tiny_store(30, 3)
    trn = np.arange(10, 30)
    pool_rows = np.array([r for r in range(10) if st.n_calls(r) > 0])
    pool_n = np.array([st.n_calls(int(r)) for r in pool_rows])
    W0, o0 = r1.build_epoch(st, trn, 0, 1, pool_rows, pool_n)
    W1, o1, modes = ap_win.build_epoch_ap(st, trn, 0, 1, pool_rows, pool_n, "ref", 512)
    assert np.array_equal(W0, W1) and np.array_equal(o0, o1) and modes["append"] == 0
    W2, o2, m2 = ap_win.build_epoch_ap(st, trn, 0, 1, pool_rows, pool_n, "append", 256)
    assert (o2 >= 0).all() and len(np.unique(o2)) == len(trn)
    f, _ = ap_win.first_windows_epoch(st, trn, 0, 1, pool_rows, pool_n, "ref")
    first = np.concatenate([[0], np.cumsum(np.bincount(o0, minlength=len(trn)))[:-1]])
    assert np.array_equal(f, W0[first].astype(np.int32))


def test_validation_sets_match_old_r_sets_and_canonical():
    st = tiny_store(30, 4)
    pool_rows = np.array([r for r in range(10) if st.n_calls(r) > 0])
    pool_n = np.array([st.n_calls(int(r)) for r in pool_rows])
    val = np.arange(10, 30)
    y_all = np.zeros(30, dtype=int)
    y_all[10:30:2] = 1
    sets = ap_sets.build_val_sets(st, val, pool_rows, pool_n)
    # R20 / R100 of the malware reports = the windows of baseline/r1.val_robust_windows
    for k in (20, 100):
        Wr, cr = r1.val_robust_windows(st, y_all, val, pool_rows, k)
        mal = [i for i, r in enumerate(val) if y_all[r] == 1]
        Wn = np.concatenate([ap_win.windows_from_s(sets[f"R{k}"]["tok"][i], sets[f"R{k}"]["total"][i], 512) for i in mal])
        assert np.array_equal(Wn, Wr) and np.array_equal(cr, [len(ap_win.windows_from_s(sets[f"R{k}"]["tok"][i], sets[f"R{k}"]["total"][i], 512)) for i in mal])
    for i, r in enumerate(val):
        r = int(r)
        n = st.n_calls(r)
        orig = len(st.report_tokens(r))
        assert sets["clean"]["total"][i] == orig
        for nm in ("R20", "R100", "A200", "A1000", "IL"):
            tot, na = sets[nm]["total"][i], sets[nm]["added"][i]
            assert tot >= orig and (na == 0) == (tot == orig)
        if n:
            assert sets["A200"]["added"][i] == 200 and sets["A1000"]["added"][i] == 1000
            # canonical concatenation: original calls, then the drawn calls
            rng = np.random.default_rng([8300, r])
            pi = rng.integers(0, len(pool_rows), size=1000)
            ci = rng.integers(0, pool_n[pi])
            added = [st.call(int(pool_rows[p]), int(c)) for p, c in zip(pi, ci)]
            ref, rtot = CS.build_tokens(st, r, list(range(n)) + added, cut=r1.CUT)
            assert rtot == sets["A1000"]["total"][i] == orig + sum(len(a) for a in added)
            assert np.array_equal(ref[:len(sets["A1000"]["tok"][i])], sets["A1000"]["tok"][i])
            # IL canonical
            gaps, w0 = ap_sets.il_gaps(st, r)
            rng = np.random.default_rng([8400, r])
            pi = rng.integers(0, len(pool_rows), size=100 * w0)
            ci = rng.integers(0, pool_n[pi])
            segs = [st.call(int(pool_rows[p]), int(c)) for p, c in zip(pi, ci)]
            order, prev = [], 0
            for b, g in enumerate(gaps):
                order += list(range(prev, g)) + segs[b * 100:(b + 1) * 100]
                prev = g
            order += list(range(prev, n))
            ref, rtot = CS.build_tokens(st, r, order, cut=r1.CUT)
            assert rtot == sets["IL"]["total"][i] == orig + sum(len(a) for a in segs)
            assert np.array_equal(ref[:len(sets["IL"]["tok"][i])], sets["IL"]["tok"][i])


def test_score_sets_dedupe_and_first():
    torch = pytest.importorskip("torch")
    st = tiny_store(20, 5)
    pool_rows = np.array([r for r in range(8) if st.n_calls(r) > 0])
    pool_n = np.array([st.n_calls(int(r)) for r in pool_rows])
    sets = ap_sets.build_val_sets(st, np.arange(8, 20), pool_rows, pool_n, names=("clean", "A200", "IL"))

    class Stub(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.lin = torch.nn.Linear(1, 1)

        def forward(self, x):
            return ((x.float() % 7).sum(1, keepdim=True) / 512.0)
    m = Stub()
    zl, _ = ap_sets.score_sets(m, "lme", sets, "cpu", 512, chunk=5)
    zf, _ = ap_sets.score_sets(m, "first", sets, "cpu", 512, chunk=5)
    from baseline.r1i import report_lme
    for nm in sets:
        for i in range(12):
            w = ap_win.windows_from_s(sets[nm]["tok"][i], sets[nm]["total"][i], 512)
            z = r1.score_windows(m, w, "cpu")
            assert np.allclose(zl[nm][i], report_lme(z, np.array([len(w)]))[0], atol=1e-5)
            assert np.allclose(zf[nm][i], z[0], atol=1e-5)
