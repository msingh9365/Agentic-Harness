"""
M3-T (results/timeline_model/NOTES.md): the representations R0, T1 (timeline) and T2 (timeline + three fields) built from the raw Speakeasy reports, and their call-token stores.   (OURS)

    python -m baseline.tm_build --raw <dir with windows_emulation_trainset/> --out <dir> --split train [--check-r0 500] [--check-t1 500]
    python -m baseline.tm_build --raw <dir with windows_emulation_testset/>  --out <dir> --split test   (only AFTER results/timeline_model/choice.json is committed)

R0  = Nebula's own filter_and_normalize_report on the raw entry points (nothing else).
T1  = the same, but every event that Job C's rules match to a call (baseline/tg_families.py: the n-th event of a group <-> the n-th call of its API family, per entry point) is REMOVED from the lists that Nebula turns
      into front blocks and attached to its call as the key `evt` (last key of the call record). Unmatched events stay in the front blocks exactly as in R0.
T2  = T1 + the keys `dropped_files`, `process_events`, `file_data` directly before `apis` (at most the first 8 items of each, all entry points concatenated in order).
Every attached string is normalised with Nebula's functions (paths and command lines: normalizeStringPath, then hash, IP, domain; registry keys and server names: hash, IP, domain; file_data: first 32 characters, not normalised).
Stores: head piece, one piece per call, tail piece (baseline/callstore.py layout), tokenizer bpe50k_fix. January rows are our rows 0..75,297 (row_map); April rows are built only with --split test.
"""
import argparse
import collections
import json
import os
import pickle
import sys
import time
from multiprocessing import Pool

import numpy as np

from baseline import callstore as CS, tg_families as T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAP = 8
DATA_CUT = 32
_G = {}


# ----------------------------------------------------------------------------- worker state
def _init(nebula_root, tok_dir):
    sys.path.insert(0, ROOT)
    import measure_lengths as ML
    nb = ML.Nebula(nebula_root)                                       # Nebula's own filter objects (bootstrap without torch)
    from nebula.preprocessing import normalization as N
    _G.update(nb=nb, N=N)
    from nebula.constants import JSON_CLEANUP_SYMBOLS, SPEAKEASY_TOKEN_STOPWORDS
    from nebula.preprocessing.tokenization import JSONTokenizerBPE
    vocab = os.path.join(tok_dir, "vocab.json")
    _G["tok"] = JSONTokenizerBPE(vocab_size=len(json.load(open(vocab))), seq_len=512, model_path=os.path.join(tok_dir, "tokenizer.model"), vocab=vocab, cleanup_symbols=JSON_CLEANUP_SYMBOLS, stopwords=SPEAKEASY_TOKEN_STOPWORDS)
    _G["groups"] = {}


def _loads():
    from baseline.tg_measure import _loads
    return _loads


# ----------------------------------------------------------------------------- normalisation of attached strings
def norm_path(s):
    N = _G["N"]
    s = N.normalizeStringPath(str(s))
    return N.normalizeStringDomain(N.normalizeStringIP(N.normalizeStringHash(s)))


def norm_plain(s):
    N = _G["N"]
    return N.normalizeStringDomain(N.normalizeStringIP(N.normalizeStringHash(str(s))))


def nonempty(v):
    return v not in (None, "", [], {}, ())


# ----------------------------------------------------------------------------- matching (Job C rules)
def groups_cached(name):
    g = _G["groups"].get(name)
    if g is None:
        g = _G["groups"][name] = T.groups_of(name)
    return g


def evt_of(lname, ev, e):
    """the content of the attached `evt` for the event item e of list lname (NOTES.md section 2)"""
    if lname == "file_access":
        d = {"event": ev, "path": norm_path(e.get("path", ""))}
        if ev in ("read", "write") and e.get("size") is not None:
            d["size"] = e["size"]
        return d
    if lname == "registry_access":
        return {"event": ev, "path": norm_plain(e.get("path", ""))}
    if lname == "process_events":
        if ev == "create":
            cmd = e.get("cmdline") or e.get("path") or ""
            return {"event": "create", "cmd": norm_path(cmd)}
        d = {"event": ev}
        if e.get("size") is not None:
            d["size"] = e["size"]
        return d
    if lname == "network_events.traffic":
        d = {"event": "traffic", "server": norm_plain(e.get("server", ""))}
        if e.get("port") is not None:
            d["port"] = e["port"]
        return d
    return {"event": "dns", "query": norm_plain(e.get("query", ""))}


