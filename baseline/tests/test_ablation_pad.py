"""tests of the ablation code (results/groupsplit/ablations): natural-order padding plans and mean pooling"""
import numpy as np
import pytest

from baseline import make_pad as MP


def pool_sizes(seed=0, n=300, lo=1, hi=400):
    return np.random.default_rng(seed).integers(lo, hi, n)


def test_natural_plan_has_the_same_first_draws_as_the_call_plan():
    pn = pool_sizes()
    same = 0
    for row in range(3000):
        n_apis = int(np.random.default_rng(row).integers(0, 600))
        a = MP.plan_train_row(row, 3, 2, n_apis, pn)
        b = MP.plan_train_row_natural(row, 3, 2, n_apis, pn)
        assert (a is None) == (b is None)
        if a is not None:
            assert a["mode"] == b["mode"] and a["k"] == b["k"] and len(b["draws"]) == b["k"]
            same += 1
    assert 1200 < same < 1800                                                   # about half the reports (p 0.5, and those with at least one call)


def test_natural_runs_are_contiguous_and_inside_the_report():
    pn = pool_sizes()
    for row in range(2000):
        pl = MP.plan_train_row_natural(row, 0, 1, 50, pn)
        if pl is None:
            continue
        runs, cur = [], [pl["draws"][0]]
        for (r, c), (r0, c0) in zip(pl["draws"][1:], pl["draws"][:-1]):
            if r == r0 and c == c0 + 1:
                cur.append((r, c))
            else:
                runs.append(cur)
                cur = [(r, c)]
        runs.append(cur)
        for run in runs:
            r = run[0][0]
            assert all(x[0] == r for x in run) and 0 <= run[0][1] and run[-1][1] < pn[r]
        if len(runs) > 1:                                                        # more than one run only if the first report was too short
            assert runs[0][-1][1] == pn[runs[0][0][0]] - 1 and runs[0][0][1] == 0


def test_short_pool_reports_are_filled_from_further_reports():
    pn = np.array([3, 2, 5, 1])
    for row in range(500):
        pl = MP.plan_test_row_natural(row, 50, "prepend", 10, pn)
        assert len(pl["draws"]) == 50 and all(0 <= c < pn[r] for r, c in pl["draws"])


def test_insert_puts_the_whole_run_into_one_gap_and_keeps_the_order():
    pn = pool_sizes()
    apis = list(range(40))
    for row in range(300):
        pl = MP.plan_test_row_natural(row, 20, "insert", len(apis), pn)
        assert len(set(pl["gaps"].tolist())) == 1 and 0 <= pl["gaps"][0] <= len(apis)
        calls = [("pool", r, c) for r, c in pl["draws"]]
        out = MP.apply_plan(apis, pl, calls)
        g = int(pl["gaps"][0])
        assert out[:g] == apis[:g] and out[g:g + 20] == calls and out[g + 20:] == apis[g:]
    pl = MP.plan_test_row_natural(1, 20, "prepend", 40, pn)
    out = MP.apply_plan(apis, pl, [("pool", r, c) for r, c in pl["draws"]])
    assert out[20:] == apis and pl["gaps"] is None


def test_plans_are_deterministic_and_the_test_stream_differs_from_the_call_stream():
    pn = pool_sizes()
    a, b = MP.plan_test_row_natural(5, 20, "insert", 30, pn), MP.plan_test_row_natural(5, 20, "insert", 30, pn)
    assert a["draws"] == b["draws"] and np.array_equal(a["gaps"], b["gaps"])
    c = MP.plan_test_row(5, 20, "insert", 30, pn)
    assert [d for d in c["draws"]] != a["draws"]


def test_mean_pooling_equals_attention_pooling_with_q_zero():
    torch = pytest.importorskip("torch")
    try:
        from baseline import pe
        m_attn = pe.build_chunks(500, pe_mode="paper", pool_mode="attn")
    except Exception as e:                                                      # the authors' package is not importable here
        pytest.skip(str(e))
    torch.manual_seed(0)
    m_attn = pe.build_chunks(500, pe_mode="paper", pool_mode="attn")
    torch.manual_seed(0)
    m_mean = pe.build_chunks(500, pe_mode="paper", pool_mode="mean")
    assert set(m_attn.state_dict()) == set(m_mean.state_dict())
    assert not any(n == "att_query" for n, _ in m_mean.named_parameters()) and any(n == "att_query" for n, _ in m_attn.named_parameters())
    m_mean.load_state_dict(m_attn.state_dict())
    m_attn.eval(), m_mean.eval()
    x = torch.randint(1, 500, (8, 512))
    x[:, 300:] = 0                                                              # padding tokens
    x[0, :] = 0                                                                 # a report without a real token
    with torch.no_grad():
        assert (m_attn(x) - m_mean(x)).abs().max() < 1e-5
