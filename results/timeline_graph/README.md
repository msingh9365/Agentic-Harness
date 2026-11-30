# Timeline and call-dependency graph: does the data support the two ideas? (CPU feasibility, January only)

All **75,298 January reports** were read from the raw Speakeasy JSON (24,668 benign: `clean` 24,433 + `windows_syswow64` 235; 50,630 malware in 7 families; 16.0 million API calls, median 184 per report). No April file was opened (`raw_files_read.txt.gz` lists the 75,298 paths read; none contains `testset`). No model was trained. Everything was pre-registered in `NOTES.md` before any statistic was computed; the deviations are listed at its end and at the end of this file.

## Summary in plain English

**1. Can events be put back on the timeline? Yes for files, registry keys and processes; not for network traffic.** Each file, registry and process event in the raw report comes from an API call, and matching "the n-th event of a kind to the n-th call of that API family" works: **95.9% of all 86,779 events are matched to a call** (threshold 90%), and in 99.1% of the reports with events every event is matched. Where the matched call carries the path as text, the event's path agrees with it in **99.3% of 59,275 pairs** (threshold 95%; this is the lenient test, "equal or one contains the other"). The strict test (equal after normalisation) gives 98.7% for files and 81.4% for processes, but 0% for registry keys, because the event holds the full key (`HKEY_LOCAL_MACHINE\SOFTWARE\...`) while the call holds the hive and the subkey as two arguments. A control (the same events compared with a *different* call of the same family) gives 3.4% for files and 0.1% for processes, so for those two the agreement really shows that the right call was found; for registry keys the control still reaches 64.8%, so the registry evidence is weaker (the right call is matched far more often than a wrong one, 99.9% against 64.8%, but the test cannot be very sharp). The weak part is network traffic: 3,893 traffic events but only 695 calls of the network families, 17.7% matched. **Verdict: GO** by the pre-registered rule, with those two caveats.

**2. Is the dependency graph real, and does padding stay isolated? The graph is real but thin; padding does stay isolated. Verdict: NO-GO, because of the first test.** Linking a later call to the call that returned one of its arguments gives 5.9 million edges, but **78.5% of them come from only 30 values**: module base addresses (`GetModuleHandle` / `LoadLibrary` -> `GetProcAddress`), heap handles (`GetProcessHeap` -> `HeapAlloc`), the ANSI code page 0x4e4 (`GetACP` -> `MultiByteToWideChar`) and locale numbers. With the pre-registered rule that removes values that link calls in more than 5% of the reports (43 values, 75.7% of all edges), the median share of linked calls in malware reports is **6.4%** (benign 2.3%), far below the required 20%; with no filter it is 44.7% (benign 31.5%). The filter threshold matters a lot (20% of reports: 25.9%; 50%: 30.4%), and several of the removed values are real handles that the emulator hands out in every run, so this NO-GO says "the dependencies that are specific to one report are few", not "there are none". Chains are short (median longest chain 1 edge with the filter, 90th percentile 3). The second test passes clearly: after inserting 50 calls (random or natural-order, prepended or inserted), **at most 0.27% of the inserted calls get an edge to an original call** with the constant filter in every one of the eight cells (at most 9.96% without it). Inserted natural-order runs do link to each other (8 to 10% of inserted calls have some edge, because a contiguous run of real calls contains real chains), but they form their own islands; with the filter the original report's components are merged by inserted calls in at most 1.0% of the reports and split in at most 0.8%. The classic injection chain of the motivating example (`OpenProcess` -> `VirtualAllocEx` -> `WriteProcessMemory` -> `CreateRemoteThread`) is **not in this data**: `CreateRemoteThread` appears in 0 reports, `WriteProcessMemory` in 1, `VirtualAllocEx` in 40 malware reports. A logistic regression on graph statistics alone reaches validation AUC 0.805 and pAUC@1e-2 0.175 on fold 9 (the number of calls alone: 0.479 and 0.010), a real but modest signal compared with the Transformers (pAUC@1e-2 of about 0.45 to 0.6).

**3. Which dropped fields matter?** By the rule (present in at least 5% of the reports of a class and different by at least 5 points between benign and malware), seven fields are worth a look: `dropped_files` (15.7% of malware reports, 0.7% of benign; median 59 extra tokens), `file_access.data` (15.8% / 0.4%; median 77 tokens, mean 359), `file_access.size` and `file_access.buffer` (20.5% / 1.0%; 5 tokens), `process_events` (6.9% / 0.2%; 17 tokens), the entry point's `ret_val` (93.7% / 66.9%; 1 token) and `handled_exceptions` (benign 33.8%, malware 22.8%; 74 tokens). `dynamic_code_segments` is too rare (2.5%). Presence differences are not proof of usefulness: most of these fields describe what the sample wrote or dropped, which can be a property of the family. For a report that has all seven at their median size the extra cost is about 240 tokens (the mean of `file_access.data` is 359, so some reports cost much more).

