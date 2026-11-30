"""
TIMELINE / GRAPH feasibility (results/timeline_graph/NOTES.md): the tables, the constant filter, the graph statistics, the padding check and the signal check (CPU).   (OURS)

    python -m baseline.tg_report --pass1 <pass1.pkl of baseline/tg_measure.py> --raw <dir with windows_emulation_trainset/> --out results/timeline_graph [--skip-padding]

Phase A (from pass1 only): q1_args.md, q2_matching.md, q3_dropped_fields.md, q4_graph.md (graph statistics), the GO / NO-GO of the timeline and of the dropped fields.
Phase B: the padding check (raw reports of 2,000 + 2,000 sample reports and of the fold-9 padding pool are read again, trainset only; edited call lists exist in memory only).
Phase C: q5_signal.md (logistic regression on graph statistics, fold 9). Writes results.json and two figures. All definitions are in NOTES.md and baseline/tg_families.py.
"""
import argparse
import collections
import json
import os
import pickle
import time

import numpy as np

from baseline import tg_families as T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAL = ["backdoor", "coinminer", "dropper", "keylogger", "ransomware", "rat", "trojan"]
BEN = ["clean", "windows_syswow64"]                  # windows_syswow64 has label 0 (benign): NOTES.md deviation 1
VARIANTS = [("random", "prepend"), ("random", "insert"), ("natural", "prepend"), ("natural", "insert")]
K_PAD = 50
CONST_SHARE = 0.05


def md(rows, header):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def pct(a, b, d=1):
    return f"{100 * a / b:.{d}f}%" if b else "n/a"


def sel(recs, cls=None, fam=None):
    return [r for r in recs if (cls is None or r["cls"] == cls) and (fam is None or r["fam"] == fam)]


def segments():
    return [("all", None, None), ("benign", "benign", None), ("malware", "malware", None)] + [(f, "malware", f) for f in MAL] + [(f, "benign", f) for f in BEN]


# ============================================================================= graph machinery (shared by pass1 edges and the padding check)
def edges_of_calls(calls):
    """calls = list of (link value of ret_val or None, set of lower-case '0x...' args); returns [(A, B, value)] with A the nearest earlier producer"""
    last, out = {}, []
    for i, (rv, args) in enumerate(calls):
        if args and last:
            for a in args:
                p = last.get(a)
                if p is not None:
                    out.append((p, i, a))
        if rv:
            last[rv] = i
    return out


def comp_stats(n, edges):
    """edges = list/array of (A, B) with A < B among n nodes -> dict: linked nodes, component sizes (size >= 2), number of components (singletons included), longest chain (edges)"""
    if len(edges) == 0:
        return {"linked": 0, "sizes": [], "ncomp": n, "chain": 0, "edges": 0}
    parent = {}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    dp = {}
    for A, B in sorted((int(a), int(b)) for a, b in edges):
        for x in (A, B):
            if x not in parent:
                parent[x] = x
                dp[x] = 0
        ra, rb = find(A), find(B)
        if ra != rb:
            parent[ra] = rb
        if dp[A] + 1 > dp[B]:
            dp[B] = dp[A] + 1
    sizes = collections.Counter(find(x) for x in parent)
    return {"linked": len(parent), "sizes": sorted(sizes.values(), reverse=True), "ncomp": n - len(parent) + len(sizes), "chain": max(dp.values()), "edges": len(edges)}


def report_graph(rec, const_hashes):
    """per-report statistics from the stored per-EP edges; const_hashes = set of value hashes to drop (None = no filter)"""
    n_tot = linked = ncomp = edges = chain = 0
    sizes = []
    for n, arr in rec["graphs"]:
        n_tot += n
        if arr is not None and const_hashes is not None and len(const_hashes) and len(arr):
            arr = arr[~np.isin(arr[:, 4], const_hashes)]
        s = comp_stats(n, arr[:, :2] if arr is not None else [])
        linked += s["linked"]
        ncomp += s["ncomp"]
        edges += s["edges"]
        chain = max(chain, s["chain"])
        sizes += s["sizes"]
    return {"n": n_tot, "linked": linked, "share": (linked / n_tot) if n_tot else None, "ncomp": ncomp, "nontriv": len(sizes), "largest": max(sizes) if sizes else 1 if n_tot else 0, "chain": chain, "edges": edges, "sizes": sizes}


