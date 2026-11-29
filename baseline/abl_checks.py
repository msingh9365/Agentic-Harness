"""
ABLATIONS (results/groupsplit/ablations) CPU checks that run before any training:   (OURS)

    python -m baseline.abl_checks --tokens <dir with all.npz, labels.npz, variants/bpe50k_fix> --split-dir <dir with split.npz> --out results/groupsplit/ablations

(1) mean pooling == attention pooling with q = 0: on 100 validation reports the forward pass of the mean-pooling model equals that of the attention model (same weights, q = 0): max abs difference < 1e-5
    -> checks_mean_equals_attention_q0.json;
(2) natural-order padding on the real call store: for 200 April reports, k in {20, 50}, prepend and insert (plan_test_row_natural, evaluation pool = the 3,161 benign validation reports): the added tokens are a CONTIGUOUS slice of the
    pool report's own token stream (single-run case), sit at the right place, build_fast equals build_tokens, the total token count is the original plus the added tokens, insert uses one gap
    -> checks_natural_padding.json. STOP.txt on a failure.
"""
import argparse
import json
import os

import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokens", required=True)
    ap.add_argument("--split-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    import torch
    from baseline import callstore as CS, common as C, groupsplit as G, make_pad as MP, pe
    C.setup_nebula(require_patched=True)
    os.makedirs(a.out, exist_ok=True)
    y_all = np.load(os.path.join(a.tokens, "labels.npz"))["y_train"]
    store = CS.CallStore.load(os.path.join(a.tokens, "all.npz"))
    ntr = len(y_all)
    trn, val = G.val_slice(os.path.join(a.split_dir, "split.npz"), os.path.join(a.split_dir, "split_hash.json"))

    def stop(msg):
        open(os.path.join(a.out, "STOP.txt"), "w").write(msg + "\n")
        raise SystemExit("STOP: " + msg)

    # (1) mean pooling = attention pooling with q = 0
    xt = np.load(os.path.join(a.tokens, "variants", "bpe50k_fix", "x_train.npy"), mmap_mode="r")
    rows = np.random.default_rng(0).choice(val, 100, replace=False)
    x = torch.from_numpy(np.asarray(xt[np.sort(rows)]).astype(np.int64))
    torch.manual_seed(0)
    m_attn = pe.build_chunks(50001, pe_mode="paper", pool_mode="attn").eval()
    torch.manual_seed(0)
    m_mean = pe.build_chunks(50001, pe_mode="paper", pool_mode="mean").eval()
    assert float(m_attn.att_query.abs().max()) == 0.0
    same_init = all(torch.equal(m_attn.state_dict()[k], m_mean.state_dict()[k]) for k in m_attn.state_dict())
    with torch.no_grad():
        za, zm = m_attn(x).reshape(-1).numpy(), m_mean(x).reshape(-1).numpy()
        m_mean.load_state_dict(m_attn.state_dict())
        zm2 = m_mean(x).reshape(-1).numpy()
    d = float(np.abs(za - zm2).max())
    res1 = {"n_reports": 100, "max_abs_diff_attention_q0_vs_mean": d, "same_seed_same_initial_weights": bool(same_init), "mean_model_trainable_parameters_without_att_query": not any(n == "att_query" for n, _ in m_mean.named_parameters()),
            "max_abs_diff_with_own_init": float(np.abs(za - zm).max()), "pass": bool(d < 1e-5)}
    json.dump(res1, open(os.path.join(a.out, "checks_mean_equals_attention_q0.json"), "w"), indent=1)
    print("mean == attention(q=0):", res1, flush=True)
    if not res1["pass"] or not same_init:
        stop(f"mean pooling differs from attention pooling with q = 0 by {d:.3e}")

    # (2) natural-order padding on the real store
    pool = np.array([int(r) for r in val if y_all[r] == 0 and store.n_calls(int(r)) > 0], dtype=np.int64)
    assert len(pool) == 3161
    pool_n = np.array([store.n_calls(int(r)) for r in pool], dtype=np.int64)
    off = store.seg_off
    CUT = 200000
    n_ok = n_single = 0
    bad = []
    for t in np.random.default_rng(1).choice(17402, 200, replace=False):
        r = ntr + int(t)
        n = store.n_calls(r)
        if n == 0:
            continue
        for k in (20, 50):
            for mode in ("prepend", "insert"):
                pl = MP.plan_test_row_natural(int(t), k, mode, n, pool_n)
                added = [store.call(int(pool[pr]), int(c)) for pr, c in pl["draws"]]
                gaps = pl["gaps"] if mode == "insert" else None
                tok_f, tot_f = CS.build_fast(store, r, added, gaps, cut=CUT)
                order = MP.apply_plan(list(range(n)), pl, [(store, int(pool[pr]), int(c)) for pr, c in pl["draws"]])
                tok_b, tot_b = CS.build_tokens(store, r, order, cut=CUT)
                head, add_len = len(store.head(r)), int(sum(len(x_) for x_ in added))
                ok = np.array_equal(tok_f, tok_b) and tot_f == tot_b == len(store.report_tokens(r)) + add_len and len(pl["draws"]) == k
                if mode == "insert":
                    ok = ok and len(set(pl["gaps"].tolist())) == 1 and 0 <= int(pl["gaps"][0]) <= n
                runs = []                                                                # token-space contiguity of the added run(s): a single-run plan equals a slice of the pool report's own tokens
                if len({pr for pr, _ in pl["draws"]}) == 1:
                    pr, c0 = pl["draws"][0]
                    s0 = int(store.rep_seg[int(pool[pr])])
                    sl = store.seg_tok[int(off[s0 + 1 + c0]):int(off[s0 + 1 + c0 + k])]
                    cat = np.concatenate(added)
                    ok = ok and np.array_equal(sl, cat) and [c for _, c in pl["draws"]] == list(range(c0, c0 + k))
                    n_single += 1
                    # position of the run inside the edited report
                    pos = head if mode == "prepend" else head + int(sum(len(store.call(r, i)) for i in range(int(pl["gaps"][0]))))
                    ok = ok and np.array_equal(tok_b[pos:pos + len(cat)], cat)
                n_ok += int(ok)
                if not ok:
                    bad.append((int(t), k, mode))
    res2 = {"edits_checked": n_ok + len(bad), "edits_ok": n_ok, "single_run_edits_with_token_slice_check": n_single, "failures": bad[:10], "pass": not bad}
    json.dump(res2, open(os.path.join(a.out, "checks_natural_padding.json"), "w"), indent=1)
    print("natural padding:", res2, flush=True)
    if bad:
        stop(f"natural padding check failed for {len(bad)} edits, e.g. {bad[:3]}")


if __name__ == "__main__":
    main()
