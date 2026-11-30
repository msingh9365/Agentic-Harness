"""
TIMELINE / GRAPH feasibility, post hoc (NOTES.md deviation 4e): do the functions of the process-injection chain of the motivating example occur in the January reports, and what do they return?   (OURS; trainset only)

    python -m baseline.tg_chain_scan --raw <dir with windows_emulation_trainset/> --out results/timeline_graph [--procs 4]

For every January report: which of OpenProcess, VirtualAllocEx, WriteProcessMemory, CreateRemoteThread (and the Nt equivalents) occur, and the ret_val of OpenProcess / VirtualAllocEx / CreateRemoteThread calls (small value < 0x100, or larger). Writes q4_injection_scan.md.
"""
import argparse
import collections
import os
from multiprocessing import Pool

import numpy as np

from baseline import tg_measure as M

FN = {"openprocess": "OpenProcess", "virtualallocex": "VirtualAllocEx", "writeprocessmemory": "WriteProcessMemory", "createremotethread": "CreateRemoteThread", "ntallocatevirtualmemory": "NtAllocateVirtualMemory",
      "ntwritevirtualmemory": "NtWriteVirtualMemory", "ntcreatethreadex": "NtCreateThreadEx", "ntopenprocess": "NtOpenProcess"}


def scan(job):
    row, path, cls, fam = job
    d = M._loads(open(path, "rb").read())
    eps = d["entry_points"] if isinstance(d, dict) and "entry_points" in d else d
    seen, rets = set(), collections.defaultdict(lambda: [0, 0])
    for ep in eps:
        for c in ep.get("apis") or []:
            f = str(c.get("api_name", "")).lower().rsplit(".", 1)[-1]
            if f in FN:
                seen.add(f)
                if f in ("openprocess", "virtualallocex", "createremotethread"):
                    v = str(c.get("ret_val", "")).lower()
                    big = v.startswith("0x") and int(v, 16) >= 0x100 if v.startswith("0x") and len(v) > 2 else False
                    rets[f][0 if big else 1] += 1
    return cls, fam, seen, dict(rets)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    paths, classes, fams, _ = M.load_index(a.raw)
    assert not any("testset" in p for p in paths)
    with Pool(a.procs) as pool:
        res = pool.map(scan, [(i, paths[i], classes[i], fams[i]) for i in range(len(paths))], chunksize=16)
    N = collections.Counter(c for c, _, _, _ in res)
    cnt = collections.defaultdict(collections.Counter)
    core = collections.Counter()
    ret = collections.defaultdict(lambda: np.zeros(2, dtype=np.int64))
    for cls, fam, seen, rets in res:
        for f in seen:
            cnt[cls][f] += 1
        if {"openprocess", "virtualallocex", "writeprocessmemory", "createremotethread"} <= seen:
            core[cls] += 1
        for f, v in rets.items():
            ret[(cls, f)] += v
    L = ["# Process-injection chain of the motivating example: does it occur in the January data? (post hoc, NOTES.md deviation 4e)", "",
         "Reports that contain at least one call of the function (all entry points), by class; and reports that contain ALL FOUR of OpenProcess, VirtualAllocEx, WriteProcessMemory, CreateRemoteThread.", "",
         "| function | benign reports | malware reports |", "|---|---|---|"]
    for f, name in FN.items():
        L.append(f"| {name} | {cnt['benign'][f]:,} ({100 * cnt['benign'][f] / N['benign']:.2f}%) | {cnt['malware'][f]:,} ({100 * cnt['malware'][f] / N['malware']:.2f}%) |")
    L.append(f"| **all four of the classic chain** | {core['benign']:,} | {core['malware']:,} |")
    L += ["", "Return values of OpenProcess / VirtualAllocEx / CreateRemoteThread calls: number of calls with a value >= 0x100 (usable as a link value) and with a smaller or non-hex value (excluded by the trivial-value rule):", "",
          "| function | class | ret_val >= 0x100 | ret_val < 0x100 or not hex |", "|---|---|---|---|"]
    for (cls, f), v in sorted(ret.items()):
        L.append(f"| {FN[f]} | {cls} | {int(v[0]):,} | {int(v[1]):,} |")
    open(os.path.join(a.out, "q4_injection_scan.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