# ============================================================================= Phase A
def phase_a(P, out):
    recs, names, vals = P["records"], P["names"], P["vals"]
    N = len(recs)
    R = {"n_reports": N, "n_benign": len(sel(recs, "benign")), "n_malware": len(sel(recs, "malware"))}
    # ------------------------------------------------------------------ Q1
    L = ["# Q1: are paths, keys and addresses already in the API arguments?", "",
         "Calls of the file / registry / network / process families (`baseline/tg_families.py`), all 75,298 January reports, raw arguments. Per call: **locator** = at least one argument that reads as a path, key, URL, host or command; **text only** = readable text but no locator; **hex / numeric only** = every argument is hex, a number, empty or one character; **no arguments**. Readable = locator + text only.", ""]
    acc = collections.defaultdict(lambda: np.zeros(5, dtype=np.int64))
    for r in recs:
        for g, v in r["A"].items():
            acc[(r["cls"], r["fam"], g)] += v
    def agg(cls=None, fam=None, groups=None):
        t = np.zeros(5, dtype=np.int64)
        for (c, f, g), v in acc.items():
            if (cls is None or c == cls) and (fam is None or f == fam) and (groups is None or g in groups):
                t += v
        return t
    def row(lbl, t):
        n = int(t[0])
        return [lbl, f"{n:,}", pct(t[1], n), pct(t[1] + t[2], n), pct(t[3], n), pct(t[4], n)]
    hdr = ["", "calls", "locator", "readable (locator + text)", "hex / numeric only", "no arguments"]
    for kind, gl in T.Q1_GROUPS.items():
        rows = [row(lbl, agg(c, f, gl)) for lbl, c, f in [("all", None, None), ("benign", "benign", None), ("malware", "malware", None)]]
        L += [f"## {kind} calls ({', '.join(gl)})", "", md(rows, hdr), ""]
        rows = [row(f, agg("malware", f, gl)) for f in MAL if agg("malware", f, gl)[0]] + [row(f, agg("benign", f, gl)) for f in BEN if agg("benign", f, gl)[0]]
        L += [f"By family ({kind}; the first seven are malware, clean and windows_syswow64 are benign):", "", md(rows, ["family"] + hdr[1:]), ""]
        rows = [row(g, agg(None, None, [g])) for g in gl]
        L += [f"By API family ({kind}):", "", md(rows, ["API family"] + hdr[1:]), ""]
    FN = collections.defaultdict(lambda: np.zeros(2, dtype=np.int64))
    for r in recs:
        for k, v in r["FN"].items():
            FN[k] += v
    L += ["## The 15 most frequent functions of each group (calls; share with readable text)", ""]
    for kind in T.Q1_GROUPS:
        top = sorted([(k[1], v) for k, v in FN.items() if k[0] == kind], key=lambda x: -x[1][0])[:15]
        L += [f"**{kind}**", "", md([[f"`{f}`", f"{int(v[0]):,}", pct(v[1], v[0])] for f, v in top], ["function", "calls", "calls with readable text"]), ""]
    ex = collections.defaultdict(list)
    for r in recs:
        for kind, typ, txt in r["EX"]:
            ex[(kind, typ)].append(txt)
    rng = np.random.default_rng(11)
    L += ["## Three example calls of each kind (random choice from all candidates, numpy seed 11; single calls, arguments cut at 200 characters)", ""]
    for kind in T.Q1_GROUPS:
        for typ, lbl in (("locator", "arguments with a locator"), ("hex", "hex / numeric arguments only")):
            c = ex.get((kind, typ), [])
            pick = [c[i] for i in rng.choice(len(c), min(3, len(c)), replace=False)] if c else []
            L += [f"**{kind}, {lbl}**", ""] + [f"    {p}" for p in pick] + [""]
    open(os.path.join(out, "q1_args.md"), "w").write("\n".join(L) + "\n")
    R["q1"] = {k: {c: agg(c, None, gl).tolist() for c in (None, "benign", "malware")} for k, gl in T.Q1_GROUPS.items()}
    # ------------------------------------------------------------------ Q2
    L = ["# Q2: can events be matched to the calls that caused them?", "",
         "Per entry point and event group, the n-th event is matched to the n-th call of the API family (table `EVENT_GROUP` in `baseline/tg_families.py`). Events of a type that is not in the table are **unmapped and count as unmatched**.", ""]
    e_tot = sum(r["e_total"] for r in recs)
    e_mat = sum(r["e_matched"] for r in recs)
    UNM = collections.Counter()
    for r in recs:
        UNM.update(r["UNM"])
    unm_n = sum(UNM.values())
    R["q2"] = {"events": e_tot, "matched": e_mat, "unmapped": unm_n}
    rows = []
    for lbl, c, f in segments():
        rs = sel(recs, c, f)
        et, em = sum(r["e_total"] for r in rs), sum(r["e_matched"] for r in rs)
        with_ev = [r for r in rs if r["e_total"] > 0]
        allm = sum(1 for r in with_ev if r["e_matched"] == r["e_total"])
        rows.append([lbl, f"{len(rs):,}", f"{et:,}", pct(em, et), f"{len(with_ev):,}", pct(allm, len(with_ev))])
    L += ["## Overall, by class and by malware family", "", md(rows, ["", "reports", "events", "events matched (unmapped = unmatched)", "reports with events", "of these: ALL events matched"]), "",
          f"Events of unmapped types: {unm_n:,} of {e_tot:,} ({pct(unm_n, e_tot)}); events matched among the MAPPED types only: {pct(e_mat, e_tot - unm_n)}.", ""]
    EV = collections.defaultdict(lambda: np.zeros(2, dtype=np.int64))
    for r in recs:
        for k, v in r["EV"].items():
            EV[k] += v
    rows = [[f"{k[0]}", k[1], f"{int(v[0]):,}", f"{int(v[1]):,}", pct(v[1], v[0]), "mapped" if (k[0], None if k[0].startswith("network") else k[1]) in T.EVENT_GROUP else "**unmapped**"] for k, v in sorted(EV.items(), key=lambda x: -x[1][0])]
    L += ["## By event type", "", md(rows, ["list", "event", "events", "matched", "share", "table"]), ""]
    G2 = collections.defaultdict(lambda: np.zeros(7, dtype=np.int64))
    for r in recs:
        for g, v in r["G2"].items():
            G2[g] += v
    rows = [[g, f"{int(v[0]):,}", f"{int(v[1]):,}", f"{int(v[2]):,}", f"{int(v[3]):,}", pct(v[4], v[0]), pct(v[5], v[0])] for g, v in sorted(G2.items(), key=lambda x: -x[1][1])]
    L += ["## By group: events against calls of the family (entry points that have the group)", "", md(rows, ["group", "entry points", "events", "calls of the family", "matched", "EPs with MORE events than calls", "EPs with MORE calls than events"]), "",
          "Count mismatches are normal: a call of the family does not always produce an event (failed open, repeated read of an open file), and an event can come from an API outside the family. Examples of event surplus or call surplus (group, row, EP, events, calls, first event):", ""]
    mis = [m for r in recs for m in r["MIS"]]
    shown = collections.Counter()
    for m in mis:
        if shown[m[0]] < 5:
            shown[m[0]] += 1
            L.append(f"    {m[0]} row {m[1]} ep {m[2]}: {m[3]} events, {m[4]} calls, first event {m[5]}")
    L.append("")
    AG = sum((r["AG"] for r in recs), np.zeros(3, dtype=np.int64))
    AGb = collections.defaultdict(lambda: np.zeros(3, dtype=np.int64))
    for r in recs:
        for k, v in r["AG_by"].items():
            AGb[k] += v
    rows = [["all", f"{int(AG[0]):,}", pct(AG[1], AG[0]), pct(AG[2], AG[0])]] + [[k, f"{int(v[0]):,}", pct(v[1], v[0]), pct(v[2], v[0])] for k, v in AGb.items()]
    L += ["## Agreement of the matched event text with the call arguments", "", "Pairs whose call has a locator among its arguments; strict = equal after normalisation, lenient = equal or one contains the other (shorter >= 4 characters).", "",
          md(rows, ["event kind", "pairs with a locator", "strict agreement", "lenient agreement"]), ""]
    AGc = sum((r["AGc"] for r in recs), np.zeros(3, dtype=np.int64))
    AGcb = collections.defaultdict(lambda: np.zeros(3, dtype=np.int64))
    for r in recs:
        for k, v in r["AGc_by"].items():
            AGcb[k] += v
    rows = [["all", f"{int(AGc[0]):,}", pct(AGc[1], AGc[0]), pct(AGc[2], AGc[0])]] + [[k, f"{int(v[0]):,}", pct(v[1], v[0]), pct(v[2], v[0])] for k, v in AGcb.items()]
    L += ["## Post hoc control: the same events against a DIFFERENT call of the same family (the next call of the family in the entry point; pairs where both calls have a locator)", "",
          "If the agreement above were only an artefact of the shared prefix of paths and keys, this table would show similar values. Not used in any GO test.", "", md(rows, ["event kind", "pairs", "strict agreement", "lenient agreement"]), ""]
    R["q2"]["control"] = {"pairs": int(AGc[0]), "strict": int(AGc[1]) / max(1, int(AGc[0])), "lenient": int(AGc[2]) / max(1, int(AGc[0]))}
    time_go = (e_mat / e_tot >= 0.90) and (AG[2] / max(1, AG[0]) >= 0.95)
    R["q2"].update({"share_matched": e_mat / e_tot if e_tot else None, "share_matched_mapped_only": e_mat / max(1, e_tot - unm_n), "agree_pairs": int(AG[0]), "agree_strict": int(AG[1]) / max(1, int(AG[0])),
                    "agree_lenient": int(AG[2]) / max(1, int(AG[0])), "GO": bool(time_go)})
    L += ["## GO / NO-GO of the timeline", "", f"- events matched (all events, unmapped = unmatched): **{pct(e_mat, e_tot)}** (threshold 90%) -> {'pass' if e_mat / e_tot >= 0.90 else 'FAIL'}",
          f"- lenient agreement of the matched text: **{pct(AG[2], AG[0])}** (threshold 95%) -> {'pass' if AG[2] / max(1, AG[0]) >= 0.95 else 'FAIL'}", f"- **{'GO' if time_go else 'NO-GO'}**", ""]
    open(os.path.join(out, "q2_matching.md"), "w").write("\n".join(L) + "\n")
    # ------------------------------------------------------------------ Q3
    fields = collections.defaultdict(lambda: {"present": collections.defaultdict(int), "items": [], "tokens": [], "trunc": 0})
    for r in recs:
        for f, (ni, nt, tr) in r["q3"].items():
            d = fields[f]
            d["present"][(r["cls"], r["fam"])] += 1
            d["items"].append(ni)
            d["tokens"].append(nt)
            d["trunc"] += tr
    tot = collections.Counter((r["cls"], r["fam"]) for r in recs)
    nb, nm = R["n_benign"], R["n_malware"]
    rows, worth, R["q3"] = [], [], {}
    for f, d in sorted(fields.items(), key=lambda x: -sum(x[1]["present"].values())):
        pb = sum(v for (c, _), v in d["present"].items() if c == "benign") / nb
        pm = sum(v for (c, _), v in d["present"].items() if c == "malware") / nm
        w = (max(pb, pm) >= 0.05) and (abs(pb - pm) >= 0.05)
        if w:
            worth.append(f)
        rows.append([f"`{f}`", pct(sum(d["present"].values()), N), f"{100 * pb:.1f}%", f"{100 * pm:.1f}%", f"{100 * (pm - pb):+.1f}", f"{np.median(d['items']):.0f}", f"{np.median(d['tokens']):.0f}", f"{np.mean(d['tokens']):.0f}", d["trunc"], "**yes**" if w else "no"])
        R["q3"][f] = {"present_benign": pb, "present_malware": pm, "median_items": float(np.median(d["items"])), "median_tokens": float(np.median(d["tokens"])), "worth": bool(w)}
    L = ["# Q3: what do the fields that Nebula drops hold?", "",
         "Presence = non-empty in at least one entry point. Items and extra tokens (the field added as `{'<field>': <items>}` to the filtered report, corrected tokenizer bpe50k_fix) are medians among the reports that have the field. 'Worth adding' = present in >= 5% of the reports of some class AND the presence differs between benign and malware by >= 5 points.", "",
         md(rows, ["field", "reports with it", "benign", "malware", "malware - benign (points)", "median items", "median extra tokens", "mean extra tokens", "texts cut at 2M characters", "worth adding"]), ""]
    fam_rows = []
    for f in [x[0].strip("`") for x in rows][:14]:
        d = fields[f]
        fam_rows.append([f"`{f}`"] + [f"{100 * d['present'].get(('malware', fm), 0) / tot[('malware', fm)]:.1f}%" for fm in MAL] + [f"{100 * d['present'].get(('benign', fm), 0) / tot[('benign', fm)]:.1f}%" for fm in BEN])
    L += ["## Presence by family (the 14 most common fields; the last two columns are the benign families)", "", md(fam_rows, ["field"] + MAL + BEN), ""]
    PE = collections.Counter()
    for r in recs:
        PE.update(r["PE"])
    L += ["## Event values inside `process_events` (events over all reports)", "", md([[k, f"{v:,}"] for k, v in PE.most_common(15)], ["event", "events"]), ""]
    R["q3_worth_adding"] = worth
    L += [f"Fields that pass the 'worth adding' rule: {', '.join('`' + w + '`' for w in worth) if worth else 'none'}.", ""]
    open(os.path.join(out, "q3_dropped_fields.md"), "w").write("\n".join(L) + "\n")
    return R


