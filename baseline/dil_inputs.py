"""Job E: inputs shared by the dilution scripts (store, April labels, benign pool of the R1 attacks).   (OURS)"""
import argparse
import os

import numpy as np


def load_inputs(store_path=None, tokens=None, ranking=None, split_dir=None):
    """(store, y_test, ntr, pool, pool_n): the pool = the 3,161 benign reports of the fold-9 validation part with a call (gs_attack.inputs)"""
    from baseline import gs_attack as GA
    ns = argparse.Namespace(store=store_path or "all.npz", tokens=tokens, ranking=ranking or "ranking_gs.json", split_dir=split_dir or "split")
    store, y_test, ntr, ranking_d, pool, pool_n = GA.inputs(ns)
    return store, y_test, ntr, pool, pool_n
