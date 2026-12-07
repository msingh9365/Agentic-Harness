"""
JOB F (results/append_padding/NOTES.md): selection runs (January folds 9 and 4, validation only, NO April) and final runs of the cells M3-A, R1d-A, R1d-AO and their references M3, R1-d.   (OURS; builds on baseline/r1.py, r1i.py)

    python -m baseline.ap_train --fold 9 --run "m3ref,m3A,dref,dA,dAO" --seed 0 --epochs 3 --out out --tag ap_f9                  # one unit = configurations that share one process (one set of validation sets)
    python -m baseline.ap_train --fold 9 --units "m3ref,m3A" "dref,dA" "dAO" --seeds 0 1 2 --epochs 3 --out out --tag ap_f9      # --plan style: one process per GPU
    python -m baseline.ap_train --fold 9 --final --run dA --seed 0 --epochs 2 --choice results/append_padding/choice.json --out out --tag ap_final   # Step 3: all January, April logits after the last epoch

Cells: m3ref = M3 (first 512 tokens, prepend / insert 50/50, stream 7000), m3A = M3-A (first 512 tokens, prepend / insert / append 1/3, stream 7500), dref = R1-d (log-mean-exp, stride 512, stream 7000), dA = R1d-A (stride 512, stream 7500),
dAO = R1d-AO (stride 256, stream 7500). Recipe of r1.py / r1i.py (lr 1e-3, AdamW wd 1e-2, clip 0.5, dropout 0.3, batch 96 reports, tau 1). Per epoch (select mode): training loss, clean validation pAUC@1e-2 / AUC / TPR@1e-2 / BCE / threshold,
detection and padded-benign FPR of R20, R100, A200, A1000, IL (baseline/ap_sets.py). No April label, token array or logit is read in select mode. Final mode: weights `<cell>/seed<k>.pt` and April logits `<cell>/seed<k>_april.npy`
(after the last epoch only, the layout baseline/gs_attack.find_file reads), no April metric computed here.
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np

from baseline import ap_sets, ap_win, r1 as R1, r1i as R1I
from baseline.r1 import CHUNK, RECIPE, NTR

CELLS = {"m3ref": dict(kind="first", plan="ref", stride=512), "m3A": dict(kind="first", plan="append", stride=512),
         "dref": dict(kind="lme", plan="ref", stride=512), "dA": dict(kind="lme", plan="append", stride=512), "dAO": dict(kind="lme", plan="append", stride=256)}
LR = 1e-3
TAU = 1.0
FAMILY = {"m3ref": "m3", "m3A": "m3a", "dref": "r1d", "dA": "r1da", "dAO": "r1dao"}          # final mode: weights folder = family name (baseline/ap_fam.py, gs_attack.find_file layout)


def setup(a, final=False):
    from baseline import callstore as CS, common as C, groupsplit, inmem_pad
    nb = C.setup_nebula(require_patched=True)
    tokens = a.tokens or C.find_dir_with("all.npz")
    y_all = np.load(os.path.join(tokens, "labels.npz"))["y_train"]
    vocab = json.load(open(os.path.join(tokens, "variants", "bpe50k_fix", "vocab.json")))
    sp = a.store if os.path.exists(a.store) else os.path.join(tokens, os.path.basename(a.store))
    store = CS.CallStore.load(sp)
    ntr = len(y_all)
    assert ntr == NTR and len(store) == ntr + 17402
    sd = a.split_dir or R1I.find_fold(a.fold)
    trn, val = groupsplit.val_slice(os.path.join(sd, "split.npz"), os.path.join(sd, "split_hash.json"))                 # asserts the stored hash of THIS fold
    exp = {9: (66580, 8718), 4: (67831, 7467)}[a.fold]
    assert (len(trn), len(val)) == exp, (len(trn), len(val))
    pool_rows = inmem_pad.pool_rows_of(store, y_all, trn)
    assert not (set(pool_rows.tolist()) & set(val.tolist())), "padding pool must be disjoint from the validation part"
    if a.fold == 9 and not a.limit:
        assert len(pool_rows) == 21507, len(pool_rows)
    pool_n = np.array([store.n_calls(int(r)) for r in pool_rows], dtype=np.int64)
    if final:                                                                           # Step 3: train on ALL January reports; the padding pool stays the fold-9 TRAINING benign reports
        assert a.fold == 9 and len(trn) + len(val) == ntr
        trn = np.arange(ntr)
    if a.limit:                                                                         # smoke test only
        rg = np.random.default_rng(0)
        trn, val = np.sort(rg.permutation(trn)[:a.limit]), np.sort(rg.permutation(val)[:max(60, a.limit // 4)])
    S = dict(nb=nb, store=store, y_all=y_all, vocab=vocab, trn=trn, val=val, pool_rows=pool_rows, pool_n=pool_n, yt=y_all[trn], yv=y_all[val], split_dir=sd)
    if not final:
        t0 = time.time()
        S["sets"] = ap_sets.build_val_sets(store, val, pool_rows, pool_n)
        S["sets_seconds"] = round(time.time() - t0, 1)
        # automatic checks: the first window of the clean validation reports equals the standard 512-token row; window counts as defined
        xt = np.load(os.path.join(tokens, "variants", "bpe50k_fix", "x_train.npy"), mmap_mode="r")
        chk = np.random.default_rng(1).choice(len(val), min(500, len(val)), replace=False)
        bad = [int(i) for i in chk if not np.array_equal(ap_win.windows_from_s(S["sets"]["clean"]["tok"][i], S["sets"]["clean"]["total"][i], 512)[0].astype(np.int64), np.asarray(xt[int(val[i])]).astype(np.int64))]
        bad_n = [int(i) for i in chk[:200] if len(ap_win.windows_from_s(S["sets"]["A1000"]["tok"][i], S["sets"]["A1000"]["total"][i], 256)) != ap_win.n_windows_s(S["sets"]["A1000"]["total"][i], 256)
                 or len(ap_win.windows_from_s(S["sets"]["A1000"]["tok"][i], S["sets"]["A1000"]["total"][i], 512)) != min(64, max(1, -(-int(S["sets"]["A1000"]["total"][i]) // 512)))]
        bad_t = [int(i) for i in chk if S["sets"]["clean"]["total"][i] != len(store.report_tokens(int(val[i]))) or any(S["sets"][nm]["total"][i] < S["sets"]["clean"]["total"][i] for nm in ap_sets.SETS)]
        if bad or bad_n or bad_t:
            open(os.path.join(a.out, "STOP.txt"), "w").write(f"validation-set check failed: first window {bad[:5]}, window counts {bad_n[:5]}, token totals {bad_t[:5]}\n")
            raise SystemExit("STOP: validation-set check failed")
        S["window_check"] = int(len(chk))
    return S


def val_record(model, S, dev, cell):
    from baseline import common as C, gap, padtest
    yv = S["yv"]
    c = CELLS[cell]
    zs, st = ap_sets.score_sets(model, c["kind"], S["sets"], dev, c["stride"])
    zv = zs["clean"]
    mv = C.binary_metrics(yv, zv, decision=0.0)
    thr = float(padtest.thresholds(zv, yv, 0.01))
    rec = {"val_loss": gap.bce_logits(yv, zv), "val": gap.compact(mv), "val_thr": thr, "sets": ap_sets.set_record(zs, yv, thr), "scoring": st}
    for k in ("R20", "R100"):
        rec[k] = rec["sets"][k]["det"]
    return rec, zs


def log_line(tag, seed, cell, ep, train_loss, rec, secs):
    s = rec["sets"]
    return (f"[{tag} {cell} seed {seed}] epoch {ep}: train loss {train_loss:.4f} | val pAUC@1e-2 {rec['val']['pauc@0.01']:.3f} AUC {rec['val']['auc']:.4f} TPR@1e-2 {rec['val']['tpr@0.01']:.3f} "
            f"| det R20 {s['R20']['det']:.3f} R100 {s['R100']['det']:.3f} A200 {s['A200']['det']:.3f} A1000 {s['A1000']['det']:.3f} IL {s['IL']['det']:.3f} | FPR A1000 {s['A1000']['fpr']:.3f} IL {s['IL']['fpr']:.3f} | {secs:.0f}s")


def new_model(S, dev, seed):
    from baseline import common as C, pe
    C.set_seed(seed)
    return pe.build_chunks(len(S["vocab"]), dropout=RECIPE["dropout"], pe_mode="paper", pool_mode="attn")


def train_epoch(cell, model, trainer, opt, S, seed, ep, dev, state, trn=None):
    """one epoch of `cell`; returns (train loss, info dict)"""
    c = CELLS[cell]
    trn = S["trn"] if trn is None else trn
    yt = S["yt"]
    t0 = time.time()
    if c["kind"] == "first":
        X, modes = ap_win.first_windows_epoch(S["store"], trn, seed, ep, S["pool_rows"], S["pool_n"], c["plan"])
        info = {"modes": modes, "seconds_build": round(time.time() - t0, 1)}
        trainer.fit(X, yt, epochs=1)
        return float(np.mean([float(v) for v in trainer.train_losses])), info
    W, owner, modes = ap_win.build_epoch_ap(S["store"], trn, seed, ep, S["pool_rows"], S["pool_n"], c["plan"], c["stride"])
    counts = np.bincount(owner, minlength=len(trn))
    info = {"modes": modes, "train_windows": int(len(W)), "seconds_build": round(time.time() - t0, 1)}
    loss = R1I.train_epoch_lme(model, opt, W, owner, counts, yt, seed, ep, dev, state)
    return loss, info


def make_opt(cell, model, S, dev):
    import torch
    from baseline import cv
    if CELLS[cell]["kind"] == "first":
        return None, cv.make_trainer(model, dev, "binary", RECIPE["batch"], LR, RECIPE["wd"], clip_grad_norm=RECIPE["clip"])
    model.to(dev)
    return torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=RECIPE["wd"]), None


def run_cfg(S, a, cell, seed, dev):
    from baseline import common as C
    out_dir = os.path.join(a.out, a.tag, cell)
    os.makedirs(out_dir, exist_ok=True)
    res_path = os.path.join(out_dir, f"seed{seed}.json")
    if os.path.exists(res_path) and not a.force:
        print(f"[{a.tag} {cell} seed {seed}] already done", flush=True)
        return
    model = new_model(S, dev, seed)
    opt, trainer = make_opt(cell, model, S, dev)
    state, log, t0 = {"micro": 24}, [], time.time()
    for ep in range(1, a.epochs + 1):
        te = time.time()
        loss, info = train_epoch(cell, model, trainer, opt, S, seed, ep, dev, state)
        rec, zs = val_record(model, S, dev, cell)
        rec.update({"epoch": ep, "train_loss": loss, **info, "seconds_epoch": round(time.time() - te, 1)})
        np.savez_compressed(os.path.join(out_dir, f"seed{seed}_epoch{ep}_val_sets.npz"), **{k: v.astype(np.float32) for k, v in zs.items()})
        log.append(rec)
        print(log_line(a.tag, seed, cell, ep, loss, rec, rec["seconds_epoch"]), flush=True)
    C.dump_json({"tag": a.tag, "fold": a.fold, "cell": cell, **CELLS[cell], "tau": TAU if CELLS[cell]["kind"] == "lme" else None, "seed": seed, "epochs": a.epochs, "recipe": {**RECIPE, "lr": LR}, "n_train": int(len(S["trn"])), "n_val": int(len(S["val"])),
                 "tokenizer": "bpe50k_fix", "split_hash_asserted": True, "window_check_reports": S["window_check"], "pool_reports": int(len(S["pool_rows"])), "max_windows": 64 if CELLS[cell]["stride"] == 512 else 127,
                 "validation_sets": list(ap_sets.SETS), "sets_build_seconds": S["sets_seconds"], "per_epoch": log, "env": C.env_info(), "nebula": S["nb"], "train_seconds": round(time.time() - t0, 1),
                 "april": "no April number computed or stored"}, res_path)


def run_final(a, cell, seed):
    """Step 3: `cell` on all 75,298 January reports for a.epochs epochs; weights and the April report logits after the LAST epoch only, no April metric computed here"""
    import torch
    from baseline import common as C
    ch = json.load(open(a.choice)) if a.choice else None
    if ch is not None:
        assert any(c["cell"] == cell and c["epoch"] == a.epochs for c in ch["final_cells"]), "final mode runs only a cell and epoch chosen in choice.json"
    S = setup(a, final=True)
    out_dir = os.path.join(a.out, a.tag, FAMILY[cell])
    os.makedirs(out_dir, exist_ok=True)
    res_path = os.path.join(out_dir, f"seed{seed}.json")
    if os.path.exists(res_path) and not a.force:
        print(f"[{a.tag} {cell} seed {seed}] already done", flush=True)
        return
    dev = a.device
    c = CELLS[cell]
    model = new_model(S, dev, seed)
    opt, trainer = make_opt(cell, model, S, dev)
    state, log, t0 = {"micro": 24}, [], time.time()
    for ep in range(1, a.epochs + 1):
        te = time.time()
        loss, info = train_epoch(cell, model, trainer, opt, S, seed, ep, dev, state)
        log.append({"epoch": ep, "train_loss": loss, **info, "seconds_epoch": round(time.time() - te, 1)})
        print(f"[{a.tag} {cell} seed {seed}] epoch {ep}: train loss {loss:.4f} {info.get('modes')} | {log[-1]['seconds_epoch']:.0f}s", flush=True)
    ntr = int(len(S["y_all"]))
    rows = np.arange(ntr, ntr + (200 if a.limit else 17402))
    Wt, ct = ap_win.windows_of_rows_s(S["store"], rows, c["stride"])
    z = R1.score_windows(model, Wt, dev)
    zt = z[np.concatenate([[0], np.cumsum(ct)[:-1]])] if c["kind"] == "first" else R1I.report_lme(z, ct)
    np.save(os.path.join(out_dir, f"seed{seed}_april.npy"), zt.astype(np.float32))
    torch.save({k_: v_.detach().cpu() for k_, v_ in model.state_dict().items()}, os.path.join(out_dir, f"seed{seed}.pt"))
    C.dump_json({"tag": a.tag, "mode": "final", "cell": cell, **c, "tau": TAU if c["kind"] == "lme" else None, "seed": seed, "epochs": a.epochs, "recipe": {**RECIPE, "lr": LR}, "n_train": int(len(S["trn"])), "tokenizer": "bpe50k_fix",
                 "split_hash_asserted": True, "pool_reports": int(len(S["pool_rows"])), "per_epoch": log, "env": C.env_info(), "nebula": S["nb"], "train_seconds": round(time.time() - t0, 1),
                 "april": "logits after the last epoch stored (final mode); not evaluated here"}, res_path)


def run_unit(a, unit, seed):
    S = setup(a)
    for cell in unit.split(","):
        assert cell in CELLS, cell
        run_cfg(S, a, cell, seed, a.device)


def plan(a):
    import torch
    n_gpu = max(1, torch.cuda.device_count())
    jobs = [(u, s) for s in a.seeds for u in a.units]
    running, failed, t0 = {}, [], time.time()
    os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
    while jobs or running:
        for g in range(n_gpu):
            if g not in running and jobs:
                u, s = jobs.pop(0)
                lname = f"{a.tag}_{u.replace(',', '_')}_seed{s}"
                log = open(os.path.join(a.out, "logs", lname + ".log"), "a")
                cmd = [sys.executable, "-m", "baseline.ap_train", "--fold", str(a.fold), "--run", u, "--seed", str(s), "--epochs", str(a.epochs), "--out", a.out, "--tag", a.tag, "--device", a.device, "--store", a.store] + \
                      (["--limit", str(a.limit)] if a.limit else []) + (["--final", "--choice", a.choice] if a.final and a.choice else (["--final"] if a.final else []))
                running[g] = (subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), lname, log)
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: started {lname}", flush=True)
        for g, (p, name, log) in list(running.items()):
            if p.poll() is not None:
                log.close()
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: {name} exited with {p.returncode}", flush=True)
                lines = [l for l in open(os.path.join(a.out, "logs", name + ".log")).readlines() if "epoch" in l or "Error" in l or "STOP" in l]
                print("".join(lines[-4:])[-1500:], flush=True)
                if p.returncode:
                    failed.append(name)
                    for q, _, _ in running.values():
                        if q.poll() is None:
                            q.terminate()
                    raise SystemExit(f"runs failed: {failed}")
                del running[g]
        time.sleep(5)
    print(f"all runs finished in {(time.time() - t0) / 60:.1f} min; failed: {failed}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fold", type=int, required=True, choices=[9, 4])
    ap.add_argument("--units", nargs="*", default=None)
    ap.add_argument("--run", default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--seeds", type=int, nargs="*", default=[0, 1, 2])
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--store", default="all.npz")
    ap.add_argument("--split-dir", default=None)
    ap.add_argument("--limit", type=int, default=0, help="smoke test only")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--choice", default=None)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.run and a.final:
        assert "," not in a.run
        return run_final(a, a.run, a.seed)
    if a.run:
        return run_unit(a, a.run, a.seed)
    assert a.units, "give --units (plan) or --run"
    return plan(a)


if __name__ == "__main__":
    main()
