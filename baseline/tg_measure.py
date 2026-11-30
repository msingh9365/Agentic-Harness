"""
TIMELINE / GRAPH feasibility (results/timeline_graph/NOTES.md): ONE pass over the raw January reports (CPU).   (OURS)

    python -m baseline.tg_measure --raw <dir with windows_emulation_trainset/> --out <dir> [--check] [--time 1000] [--procs 4] [--limit N]

Reads ONLY `windows_emulation_trainset` (our January rows 0..75,297; the file of row i comes from results/hier/data/meta.csv through results/padding/row_map.npz; only the trainset rows of the metadata are used).
Every opened path is written to <out>/raw_files_read.txt.gz and asserted not to contain `testset`.
Per report it extracts what Q1 to Q4 need (definitions: baseline/tg_families.py and NOTES.md): argument kinds of the calls of the Q1 groups, event / call matching per group and entry point, the dropped fields with item counts and
extra tokens (bpe50k_fix), and the call dependency edges per entry point. Output: <out>/pass1.pkl (aggregate counters + one record per report; no raw report is stored). --check = Q0 (200 reports re-filtered with Nebula's
filter against the call store; STOP.txt on a difference). --time N = only time the first N files and print the speed (no statistic is printed).
"""
import argparse
import collections
import gzip
import hashlib
import json
import os
import pickle
import sys
import time
from multiprocessing import Pool

import numpy as np

from baseline import tg_families as T

try:
    import orjson
    _loads = orjson.loads
except Exception:                                   # pragma: no cover
    _loads = json.loads

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEPT_TOP = {"apis", "file_access", "registry_access", "network_events"}
MAX_TEXT = 2_000_000
CLASS = lambda label: "benign" if int(label) == 0 else "malware"      # noqa: E731
_G = {}
_EVENT_GROUPS = set(T.EVENT_GROUP.values())


def h64(s):
    return int.from_bytes(hashlib.blake2b(s.encode("utf-8", "ignore"), digest_size=8).digest(), "big") >> 1


def nonempty(v):
    return v not in (None, "", [], {}, ())


# ----------------------------------------------------------------------------- data index
def load_index(raw_dir):
    """rows -> (path, class, family, n_calls_reports_csv) for the January rows; trainset only"""
    import pandas as pd
    rm = np.load(os.path.join(ROOT, "results", "padding", "row_map.npz"))["train"]
    meta = pd.read_csv(os.path.join(ROOT, "results", "hier", "data", "meta.csv"))
    rep = pd.read_csv(os.path.join(ROOT, "results", "misses", "reports.csv"), usecols=["split", "sample_id", "n_calls"], low_memory=False)
    m, r = meta.iloc[rm].reset_index(drop=True), rep.iloc[rm].reset_index(drop=True)          # only the January rows are ever indexed
    assert (m.split == "trainset").all() and (r.split == "trainset").all() and (m.id.values == r.sample_id.values).all() and len(m) == 75298
    base = os.path.join(raw_dir, "windows_emulation_trainset")
    where = {}
    for root, _, names in os.walk(base):
        for n in names:
            if n.endswith(".json"):
                where[n[:-5]] = os.path.join(root, n)
    paths = []
    for i, sid in enumerate(m.id.values):
        assert sid in where, f"raw report of row {i} ({sid}) not found"
        paths.append(where[sid])
    return paths, [CLASS(l) for l in m.label.values], list(m.family.values), r.n_calls.values.astype(np.int64)


# ----------------------------------------------------------------------------- per-report extraction (worker)
def _init(tok_dir, nebula_root):
    if tok_dir:
        os.environ["NEBULA_ROOT"] = nebula_root
        from baseline import common as C
        C.setup_nebula(require_patched=True)
        from nebula.constants import JSON_CLEANUP_SYMBOLS, SPEAKEASY_TOKEN_STOPWORDS
        from nebula.preprocessing import JSONTokenizerBPE
        vocab = os.path.join(tok_dir, "vocab.json")
        _G["tok"] = JSONTokenizerBPE(vocab_size=len(json.load(open(vocab))), seq_len=512, model_path=os.path.join(tok_dir, "tokenizer.model"), vocab=vocab,
                                     cleanup_symbols=JSON_CLEANUP_SYMBOLS, stopwords=SPEAKEASY_TOKEN_STOPWORDS)
    _G["groups"] = {}


def groups_cached(name):
    g = _G["groups"].get(name)
    if g is None:
        g = _G["groups"][name] = (T.groups_of(name), T.fn_of(name))
    return g