def match_ep(ep):
    """-> (list of (call index in the EP, evt dict), {list name: set of matched item indices})"""
    apis = ep.get("apis") or []
    by_group = collections.defaultdict(list)
    for ci, c in enumerate(apis):
        for g in groups_cached(c.get("api_name", "") or ""):
            by_group[g].append(ci)
    ne = ep.get("network_events") or {}
    lists = [("file_access", ep.get("file_access") or []), ("registry_access", ep.get("registry_access") or []), ("process_events", ep.get("process_events") or []),
             ("network_events.traffic", (ne.get("traffic") or []) if isinstance(ne, dict) else []), ("network_events.dns", (ne.get("dns") or []) if isinstance(ne, dict) else [])]
    evs = collections.defaultdict(list)
    for lname, lst in lists:
        if not isinstance(lst, list):
            continue
        for ii, e in enumerate(lst):
            ev = e.get("event") if isinstance(e, dict) else None
            key = (lname, ev if lname in ("file_access", "registry_access", "process_events") else None)
            g = T.EVENT_GROUP.get(key)
            if g is not None and isinstance(e, dict):
                evs[g].append((lname, ii, ev, e))
    attached, matched = [], collections.defaultdict(set)
    for g, ev_l in evs.items():
        calls_l = by_group.get(g, [])
        for k in range(min(len(ev_l), len(calls_l))):
            lname, ii, ev, e = ev_l[k]
            attached.append((calls_l[k], evt_of(lname, ev, e)))
            matched[lname].add(ii)
    return attached, matched


def strip_ep(ep, matched):
    """a copy of the entry point without the matched events in the lists that Nebula turns into front blocks"""
    if not matched:
        return ep
    e2 = dict(ep)
    for lname in ("file_access", "registry_access"):
        if matched.get(lname):
            e2[lname] = [x for i, x in enumerate(ep.get(lname) or []) if i not in matched[lname]]
    if matched.get("network_events.traffic"):
        ne = dict(ep["network_events"])
        ne["traffic"] = [x for i, x in enumerate(ne.get("traffic") or []) if i not in matched["network_events.traffic"]]
        e2["network_events"] = ne
    return e2


# ----------------------------------------------------------------------------- T2 block
def t2_block(eps, extra=None):
    df, pe, fd = [], [], []
    for ep in eps:
        for x in ep.get("dropped_files") or []:
            if isinstance(x, dict) and len(df) < CAP:
                df.append({"path": norm_path(x.get("path", "")), "size": x.get("size")})
        for x in ep.get("process_events") or []:
            if isinstance(x, dict) and len(pe) < CAP:
                d = {"event": x.get("event")}
                if nonempty(x.get("path")):
                    d["path"] = norm_path(x["path"])
                if nonempty(x.get("cmdline")):
                    d["cmd"] = norm_path(x["cmdline"])
                pe.append(d)
        for x in ep.get("file_access") or []:
            if isinstance(x, dict) and nonempty(x.get("data")) and len(fd) < CAP:
                fd.append(str(x["data"])[:DATA_CUT])
    if extra:                                                          # field attack (b): items appended after the cap
        df += extra.get("dropped_files", [])
        pe += extra.get("process_events", [])
        fd += extra.get("file_data", [])
    block = {}
    if df:
        block["dropped_files"] = df
    if pe:
        block["process_events"] = pe
    if fd:
        block["file_data"] = fd
    return block


def build_reports(eps, extra=None, want=("r0", "t1", "t2")):
    """{'r0': dict, 't1': dict, 't2': dict} (only those wanted) and the number of attached events"""
    out = {}
    nb = _G["nb"]
    if "r0" in want:
        out["r0"] = nb.report(eps)
    n_att = 0
    if "t1" in want or "t2" in want:
        eps2, all_att, off = [], [], 0
        for ep in eps:
            att, matched = match_ep(ep)
            eps2.append(strip_ep(ep, matched))
            all_att += [(off + ci, ev) for ci, ev in att]
            off += len(ep.get("apis") or [])
        rep = nb.report(eps2)
        apis = rep["apis"]
        assert len(apis) == off, (len(apis), off)
        for gi, ev in all_att:
            apis[gi]["evt"] = ev
        n_att = len(all_att)
        out["t1"] = rep
        if "t2" in want:
            block = t2_block(eps, extra)
            rep2 = {k: v for k, v in rep.items() if k != "apis"}
            rep2.update(block)
            rep2["apis"] = apis
            out["t2"] = rep2
    return out, n_att


