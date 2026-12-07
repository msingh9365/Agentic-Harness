"""JOB F: the model families of the final step and how a report is cut into windows and pooled (shared by ap_attack, ap_dilscore, ap_wb, ap_wb_append).   (OURS)

family -> (kind, stride): m3 / m3a = the first 512 tokens only ('first'); r1d / r1da = log-mean-exp over windows of stride 512 ('lme'); r1dao = log-mean-exp over windows of stride 256.
Weights of a family: <search>/<family>/seed<k>.pt and seed<k>_april.npy (the layout of baseline/gs_attack.find_file).
"""
import json
import os

import numpy as np

FAMS = {"m3": ("first", 512), "m3a": ("first", 512), "r1d": ("lme", 512), "r1da": ("lme", 512), "r1dao": ("lme", 256)}


def load_model(fam, seed, search, dev, vocab_size=50001):
    import torch
    from baseline import gs_attack as GA, pe
    m = pe.build_chunks(vocab_size, pe_mode="paper", pool_mode="attn")
    m.load_state_dict(torch.load(GA.find_file(fam, f"seed{seed}.pt", search), map_location="cpu", weights_only=True))
    return m.to(dev).eval()


def vocab_size(tokens):
    return len(json.load(open(os.path.join(tokens, "variants", "bpe50k_fix", "vocab.json"))))


def windows(fam, tok, total):
    """uint16 [n, 512] windows of one report for the family ('first': one window)"""
    from baseline.ap_win import windows_from_s
    kind, stride = FAMS[fam]
    t = min(int(total), len(tok))
    if kind == "first":
        w = np.zeros((1, 512), dtype=np.uint16)
        m = min(512, t)
        w[0, :m] = tok[:m]
        return w
    return windows_from_s(tok[:t], total, stride)


def n_windows(fam, total):
    from baseline.ap_win import n_windows_s
    kind, stride = FAMS[fam]
    return 1 if kind == "first" else n_windows_s(total, stride)


def pool(fam, z, counts):
    from baseline.r1i import report_lme
    counts = np.asarray(counts)
    if FAMS[fam][0] == "first":
        return z[np.concatenate([[0], np.cumsum(counts)[:-1]])]
    return report_lme(z, counts)