def n_tokens(text):
    """(number of tokens of the text, truncated at MAX_TEXT characters?)"""
    if "tok" not in _G:
        return 0, False
    tk = _G["tok"]
    return len(tk.tokenizer.encode_as_ids([tk.clear_json_event(text[:MAX_TEXT])])[0]), len(text) > MAX_TEXT


def process(job):
    row, path, cls, fam = job
    d = _loads(open(path, "rb").read())
    eps = d["entry_points"] if isinstance(d, dict) and "entry_points" in d else d
    A = collections.defaultdict(lambda: np.zeros(5, dtype=np.int64))                  # Q1: (group) -> [calls, locator, text only, nontext only, noargs]
    FN = collections.defaultdict(lambda: np.zeros(2, dtype=np.int64))                  # Q1: (kind, function) -> [calls, calls with readable text]
    EX = []                                                                           # Q1 example candidates (kind of group, 'locator' | 'hex', call text)
    G2 = collections.defaultdict(lambda: np.zeros(7, dtype=np.int64))                 # Q2 per group: [EPs with the group, events, calls, matched, EPs event surplus, EPs call surplus, report-level unmatched]
    EV = collections.defaultdict(lambda: np.zeros(2, dtype=np.int64))                 # Q2 per event type (list, event): [events, matched]
    AG = np.zeros(3, dtype=np.int64)                                                  # Q2 agreement: [pairs with a locator, strict, lenient]
    AG_by = collections.defaultdict(lambda: np.zeros(3, dtype=np.int64))              # per event kind
    AGc = np.zeros(3, dtype=np.int64)                                                 # post-hoc control: the same event against a DIFFERENT call of the family (the next one, cyclically)
    AGc_by = collections.defaultdict(lambda: np.zeros(3, dtype=np.int64))
    UNM = collections.Counter()
    MIS = []
    PE = collections.Counter()                                                        # process_events event values (events)
    fields = collections.defaultdict(list)                                            # Q3
    e_total = e_matched = 0
    n_calls = 0
    ep_graphs, names_tab, vals_tab = [], {}, {}
    ep_types = []
    for ei, ep in enumerate(eps):
        apis = ep.get("apis") or []
        n = len(apis)
        n_calls += n
        ep_types.append(ep.get("ep_type"))
        # ---------------- calls: families, Q1, link edges
        by_group = collections.defaultdict(list)
        last, edges = {}, []
        nh = []
        for ci, c in enumerate(apis):
            name = c.get("api_name", "") or ""
            groups, fn = groups_cached(name)
            args = c.get("args") or []
            if groups:
                for g in groups:
                    by_group[g].append(ci)
                    kind = None
                    for k, gl in T.Q1_GROUPS.items():
                        if g in gl:
                            kind = k
                    if kind:
                        ks = [T.arg_kind(a) for a in args]
                        loc = any(T.is_locator(a) for a in args)
                        txt = any(k_ == "text" for k_ in ks)
                        a_ = A[g]
                        a_[0] += 1
                        if not args:
                            a_[4] += 1
                        elif loc:
                            a_[1] += 1
                        elif txt:
                            a_[2] += 1
                        else:
                            a_[3] += 1
                        f_ = FN[(kind, fn)]
                        f_[0] += 1
                        f_[1] += int(txt)
                        if len(EX) < 4:
                            if loc:
                                EX.append((kind, "locator", json.dumps({"api": name, "args": args}, ensure_ascii=False)[:200]))
                            elif args and not txt:
                                EX.append((kind, "hex", json.dumps({"api": name, "args": args}, ensure_ascii=False)[:200]))
            # links
            if args and last:
                seen_here = set()
                for a in args:
                    if isinstance(a, str) and a[:2] in ("0x", "0X"):
                        al = a.lower()
                        if al in last and al not in seen_here:
                            seen_here.add(al)
                            edges.append((last[al], ci, al))
            rv = T.link_value(c.get("ret_val", ""))
            if rv:
                last[rv] = ci
            nh.append(fn)
        if edges:
            arr = np.zeros((len(edges), 5), dtype=np.int64)
            for k_, (p, ci, v) in enumerate(edges):
                hA, hB, hv = h64(nh[p]), h64(nh[ci]), h64(v)
                names_tab[hA], names_tab[hB], vals_tab[hv] = nh[p], nh[ci], v
                arr[k_] = (p, ci, hA, hB, hv)
            ep_graphs.append((n, arr))
        else:
            ep_graphs.append((n, None))
        # ---------------- events
        evs = collections.defaultdict(list)                                          # group -> [(list name, event dict)]
        lists = [("file_access", ep.get("file_access") or []), ("registry_access", ep.get("registry_access") or []), ("process_events", ep.get("process_events") or [])]
        ne = ep.get("network_events") or {}
        lists += [("network_events.traffic", (ne.get("traffic") or []) if isinstance(ne, dict) else []), ("network_events.dns", (ne.get("dns") or []) if isinstance(ne, dict) else [])]
        for lname, lst in lists:
            if not isinstance(lst, list):
                continue
            for e in lst:
                ev = e.get("event") if isinstance(e, dict) else None
                key = (lname, ev if lname in ("file_access", "registry_access", "process_events") else None)
                if lname == "process_events":
                    PE[str(ev)] += 1
                g = T.EVENT_GROUP.get(key)
                if g is None:
                    UNM[(lname, str(ev))] += 1
                    e_total += 1
                    EV[(lname, str(ev))][0] += 1
                    continue
                evs[g].append((lname, ev, e))
        # ---------------- matching per group
        for g in set(evs) | {g for g in by_group if g in _EVENT_GROUPS}:
            ev_l, calls_l = evs.get(g, []), by_group.get(g, [])
            n_e, n_c = len(ev_l), len(calls_l)
            if n_e == 0 and n_c == 0:
                continue
            m_ = min(n_e, n_c)
            gg = G2[g]
            gg[0] += 1
            gg[1] += n_e
            gg[2] += n_c
            gg[3] += m_
            gg[4] += int(n_e > n_c)
            gg[5] += int(n_c > n_e)
            e_total += n_e
            e_matched += m_
            for i, (lname, ev, e) in enumerate(ev_l):
                kk = (lname, ev if lname in ("file_access", "registry_access", "process_events") else None)
                EV[(kk[0], str(kk[1]))][0] += 1
                if i < m_:
                    EV[(kk[0], str(kk[1]))][1] += 1
                    texts = [e.get(k) for k in T.EVENT_TEXT_KEYS[lname] if isinstance(e, dict) and nonempty(e.get(k))]
                    c = apis[calls_l[i]]
                    locs = [a for a in (c.get("args") or []) if T.is_locator(a)]
                    if texts and locs:
                        st = ln = False
                        for a in locs:
                            for t in texts:
                                s_, l_ = T.agree(a, t)
                                st, ln = st or s_, ln or l_
                        AG += (1, int(st), int(ln))
                        AG_by[T.GROUP_KIND[g]] += (1, int(st), int(ln))
                    if texts and n_c >= 2:                                                    # control (post hoc): only for pairs whose own call has a locator, as the main figure
                        c2 = apis[calls_l[(i + 1) % n_c]]
                        locs2 = [a_ for a_ in (c2.get("args") or []) if T.is_locator(a_)]
                        if locs and locs2:
                            st2 = ln2 = False
                            for a_ in locs2:
                                for t in texts:
                                    s_, l_ = T.agree(a_, t)
                                    st2, ln2 = st2 or s_, ln2 or l_
                            AGc += (1, int(st2), int(ln2))
                            AGc_by[T.GROUP_KIND[g]] += (1, int(st2), int(ln2))
            if n_e != n_c and len(MIS) < 2:
                MIS.append((g, row, ei, n_e, n_c, str(ev_l[0][2])[:160] if ev_l else ""))
        # ---------------- dropped fields
        for k, v in ep.items():
            if k in KEPT_TOP:
                continue
            if k == "process_events" or nonempty(v):
                if nonempty(v):
                    fields[k].extend(v if isinstance(v, list) else [v])
        for lname in ("file_access", "registry_access"):
            for e in ep.get(lname) or []:
                if isinstance(e, dict):
                    for sk, val in e.items():
                        if sk not in ("event", "path") and nonempty(val):
                            fields[f"{lname}.{sk}"].append(val)
        if isinstance(ne, dict):
            for k, v in ne.items():
                if k == "traffic":
                    for e in v or []:
                        if isinstance(e, dict):
                            for sk, val in e.items():
                                if sk not in ("server", "port") and nonempty(val):
                                    fields[f"network_events.traffic.{sk}"].append(val)
                elif nonempty(v):
                    fields[f"network_events.{k}"].extend(v if isinstance(v, list) else [v])
    q3 = {}
    for f, v in fields.items():
        nt, tr = n_tokens(str({f: v}))
        q3[f] = (len(v), nt, int(tr))
    return {"row": row, "cls": cls, "fam": fam, "n_calls": n_calls, "n_eps": len(eps), "ep_types": ep_types, "A": dict(A), "FN": dict(FN), "EX": EX, "G2": dict(G2), "EV": dict(EV), "AG": AG, "AG_by": dict(AG_by), "AGc": AGc, "AGc_by": dict(AGc_by),
            "UNM": dict(UNM), "MIS": MIS, "PE": dict(PE), "q3": q3, "e_total": e_total, "e_matched": e_matched, "graphs": ep_graphs, "names": names_tab, "vals": vals_tab}


