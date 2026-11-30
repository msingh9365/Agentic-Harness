"""synthetic test of the pre-registered selection rule of baseline/tm_select.py"""
from baseline import tm_select as S


def st(p, r20, r100, auc=0.95):
    return {"pauc": p, "sd": 0.01, "min_auc": auc, "tpr01": 0.5, "val_loss": 0.5, "train_loss": 0.1, "R20": r20, "R100": r100}


def test_decide():
    ref = {9: st(.5, .6, .55), 4: st(.6, .7, .65)}
    cells = {}
    for rp in ("t1", "t2"):
        for lr in (5e-4, 1e-3):
            for e in (1, 2, 3):
                cells[(rp, lr, e)] = {9: st(.5, .6, .55), 4: st(.6, .7, .65)}
    cells[("t1", 1e-3, 2)] = {9: st(.55, .6, .55), 4: st(.65, .7, .65)}              # best eligible
    cells[("t1", 5e-4, 1)] = {9: st(.7, .5, .55), 4: st(.7, .7, .65)}                # best pAUC, but R20 guard on fold 9 (0.5 < 0.6 - 0.02)
    cells[("t2", 1e-3, 3)] = {9: st(.8, .6, .55, auc=.5), 4: st(.8, .7, .65)}        # collapse guard
    cells[("t2", 1e-3, 1)] = {9: st(.5, .6, .55), 4: st(.6, .7, .45)}                # R100 guard on fold 4
    cells[("t2", 5e-4, 3)] = {9: st(.5, .59, .54), 4: st(.6, .69, .64)}              # inside the margin (0.01 below): eligible
    info, ch = S.decide(cells, ref)
    assert ch["t1"] == ("t1", 1e-3, 2)
    assert not info[("t1", 5e-4, 1)]["eligible"] and "fold 9" in info[("t1", 5e-4, 1)]["why"]
    assert "collapse" in info[("t2", 1e-3, 3)]["why"] and "fold 4" in info[("t2", 1e-3, 1)]["why"]
    assert info[("t2", 5e-4, 3)]["eligible"]
    assert ch["t2"] == ("t2", 5e-4, 1)                                                # ties: fewer epochs first
    cells2 = {k: {9: st(.5, .1, .1), 4: st(.6, .1, .1)} for k in cells}              # nothing eligible
    _, ch2 = S.decide(cells2, ref)
    assert ch2["t1"] is None and ch2["t2"] is None