# ============================================================================= Q4 graph statistics
def phase_q4(P, out, R):
    recs, names, vals = P["records"], P["names"], P["vals"]
    N = len(recs)
    cnt_edges, cnt_reports = collections.Counter(), collections.Counter()
    pair_all = collections.defaultdict(collections.Counter)
    for r in recs:
        seen = set()
        for n, arr in r["graphs"]:
            if arr is not None:
                for h, c in zip(*np.unique(arr[:, 4], return_counts=True)):
                    cnt_edges[int(h)] += int(c)
                    seen.add(int(h))
        for h in seen:
            cnt_reports[h] += 1
    total_edges = sum(cnt_edges.values())
    const = {h for h, c in cnt_reports.items() if c > CONST_SHARE * N}
    const_arr = np.array(sorted(const), dtype=np.int64)
    R["q4"] = {"edges": total_edges, "distinct_values": len(cnt_edges), "n_constants": len(const), "constant_edge_share": sum(cnt_edges[h] for h in const) / max(1, total_edges)}
    L = ["# Q4: the call dependency graph", "",
         f"Edge A -> B: a later call B has an argument equal to the link value (non-null `ret_val`, >= 0x100, not 0xffffffff / 0xffffffffffffffff) of the nearest earlier call A, within one entry point. Sample: all {N:,} January reports. **Global constant** = a link value that creates an edge in more than {CONST_SHARE:.0%} of the reports ({int(CONST_SHARE * N):,} reports); {len(const)} values qualify and create {100 * R['q4']['constant_edge_share']:.1f}% of all {total_edges:,} edges ({len(cnt_edges):,} distinct link values).", "",
         "## The 30 most frequent link values", ""]
    rows = []
    for h, c in cnt_edges.most_common(30):
        rows.append([f"`{vals[h]}`", f"{c:,}", f"{100 * c / total_edges:.1f}%", f"{cnt_reports[h]:,}", f"{100 * cnt_reports[h] / N:.1f}%", "**constant**" if h in const else "no"])
    L += [md(rows, ["value", "edges", "share of all edges", "reports it links in", "share of reports", "flag"]), "",
          f"The 30 values together create {100 * sum(c for _, c in cnt_edges.most_common(30)) / total_edges:.1f}% of all edges.", ""]
    # per-report statistics, without and with the constant filter
    stats = {}
    for mode, cs in (("without", None), ("with", const_arr)):
        stats[mode] = [report_graph(r, cs) for r in recs]
    R["_stats"] = stats
    hdr = ["", "reports with >= 1 call", "linked calls: median", "linked calls: mean", "Q1 / Q3", "components (incl. single calls): median", "non-trivial components: median", "largest component: median", "longest chain: median", "longest chain: p90", "edges per call (mean)"]
    for mode in ("with", "without"):
        rows = []
        for lbl, c, f in segments():
            idx = [i for i, r in enumerate(recs) if (c is None or r["cls"] == c) and (f is None or r["fam"] == f) and stats[mode][i]["n"] > 0]
            sh = np.array([stats[mode][i]["share"] for i in idx])
            nt = np.array([stats[mode][i]["nontriv"] for i in idx])
            lg = np.array([stats[mode][i]["largest"] for i in idx])
            ch = np.array([stats[mode][i]["chain"] for i in idx])
            nc = np.array([stats[mode][i]["ncomp"] for i in idx])
            ed = np.array([stats[mode][i]["edges"] / stats[mode][i]["n"] for i in idx])
            rows.append([lbl, f"{len(idx):,}", f"{100 * np.median(sh):.1f}%", f"{100 * sh.mean():.1f}%", f"{100 * np.percentile(sh, 25):.1f}% / {100 * np.percentile(sh, 75):.1f}%", f"{np.median(nc):.0f}", f"{np.median(nt):.0f}", f"{np.median(lg):.0f}", f"{np.median(ch):.0f}", f"{np.percentile(ch, 90):.0f}", f"{ed.mean():.3f}"])
            R["q4"][f"{mode}|{lbl}"] = {"median_linked_share": float(np.median(sh)), "mean_linked_share": float(sh.mean()), "median_nontrivial": float(np.median(nt)), "median_largest": float(np.median(lg)), "median_chain": float(np.median(ch)), "n": len(idx)}
        L += [f"## Per-report statistics, {'WITH the constant filter (the graph used for the GO test)' if mode == 'with' else 'WITHOUT the constant filter'}", "", md(rows, hdr), ""]
    # pairs
    names_of = lambda h: names[h]
    for mode, cs in (("with", const_arr), ("without", None)):
        pc = {"benign": collections.Counter(), "malware": collections.Counter()}
        for r in recs:
            for n, arr in r["graphs"]:
                if arr is None or not len(arr):
                    continue
                a = arr if cs is None else arr[~np.isin(arr[:, 4], cs)]
                if len(a):
                    keys, cnts = np.unique(a[:, 2:4], axis=0, return_counts=True)
                    for (x, y), c in zip(keys, cnts):
                        pc[r["cls"]][(int(x), int(y))] += int(c)
        tb, tm = sum(pc["benign"].values()), sum(pc["malware"].values())
        if mode == "with":
            R["_pairs_with"] = pc
        L += [f"## The 20 most frequent linked API-name pairs A -> B, {'constant edges removed' if mode == 'with' else 'no filter'}", ""]
        for cl, t in (("benign", tb), ("malware", tm)):
            L += [f"**{cl}** ({t:,} edges)", "", md([[f"{names_of(a)} -> {names_of(b)}", f"{c:,}", f"{100 * c / t:.1f}%"] for (a, b), c in pc[cl].most_common(20)], ["pair", "edges", "share of the class's edges"]), ""]
    # ---- post hoc (NOTES.md deviation 4): threshold sensitivity and what the top values are
    sens = []
    for thr in (0.01, 0.05, 0.20, 0.50, None):
        cset = np.array(sorted(h for h, c in cnt_reports.items() if c > thr * N), dtype=np.int64) if thr is not None else None
        sh_m = np.array([report_graph(r, cset)["share"] for r in recs if r["cls"] == "malware"])
        sh_b = np.array([report_graph(r, cset)["share"] for r in recs if r["cls"] == "benign"])
        sens.append([("no filter" if thr is None else f"> {thr:.0%} of reports" + (" (pre-registered)" if thr == 0.05 else "")), 0 if cset is None else len(cset), f"{100 * np.median(sh_m):.1f}%", f"{100 * np.mean(sh_m):.1f}%", f"{100 * np.median(sh_b):.1f}%"])
    R["q4"]["sensitivity"] = sens
    top10 = [h for h, _ in cnt_edges.most_common(10)]
    prod, cons = {h: collections.Counter() for h in top10}, {h: collections.Counter() for h in top10}
    for r in recs:
        for n, arr in r["graphs"]:
            if arr is None:
                continue
            for h in top10:
                m = arr[:, 4] == h
                if m.any():
                    for x in arr[m, 2]:
                        prod[h][int(x)] += 1
                    for x in arr[m, 3]:
                        cons[h][int(x)] += 1
    L += ["## Post hoc: the constant-filter threshold and what the top values are (not used in the GO test)", "",
          "Median share of linked calls per report for other thresholds of the 'global constant' rule (same edges, same nearest-producer rule):", "",
          md(sens, ["rule", "values removed", "malware: median linked calls", "malware: mean", "benign: median linked calls"]), "",
          "The 10 most frequent link values, the three functions that produce them (A) and the three that use them (B):", "",
          md([[f"`{vals[h]}`", ", ".join(f"{names[a]} ({c:,})" for a, c in prod[h].most_common(3)), ", ".join(f"{names[b]} ({c:,})" for b, c in cons[h].most_common(3))] for h in top10], ["value", "produced by", "used by"]), ""]
    # ---- post hoc (NOTES.md deviation 4d): the process-injection chain of the motivating example
    from baseline.tg_measure import h64
    fn = ["openprocess", "virtualallocex", "writeprocessmemory", "createremotethread"]
    H = {n: h64(n) for n in fn}
    chain_pairs = [(fn[i], fn[j]) for i in range(4) for j in range(i + 1, 4)]
    rows = []
    for mode, cs in (("with filter", const_arr), ("no filter", None)):
        for cl in ("benign", "malware"):
            line = [mode, cl]
            for a_, b_ in chain_pairs:
                ne = nr = 0
                for r in recs:
                    if r["cls"] != cl:
                        continue
                    hit = 0
                    for n, arr in r["graphs"]:
                        if arr is None or not len(arr):
                            continue
                        a2 = arr if cs is None else arr[~np.isin(arr[:, 4], cs)]
                        k = int(((a2[:, 2] == H[a_]) & (a2[:, 3] == H[b_])).sum())
                        hit += k
                    ne += hit
                    nr += int(hit > 0)
                line.append(f"{ne:,} edges in {nr:,} reports")
            rows.append(line)
    L += ["", "Post hoc: edges between the functions of the process-injection chain of the motivating example (edge A -> B between the two functions, anywhere in the report; not used in the GO test):", "",
          md(rows, ["graph", "class"] + [f"{a_} -> {b_}" for a_, b_ in chain_pairs]), ""]
    open(os.path.join(out, "q4_graph.md"), "w").write("\n".join(L) + "\n")
    R["_const"] = const
    R["_const_arr"] = const_arr
    # figure: component sizes
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    bins = np.unique(np.round(np.logspace(np.log10(2), np.log10(3000), 22)).astype(int))
    for k, mode in enumerate(("without", "with")):
        for cl, col in (("benign", "#0072B2"), ("malware", "#D55E00")):
            sz = [s for i, r in enumerate(recs) if r["cls"] == cl for s in stats[mode][i]["sizes"]]
            nrep = sum(1 for r in recs if r["cls"] == cl)
            h, _ = np.histogram(sz, bins=bins)
            ax[k].step(bins[:-1], h / nrep, where="post", color=col, label=f"{cl} ({len(sz):,} components)")
        ax[k].set_xscale("log")
        ax[k].set_yscale("log")
        ax[k].set_title(f"{mode} constant filter", fontsize=9)
        ax[k].set_xlabel("size of a non-trivial component (calls)")
    ax[0].set_ylabel("components per report")
    ax[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig_component_sizes.png"), dpi=130)
    plt.close(fig)
    return R


# ============================================================================= Phase B: padding check
def merged_calls(path):
    from baseline.tg_measure import _loads
    assert "testset" not in path, "an April path"
    d = _loads(open(path, "rb").read())
    eps = d["entry_points"] if isinstance(d, dict) and "entry_points" in d else d
    return [c for ep in eps for c in (ep.get("apis") or [])]


def prep(c):
    rv = T.link_value(c.get("ret_val", ""))
    args = {a.lower() for a in (c.get("args") or []) if isinstance(a, str) and a[:2] in ("0x", "0X")}
    return rv, args


def natural_draws(rng, k, pool_n_apis):
    """The natural-order padding rule of branch gpu-ablations (baseline/make_pad.py natural_draws, written for the ablations job; `nebula-baseline` does not have it, so it is repeated here with the same logic): one pool report uniformly, then a
    contiguous run of k calls of it (start uniform over the n - k + 1 valid starts); if the report has fewer than k calls take all of them and draw the rest from further pool reports (again contiguous runs)."""
    draws = []
    while len(draws) < k:
        r = int(rng.integers(len(pool_n_apis)))
        n, need = int(pool_n_apis[r]), k - len(draws)
        if n <= need:
            draws += [(r, j) for j in range(n)]
        else:
            st = int(rng.integers(0, n - need + 1))
            draws += [(r, st + j) for j in range(need)]
    return draws


def padding_plan(rng, kind, mode, k, n, pool_n):
    if kind == "random":
        draws = []
        for _ in range(k):
            r = int(rng.integers(len(pool_n)))
            draws.append((r, int(rng.integers(pool_n[r]))))
        gaps = np.sort(rng.integers(0, n + 1, k)) if mode == "insert" else None
    else:
        draws = natural_draws(rng, k, pool_n)
        gaps = np.full(k, int(rng.integers(0, n + 1))) if mode == "insert" else None
    return draws, gaps


def phase_b(P, raw, out, R, const_vals, trn, skip=False):
    recs = P["records"]
    rng0 = np.random.default_rng(12)
    ok = [i for i, r in enumerate(recs) if r["n_calls"] >= 1]
    chosen = {cl: sorted(rng0.choice([i for i in ok if recs[i]["cls"] == cl], 2000, replace=False).tolist()) for cl in ("malware", "benign")}
    paths = P["paths"]
    pool_rows = [int(i) for i in trn if recs[int(i)]["cls"] == "benign" and recs[int(i)]["n_calls"] >= 1]
    assert len(pool_rows) == 21507, len(pool_rows)
    pool_n = np.array([recs[i]["n_calls"] for i in pool_rows], dtype=np.int64)
    # plans
    plans = {}
    need = collections.defaultdict(set)
    for cl, rows in chosen.items():
        for i in rows:
            for vi, (kind, mode) in enumerate(VARIANTS):
                rng = np.random.default_rng([9100, i, vi])
                dr, gp = padding_plan(rng, kind, mode, K_PAD, recs[i]["n_calls"], pool_n)
                plans[(i, vi)] = (dr, gp)
                for pr, c in dr:
                    need[pool_rows[pr]].add(c)
    pool_calls = {}
    for r, idx in need.items():
        cl = merged_calls(paths[r])
        for c in idx:
            pool_calls[(r, c)] = prep(cl[c])
    res = {}
    for cl, rows in chosen.items():
        for vi, (kind, mode) in enumerate(VARIANTS):
            acc = {f: {"ins": 0, "to_orig": 0, "any": 0, "merged_reports": 0, "split_reports": 0, "delta_comp": 0, "n": 0} for f in ("without", "with")}
            for i in rows:
                orig = [prep(c) for c in merged_calls(paths[i])]
                n = len(orig)
                dr, gp = plans[(i, vi)]
                ins = [pool_calls[(pool_rows[pr], c)] for pr, c in dr]
                if mode == "prepend":
                    seq = ins + orig
                    is_ins = [True] * K_PAD + [False] * n
                else:
                    seq, is_ins, prev = [], [], 0
                    for call, g in zip(ins, gp):
                        seq += orig[prev:int(g)]
                        is_ins += [False] * (int(g) - prev)
                        seq.append(call)
                        is_ins.append(True)
                        prev = int(g)
                    seq += orig[prev:]
                    is_ins += [False] * (n - prev)
                is_ins = np.array(is_ins)
                e_pad = edges_of_calls(seq)
                e_org = edges_of_calls(orig)
                orig_pos = np.where(~is_ins)[0]
                for f in ("without", "with"):
                    ep_ = [(a, b) for a, b, v in e_pad if f == "without" or v not in const_vals]
                    eo_ = [(a, b) for a, b, v in e_org if f == "without" or v not in const_vals]
                    linked_orig = set()
                    linked_any = set()
                    for a, b in ep_:
                        if is_ins[a] != is_ins[b]:
                            linked_orig.add(a if is_ins[a] else b)
                        for x in (a, b):
                            if is_ins[x]:
                                linked_any.add(x)
                    # components of the original nodes before and after
                    before = comp_stats(n, eo_)["ncomp"]
                    par = list(range(len(seq)))

                    def find(x):
                        while par[x] != x:
                            par[x] = par[par[x]]
                            x = par[x]
                        return x
                    for a, b in ep_:
                        ra, rb = find(a), find(b)
                        if ra != rb:
                            par[ra] = rb
                    after = len({find(int(x)) for x in orig_pos})
                    d = acc[f]
                    d["ins"] += K_PAD
                    d["to_orig"] += len(linked_orig)
                    d["any"] += len(linked_any)
                    d["merged_reports"] += int(after < before)
                    d["split_reports"] += int(after > before)
                    d["delta_comp"] += before - after
                    d["n"] += 1
            res[(cl, vi)] = acc
        print(f"padding check: {cl} done", flush=True)
    R["padding"] = {f"{cl}|{kind}|{mode}": {f: v for f, v in res[(cl, vi)].items()} for cl in chosen for vi, (kind, mode) in enumerate(VARIANTS)}
    rows = []
    for cl in ("benign", "malware"):
        for vi, (kind, mode) in enumerate(VARIANTS):
            for f in ("with", "without"):
                d = res[(cl, vi)][f]
                rows.append([cl, f"{kind} {mode}", f, f"{100 * d['to_orig'] / d['ins']:.2f}%", f"{100 * d['any'] / d['ins']:.2f}%", f"{d['delta_comp'] / d['n']:+.2f}", f"{100 * d['merged_reports'] / d['n']:.1f}%", f"{100 * d['split_reports'] / d['n']:.1f}%"])
    graph_pass = all(res[(cl, vi)]["with"]["to_orig"] / res[(cl, vi)]["with"]["ins"] <= 0.10 for cl in ("benign", "malware") for vi in range(4))
    R["padding_pass"] = bool(graph_pass)
    L = ["", "## Padding check", "",
         f"{K_PAD} calls inserted in memory into {len(chosen['malware']):,} malware and {len(chosen['benign']):,} benign January reports (numpy seed 12, reports with >= 1 call), the merged call list of the report as Nebula sees it; random or natural-order padding, prepend or insert; calls from the raw call lists of the {len(pool_rows):,} benign reports with >= 1 call of the fold-9 training part. Graph rebuilt with the same rules on the merged list (nearest earlier producer). 'Linked to original' = share of the inserted calls that have an edge to an original call; 'any edge' also counts edges to other inserted calls. 'Original components change' = original components before minus the number of distinct components that hold original calls after (positive = components of the original report are merged by inserted calls; negative = split, which happens when an inserted call re-produces a value and takes over the 'nearest producer' role).", "",
         md(rows, ["class", "padding", "constant filter", "inserted calls linked to an ORIGINAL call", "inserted calls with ANY edge", "original components: mean change", "reports with components merged", "reports with components split"]), "",
         f"**Graph part (ii) of the GO test (<= 10% of inserted calls linked to an original call, constant filter, all eight cells): {'pass' if graph_pass else 'FAIL'}.**", ""]
    # figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 3.4))
    w = 0.2
    for k, (cl, col) in enumerate((("benign", "#0072B2"), ("malware", "#D55E00"))):
        for j, f in enumerate(("without", "with")):
            vals_ = [100 * res[(cl, vi)][f]["to_orig"] / res[(cl, vi)][f]["ins"] for vi in range(4)]
            ax.bar(np.arange(4) + (k * 2 + j - 1.5) * w, vals_, w, color=col, alpha=1.0 if f == "with" else 0.45, label=f"{cl}, {f} constant filter")
    ax.axhline(10, color="k", lw=0.8, ls="--")
    ax.set_xticks(range(4))
    ax.set_xticklabels([f"{k}\n{m}" for k, m in VARIANTS], fontsize=8)
    ax.set_ylabel("inserted calls linked to an original call (%)")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig_padding_linked.png"), dpi=130)
    plt.close(fig)
    with open(os.path.join(out, "q4_graph.md"), "a") as f:
        f.write("\n".join(L) + "\n")
    return R


# ============================================================================= Phase C: signal
def phase_c(P, out, R, trn, val):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from baseline import common as C
    recs = P["records"]
    y = np.array([0 if r["cls"] == "benign" else 1 for r in recs])
    L = ["# Q5: is there signal? (descriptive, January fold 9)", "",
         "Logistic regression (C = 1, L2, features standardised with the training mean and SD, `max_iter` 2,000, no other tuning) on per-report graph statistics only: share of linked calls, number of components, number of non-trivial components, largest component, longest chain, edges per call, and the counts of the 50 most frequent linked API-name pairs (chosen on the training part). Trained on the fold-9 training part (66,580 reports), evaluated on the validation part (8,718). Not a model for the thesis.", ""]
    rows = []
    for mode in ("with", "without"):
        st = R["_stats"][mode]
        const = R["_const_arr"] if mode == "with" else None
        base = np.array([[(s["share"] or 0.0), s["ncomp"], s["nontriv"], s["largest"], s["chain"], s["edges"] / max(1, s["n"])] for s in st], dtype=np.float64)
        pc = [collections.Counter() for _ in recs]
        for i, r in enumerate(recs):
            for n, arr in r["graphs"]:
                if arr is None or not len(arr):
                    continue
                a = arr if const is None else arr[~np.isin(arr[:, 4], const)]
                if len(a):
                    keys, cnts = np.unique(a[:, 2:4], axis=0, return_counts=True)
                    for (x, yv), c in zip(keys, cnts):
                        pc[i][(int(x), int(yv))] += int(c)
        tot = collections.Counter()
        for i in trn:
            tot.update(pc[int(i)])
        top = [k for k, _ in tot.most_common(50)]
        X = np.hstack([base, np.array([[pc[i].get(k, 0) for k in top] for i in range(len(recs))], dtype=np.float64)])
        sc = StandardScaler().fit(X[trn])
        clf = LogisticRegression(C=1.0, max_iter=2000).fit(sc.transform(X[trn]), y[trn])
        z = clf.decision_function(sc.transform(X[val]))
        from sklearn.metrics import roc_auc_score
        auc, pauc = float(roc_auc_score(y[val], z)), float(C.pauc(y[val], z))
        # reference: the same classifier on the number of calls only
        rows.append([mode, f"{auc:.4f}", f"{pauc:.4f}", f"{(base[:, 0] > 0).mean() * 100:.1f}%"])
        R.setdefault("q5", {})[mode] = {"auc": auc, "pauc@1e-2": pauc}
    n_only = np.array([[r["n_calls"]] for r in recs], dtype=np.float64)
    sc = StandardScaler().fit(n_only[trn])
    clf = LogisticRegression(C=1.0, max_iter=2000).fit(sc.transform(n_only[trn]), y[trn])
    from sklearn.metrics import roc_auc_score
    z = clf.decision_function(sc.transform(n_only[val]))
    R["q5"]["calls_only"] = {"auc": float(roc_auc_score(y[val], z)), "pauc@1e-2": float(C.pauc(y[val], z))}
    L += [md(rows, ["graph", "validation AUC", "validation pAUC@1e-2 (normalised)", "reports with any linked call"]), "",
          f"For scale: the same classifier on the number of calls only has validation AUC {R['q5']['calls_only']['auc']:.4f}, pAUC@1e-2 {R['q5']['calls_only']['pauc@1e-2']:.4f}. Chance AUC is 0.5, chance pAUC@1e-2 is 0.005; the Transformer models reach validation pAUC@1e-2 of about 0.45 to 0.6 on this fold (`results/groupsplit/`).", ""]
    open(os.path.join(out, "q5_signal.md"), "w").write("\n".join(L) + "\n")
    return R


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pass1", required=True)
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--skip-padding", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    P = pickle.load(open(a.pass1, "rb"))
    from baseline import groupsplit as G, tg_measure as M
    paths, _, _, _ = M.load_index(a.raw)
    P["paths"] = paths
    trn, val = G.val_slice(os.path.join(ROOT, "results", "groupsplit", "split.npz"), os.path.join(ROOT, "results", "groupsplit", "split_hash.json"))
    n_csv = P["n_calls_csv"]
    diff = int(sum(1 for r in P["records"] if r["n_calls"] != n_csv[r["row"]]))
    R = phase_a(P, a.out)
    R["calls_differ_from_reports_csv"] = diff
    R = phase_q4(P, a.out, R)
    if not a.skip_padding:
        const_vals = {P["vals"][h] for h in R["_const"]}
        R = phase_b(P, a.raw, a.out, R, const_vals, trn)
    R = phase_c(P, a.out, R, trn, val)
    out = {k: v for k, v in R.items() if not k.startswith("_")}
    out["verdicts"] = {"timeline_GO": R["q2"]["GO"], "graph_part_i_median_linked_malware_with_filter": R["q4"]["with|malware"]["median_linked_share"], "graph_part_i_pass": R["q4"]["with|malware"]["median_linked_share"] >= 0.20,
                       "graph_part_ii_pass": R.get("padding_pass"), "dropped_fields_worth_adding": R["q3_worth_adding"]}
    json.dump(out, open(os.path.join(a.out, "results.json"), "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    print(json.dumps(out["verdicts"], indent=1))


if __name__ == "__main__":
    main()