## Verdicts

| idea | rule (fixed in `NOTES.md`) | result | verdict |
|---|---|---|---|
| Timeline | >= 90% of events matched and >= 95% lenient agreement | 95.9% matched; 99.3% lenient agreement (strict 59.0%) | **GO** (caveats: network events; registry agreement weak) |
| Graph | median linked calls in malware >= 20% after the constant filter, and <= 10% of inserted calls linked to an original call in all eight cells | 6.4%; max 0.27% | **NO-GO** (fails part i, passes part ii) |
| Dropped fields | present in >= 5% of a class and >= 5 points difference | 7 fields pass | `dropped_files`, `file_access.data`, `file_access.size`, `file_access.buffer`, `process_events`, entry-point `ret_val`, `handled_exceptions` |

## Tables

### Q1: are paths, keys and addresses already in the arguments? (`q1_args.md`)

| calls of | calls | locator (path, key, URL, host, command) | readable text | hex / numeric only |
|---|---|---|---|---|
| file (all) | 98,583 | 42.3% | 77.2% | 22.8% |
| registry | 29,071 | 97.6% | 97.8% | 2.2% |
| process (`CreateProcess*`, `WinExec`, `ShellExecute*`) | 4,495 | 99.8% | 99.8% | 0.2% |
| network | 3,163 | 7.2% | 9.4% | 90.6% |

By API family: `CreateFile*` 85.2% locator, `DeleteFile*` 98.7%, `CopyFile*` 97.5%, `RegOpenKey*`/`RegCreateKey*` 99.2%; **`ReadFile` 0%, `WriteFile` 0% (99% readable, but that is the data written, not a path), `MoveFile*` 0%, `RegSetValue*` 0%**; network: `connect` / `Internet*` / `Http*` 32.4% locator, `recv` 0%. So the object of an open / delete / copy / key-open is already in the call; for read, write, move and set it is only a handle, and the path has to come from the matching event or from the handle's producer (`CreateFile` returns the handle that `ReadFile` takes). Malware calls have readable text more often than benign ones in file calls (83% against 59%) but the share depends strongly on the family (coinminer 42%, backdoor 86%). Examples (single calls of different reports; the file has three of each kind):

    {"api": "KERNEL32.CreateFileW", "args": ["C:\\Windows\\temp\\golfinfo.ini", "GENERIC_WRITE", "0x0", "0x120f7a4", "CREATE_ALWAYS", "0x80", "0x0"]}
    {"api": "KERNEL32.ReadFile", "args": ["0xbc", "0x1c000", "0x1a000", "0x1211fc8", "0x0"]}
    {"api": "advapi32.RegOpenKeyExW", "args": ["HKEY_LOCAL_MACHINE", "Software\\CodeGear\\Locales", "0x0", "0xf0019", "0x1211f48"]}

### Q2: matching events to calls (`q2_matching.md`)

| event type | events | matched | |
|---|---|---|---|
| file create / open | 37,690 | 99.6% | |
| file read | 6,937 | 100.0% | the call has only handles: path unverifiable from the call text |
| file write | 10,743 | 99.0% | same |
| registry open_key / create_key | 22,865 | 100.0% | |
| process create | 4,489 | 100.0% | |
| network traffic | 3,893 | 17.7% | 685 entry points; 60.7% have more events than calls |
| unmapped types (`read_value`, `mem_read`, `directory_create`, `mem_write`) | 101 | 0% | counted as unmatched |
| **all** | **86,779** | **95.9%** (96.0% among mapped types) | benign 97.7%, malware 95.5%; lowest malware family: backdoor 92.5% (network events) |

Call surplus (a call of the family without an event) is common: 34% of entry points with `RegOpenKey*` calls, 47% with `WriteFile`, 54% with `ReadFile`; event surplus is rare except for network traffic. The order matching therefore assumes that the events belong to the first n calls of the family; the control above supports this for files and processes, but for `ReadFile` / `WriteFile` (17,680 events whose calls carry no path) the assumption cannot be checked from the call text. Agreement: files strict 98.7% (31,708 pairs) against 3.3% for the control, processes 81.4% / 100% (4,487 pairs) against 0.0% / 0.1%, registry strict 0% and lenient 99.9% (22,854 pairs) against 0.0% / 64.8%, network 226 pairs only.

### Q3: dropped fields (`q3_dropped_fields.md`; share of reports, benign / malware)

