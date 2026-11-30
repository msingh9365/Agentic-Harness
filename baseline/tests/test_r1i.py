"""tests of the pooling over windows and of the d-variant epoch of baseline/r1i.py (CPU; tiny stub model)"""
import numpy as np
import pytest

torch = pytest.importorskip("torch")
from baseline import r1, r1i


def test_report_lme_matches_naive():
    rg = np.random.default_rng(0)
    counts = np.array([1, 3, 2, 5])
    z = rg.normal(size=counts.sum()) * 4
    out = r1i.report_lme(z, counts)
    st = np.concatenate([[0], np.cumsum(counts)])
    naive = [np.log(np.mean(np.exp(z[st[i]:st[i + 1]]))) for i in range(len(counts))]
    assert np.allclose(out, naive, atol=1e-5)
    assert np.allclose(r1i.report_lme(z[:1], np.array([1])), z[:1])                       # one window: the logit itself
    big = np.array([800.0, -800.0, 5.0])                                                    # no overflow
    assert np.isfinite(r1i.report_lme(big, np.array([2, 1]))).all()


def test_lme_is_length_neutral_for_identical_windows_and_bounded_by_max():
    z = np.array([2.0] * 7)
    assert np.allclose(r1i.report_lme(z, np.array([7])), 2.0, atol=1e-6)                  # extra identical windows do not raise the score
    z = np.array([1.0, 3.0, -2.0, 0.5])
    lme, mx = r1i.report_lme(z, np.array([4])), r1.report_max(z, np.array([4]))
    assert lme[0] <= mx[0] + 1e-6 and lme[0] >= mx[0] - np.log(4) - 1e-6


def test_lme_torch_matches_numpy_and_gradient_is_softmax():
    rg = np.random.default_rng(1)
    counts = np.array([2, 1, 4])
    z = torch.tensor(rg.normal(size=7) * 3, dtype=torch.float32, requires_grad=True)
    seg = torch.from_numpy(np.repeat(np.arange(3), counts))
    zr = r1i.lme_torch(z, seg, 3, torch.from_numpy(counts))
    assert np.allclose(zr.detach().numpy(), r1i.report_lme(z.detach().numpy(), counts), atol=1e-5)
    zr.sum().backward()
    st = np.concatenate([[0], np.cumsum(counts)])
    zz = z.detach().numpy().astype(np.float64)
    soft = np.concatenate([np.exp(zz[st[i]:st[i + 1]]) / np.exp(zz[st[i]:st[i + 1]]).sum() for i in range(3)])
    assert np.allclose(z.grad.numpy(), soft, atol=1e-5)


class Stub(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = torch.nn.Embedding(50, 8)
        self.lin = torch.nn.Linear(8, 1)

    def forward(self, x):
        return self.lin(self.emb(x).mean(1))


def test_lme_epoch_equals_max_epoch_when_every_report_has_one_window():
    rg = np.random.default_rng(2)
    n = 200
    W = rg.integers(1, 50, size=(n, 512)).astype(np.uint16)
    y = rg.integers(0, 2, size=n)
    owner = np.arange(n, dtype=np.int32)
    counts = np.ones(n, dtype=np.int64)
    ps = []
    for fn in (r1.train_epoch_b, r1i.train_epoch_lme):
        torch.manual_seed(0)
        m = Stub()
        opt = torch.optim.AdamW(m.parameters(), lr=1e-2, weight_decay=1e-2)
        loss = fn(m, opt, W, owner, counts, y, 0, 1, "cpu", {"micro": 24})
        ps.append((loss, [p.detach().clone() for p in m.parameters()]))
    assert abs(ps[0][0] - ps[1][0]) < 1e-5
    for a, b in zip(ps[0][1], ps[1][1]):
        assert torch.allclose(a, b, atol=1e-6)