# ----------------------------------------------------------------------------- Q0
def check_refilter(a, paths, classes, fams, n_calls_csv):
    sys.path.insert(0, ROOT)
    import measure_lengths as ML
    from baseline import callstore as CS
    nb = ML.Nebula(a.nebula)
    store = CS.CallStore.load(os.path.join(a.store, "all.npz"))
    rows = np.random.default_rng(13).choice(75298, 200, replace=False)
    bad = []
    for r in rows:
        d = _loads(open(paths[int(r)], "rb").read())
        rep = nb.report(ML.entry_points_of(d))
        names_raw = [str(c.get("api_name", "")).lower() for c in (rep.get("apis") or [])] if isinstance(rep, dict) else None
        i0, i1 = int(store.rep_seg[int(r)]), int(store.rep_seg[int(r) + 1])
        names_store = [store.names[int(x)] if int(x) >= 0 else "" for x in store.seg_name[i0 + 1:i1 - 1]]
        names_store = [str(x).lower() for x in names_store]
        if names_raw != names_store:
            bad.append((int(r), len(names_raw), len(names_store)))
    res = {"n_checked": 200, "n_different": len(bad), "different": bad[:10], "seed": 13}
    json.dump(res, open(os.path.join(a.out, "checks_refilter.json"), "w"), indent=1)
    print("Q0 re-filter check:", res, flush=True)
    if bad:
        open(os.path.join(a.out, "STOP.txt"), "w").write(f"Q0 failed: {len(bad)} of 200 re-filtered reports differ from the call store, e.g. {bad[:3]}\n")
        raise SystemExit("STOP: Q0 failed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--store", default=None, help="folder with all.npz (call store) for --check")
    ap.add_argument("--tokenizer", default=None, help="folder with tokenizer.model and vocab.json of bpe50k_fix (Q3 tokens)")
    ap.add_argument("--nebula", default=os.environ.get("NEBULA_ROOT", "/tmp/nebula_local"))
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--time", type=int, default=0)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    paths, classes, fams, ncsv = load_index(a.raw)
    if a.check:
        return check_refilter(a, paths, classes, fams, ncsv)
    n = a.time or a.limit or len(paths)
    jobs = [(i, paths[i], classes[i], fams[i]) for i in range(n)]
    t0 = time.time()
    recs, NAMES, VALS = [], {}, {}
    with Pool(a.procs, initializer=_init, initargs=(a.tokenizer, a.nebula)) as pool:
        for k, r in enumerate(pool.imap(process, jobs, chunksize=8)):
            NAMES.update(r.pop("names"))
            VALS.update(r.pop("vals"))
            recs.append(r)
            if (k + 1) % 5000 == 0:
                print(f"{k + 1}/{n} reports, {(time.time() - t0) / 60:.1f} min", flush=True)
    dt = time.time() - t0
    if a.time:
        print(f"timed {n} files with {a.procs} processes: {dt:.1f} s = {dt / n * 1000:.1f} ms per report; projection for 75,298 reports: {dt / n * 75298 / 3600:.2f} h of wall time, {dt / n * 75298 * a.procs / 3600:.2f} CPU-h")
        return
    rel = [os.path.relpath(p, a.raw) for p in paths[:n]]
    assert not any("testset" in x for x in rel), "an April path was read"
    with gzip.open(os.path.join(a.out, "raw_files_read.txt.gz"), "wt") as f:
        f.write("\n".join(rel) + "\n")
    pickle.dump({"records": recs, "n_calls_csv": ncsv[:n], "seconds": dt, "names": NAMES, "vals": VALS}, open(os.path.join(a.out, "pass1.pkl"), "wb"))
    print(f"done: {n} reports in {dt / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