# ----------------------------------------------------------------------------- tokens
def tokens_of(rep):
    """(piece lengths list, tokens uint16, api names lower) of a report dict as callstore.build_chunk does it"""
    head, calls, tail = CS.split_report(rep)
    texts = [head] + calls + [tail]
    ids = CS.piece_tokens(_G["tok"], texts)
    names = [str(c.get("api_name", "")).lower() if isinstance(c, dict) else "" for c in (rep.get("apis") or [])]
    return [len(i) for i in ids], np.concatenate([np.asarray(i, dtype=np.uint16) for i in ids]), names


def work(job):
    """job = (our row, raw path, label) -> pieces of R0 (optional), T1 and T2"""
    row, path, want = job
    d = _loads()(open(path, "rb").read())
    eps = d["entry_points"] if isinstance(d, dict) and "entry_points" in d else d
    reps, n_att = build_reports(eps, want=want)
    res = {"row": row, "n_att": n_att}
    for k, rep in reps.items():
        res[k] = tokens_of(rep)
    return res


def assemble(results, key):
    """CallStore from the per-report results (in row order)"""
    vocab, seg_name = {}, []
    for r in results:
        _, _, names = r[key]
        seg_name.append([-1] + [vocab.setdefault(x, len(vocab)) for x in names] + [-1])
    seg_len = np.concatenate([np.asarray(r[key][0], dtype=np.int32) for r in results])
    seg_tok = np.concatenate([r[key][1] for r in results])
    rep_nseg = np.array([len(r[key][0]) for r in results], dtype=np.int32)
    return CS.CallStore(seg_tok, np.concatenate([[0], np.cumsum(seg_len)]).astype(np.int64), np.concatenate([[0], np.cumsum(rep_nseg)]).astype(np.int64),
                        np.concatenate([np.asarray(s, dtype=np.int32) for s in seg_name]), list(vocab))


def x_rows(store, n):
    x = np.zeros((n, 512), dtype=np.int32)
    for r in range(n):
        t = store.report_tokens(r)[:512]
        x[r, :len(t)] = t
    return x


# ----------------------------------------------------------------------------- index
def load_index(raw_dir, split):
    from baseline import tg_measure as M
    if split == "train":
        return M.load_index(raw_dir)
    import pandas as pd
    rm = np.load(os.path.join(ROOT, "results", "padding", "row_map.npz"))["test"]
    meta = pd.read_csv(os.path.join(ROOT, "results", "hier", "data", "meta.csv"))
    m = meta.iloc[rm].reset_index(drop=True)
    assert (m.split == "testset").all() and len(m) == 17402
    where = {}
    for root, _, names in os.walk(os.path.join(raw_dir, "windows_emulation_testset")):
        for n in names:
            if n.endswith(".json"):
                where[n[:-5]] = os.path.join(root, n)
    return [where[i] for i in m.id.values], ["benign" if int(l) == 0 else "malware" for l in m.label.values], list(m.family.values), None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--split", default="train", choices=["train", "test"])
    ap.add_argument("--tokenizer", required=True, help="folder with tokenizer.model and vocab.json of bpe50k_fix")
    ap.add_argument("--nebula", default=os.environ.get("NEBULA_ROOT", "/tmp/nebula_local"))
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--reprs", nargs="*", default=["t1", "t2"])
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    paths, classes, fams, _ = load_index(a.raw, a.split)
    n = a.limit or len(paths)
    jobs = [(i, paths[i], tuple(a.reprs)) for i in range(n)]
    t0 = time.time()
    res = []
    with Pool(a.procs, initializer=_init, initargs=(a.nebula, a.tokenizer)) as pool:
        for k, r in enumerate(pool.imap(work, jobs, chunksize=8)):
            res.append(r)
            if (k + 1) % 5000 == 0:
                print(f"{k + 1}/{n} {(time.time() - t0) / 60:.1f} min", flush=True)
    for key in a.reprs:
        st = assemble(res, key)
        st.save(os.path.join(a.out, f"store_{key}_{a.split}.npz"))
        np.save(os.path.join(a.out, f"x_{key}_{a.split}.npy"), x_rows(st, n))
    pickle.dump({"n_att": [r["n_att"] for r in res], "classes": classes[:n], "fams": fams[:n]}, open(os.path.join(a.out, f"meta_{a.split}.pkl"), "wb"))
    print(f"built {n} reports ({a.split}) in {(time.time() - t0) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