| field | benign | malware | median items | median extra tokens |
|---|---|---|---|---|
| `dropped_files` | 0.7% | 15.7% | 2 | 59 |
| `file_access.data` | 0.4% | 15.8% | 1 | 77 |
| `file_access.size`, `file_access.buffer` | 1.0% | 20.5% | 1 | 5 |
| `process_events` (events: `create` 4,489, `mem_alloc` 40, `mem_read` 11, `mem_write` 1) | 0.2% | 6.9% | 1 | 17 |
| entry-point `ret_val` | 66.9% | 93.7% | 1 | 1 |
| `handled_exceptions` | 33.8% | 22.8% | 1 | 74 |
| `error` | 58.7% | 59.5% | 1 | 350 |
| `dynamic_code_segments` | 0.1% | 3.6% | 1 | 16 |
| `network_events.dns` | 0.0% | 0.0% | 1 | 16 |

### Q4: the graph (`q4_graph.md`)

| | benign | malware |
|---|---|---|
| median share of linked calls, constant filter (5%) | 2.3% | 6.4% |
| median share of linked calls, no filter | 31.5% | 44.7% |
| malware families, with filter: ransomware 0.0%, backdoor 6.4%, dropper 5.7%, trojan 15.2%, rat 13.8%, coinminer 17.6%, keylogger 26.3% | | |
| median non-trivial components / largest component (with filter) | 1 / 2 | 2 / 6 |
| median longest chain (edges), with filter | 1 | 1 |

The 20 most frequent linked pairs (constant edges removed) are heap and runtime chains: `GetProcessHeap -> HeapAlloc`, `HeapAlloc -> HeapFree`, `EncodePointer -> DecodePointer`, `GetThreadLocale -> GetLocaleInfo*`, `HeapAlloc -> EnterCriticalSection` (malware), `LoadLibrary -> GetProcAddress`. Padding check (2,000 malware + 2,000 benign reports, 50 inserted calls; share of inserted calls linked to an original call):

| padding | constant filter | benign | malware |
|---|---|---|---|
| random, prepend | with / without | 0.17% / 0.94% | 0.08% / 0.76% |
| random, insert | with / without | 0.27% / 9.96% | 0.20% / 7.38% |
| natural order, prepend | with / without | 0.15% / 0.57% | 0.05% / 0.57% |
| natural order, insert | with / without | 0.15% / 6.00% | 0.13% / 4.98% |

Figures: `fig_component_sizes.png` (non-trivial component sizes, benign vs malware, with and without the filter), `fig_padding_linked.png`.

### Q5: signal (`q5_signal.md`, fold 9, logistic regression C = 1 on graph statistics only)

| graph | validation AUC | validation pAUC@1e-2 |
|---|---|---|
| with constant filter | 0.805 | 0.175 |
| without | 0.827 | 0.146 |
| number of calls only (reference) | 0.479 | 0.010 |

## Limits

- **The matching is a hypothesis that the data supports, not proof.** For read, write and move events and for network traffic the call text cannot confirm the match; the registry test is weak. The GO verdict uses the pre-registered lenient agreement; the strict figure is 59%.
- **The graph verdict depends on the constant rule.** The pre-registered 5% rule removes handles that the emulator assigns identically in every run (and the module / heap handles of real chains); a rule that separates environment constants (code page, locale, module bases) from per-report handles was not tested here. The result says nothing about whether such a rule would reach 20%.
- Links need exact string equality of a return value and an argument. Dependencies through buffers or output arguments are not seen; a short chain here can mean "not visible in the data".
- The padding check uses calls from other benign reports; an attacker who copies a handle from the report is not tested. The natural-order rule is the one of branch `gpu-ablations`, repeated in `baseline/tg_report.py` (see Deviations).
- The classic injection chain does not occur in this dataset, so the idea "a malicious chain is linked by shared handles" could not be tested on that example; the chains that exist are heap, module and locale chains.
- One dataset, one emulator (Speakeasy), January only; malware pools seven families; graph statistics may partly reflect emulator artefacts of a family.
- Matching and link statistics are descriptive counts over all 75,298 reports; no confidence intervals were computed.

## Deviations (each is in `NOTES.md`)

1. `windows_syswow64` is labelled benign in the dataset, so there are 7 malware families (my pre-registered text said eight); found before any result was read.
2. The timing projection (1.1 CPU-h) was dominated by start-up; the full pass took 1 minute.
3. The natural-order padding function is not on `nebula-baseline` and was repeated locally with the same logic.
4. **Post hoc additions, written after I had seen the main tables and not used in any GO test:** the agreement control, the threshold sensitivity, the producers and consumers of the top values, the injection-chain counts and scan (`q4_injection_scan.md`).

## Files

`NOTES.md`, `STATUS.md`, `q1_args.md`, `q2_matching.md`, `q3_dropped_fields.md`, `q4_graph.md`, `q4_injection_scan.md`, `q5_signal.md`, `results.json`, `checks_refilter.json` (Q0: 200 raw reports re-filtered with Nebula's filter equal the call store), `raw_files_read.txt.gz`, `fig_component_sizes.png`, `fig_padding_linked.png`. Code: `baseline/tg_families.py`, `tg_measure.py`, `tg_report.py`, `tg_chain_scan.py`.
