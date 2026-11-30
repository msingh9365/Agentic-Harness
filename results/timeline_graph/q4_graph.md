# Q4: the call dependency graph

Edge A -> B: a later call B has an argument equal to the link value (non-null `ret_val`, >= 0x100, not 0xffffffff / 0xffffffffffffffff) of the nearest earlier call A, within one entry point. Sample: all 75,298 January reports. **Global constant** = a link value that creates an edge in more than 5% of the reports (3,764 reports); 43 values qualify and create 75.7% of all 5,938,541 edges (27,646 distinct link values).

## The 30 most frequent link values

| value | edges | share of all edges | reports it links in | share of reports | flag |
|---|---|---|---|---|---|
| `0x77000000` | 1,364,051 | 23.0% | 50,233 | 66.7% | **constant** |
| `0x46d0` | 415,140 | 7.0% | 14,781 | 19.6% | **constant** |
| `0x45f0` | 399,695 | 6.7% | 18,409 | 24.4% | **constant** |
| `0x4e4` | 362,166 | 6.1% | 35,599 | 47.3% | **constant** |
| `0x77d10000` | 295,850 | 5.0% | 9,218 | 12.2% | **constant** |
| `0x400000` | 252,450 | 4.3% | 12,918 | 17.2% | **constant** |
| `0x100` | 251,862 | 4.2% | 33,193 | 44.1% | **constant** |
| `0xc000` | 181,463 | 3.1% | 3,365 | 4.5% | no |
| `0x78000000` | 159,777 | 2.7% | 10,992 | 14.6% | **constant** |
| `0x10c` | 130,182 | 2.2% | 26,020 | 34.6% | **constant** |
| `0x78c00000` | 96,408 | 1.6% | 6,647 | 8.8% | **constant** |
| `0x77e10000` | 87,218 | 1.5% | 5,510 | 7.3% | **constant** |
| `0x5f800000` | 82,956 | 1.4% | 4,142 | 5.5% | **constant** |
| `0x8ad0` | 68,349 | 1.2% | 2,843 | 3.8% | no |
| `0x4600` | 53,563 | 0.9% | 590 | 0.8% | no |
| `0x7d91` | 46,269 | 0.8% | 3,852 | 5.1% | **constant** |
| `0x7d90` | 46,190 | 0.8% | 4,139 | 5.5% | **constant** |
| `0xf003` | 34,540 | 0.6% | 34,121 | 45.3% | **constant** |
| `0xf002` | 34,468 | 0.6% | 34,150 | 45.4% | **constant** |
| `0xf001` | 34,384 | 0.6% | 34,161 | 45.4% | **constant** |
| `0x7890` | 29,691 | 0.5% | 1,166 | 1.5% | no |
| `0x102` | 29,400 | 0.5% | 5,884 | 7.8% | **constant** |
| `0xfeee0001` | 29,293 | 0.5% | 9,963 | 13.2% | **constant** |
| `0x8810` | 28,045 | 0.5% | 8,546 | 11.3% | **constant** |
| `0x4670` | 26,596 | 0.4% | 2,431 | 3.2% | no |
| `0x69000000` | 26,412 | 0.4% | 8,539 | 11.3% | **constant** |
| `0x77f10000` | 26,093 | 0.4% | 998 | 1.3% | no |
| `0x4ab0` | 25,494 | 0.4% | 5,908 | 7.8% | **constant** |
| `0x4610` | 22,905 | 0.4% | 13,999 | 18.6% | **constant** |
| `0x5f500000` | 22,590 | 0.4% | 2,392 | 3.2% | no |

The 30 values together create 78.5% of all edges.

## Per-report statistics, WITH the constant filter (the graph used for the GO test)

|  | reports with >= 1 call | linked calls: median | linked calls: mean | Q1 / Q3 | components (incl. single calls): median | non-trivial components: median | largest component: median | longest chain: median | longest chain: p90 | edges per call (mean) |
|---|---|---|---|---|---|---|---|---|---|---|
| all | 75,298 | 5.7% | 11.8% | 0.0% / 17.2% | 180 | 2 | 4 | 1 | 3 | 0.095 |
| benign | 24,668 | 2.3% | 9.7% | 0.0% / 11.1% | 171 | 1 | 2 | 1 | 3 | 0.075 |
| malware | 50,630 | 6.4% | 12.8% | 0.0% / 19.7% | 180 | 2 | 6 | 1 | 3 | 0.105 |
| backdoor | 11,061 | 6.4% | 7.5% | 1.8% / 11.0% | 456 | 5 | 7 | 1 | 3 | 0.058 |
| coinminer | 6,891 | 17.6% | 23.0% | 13.8% / 22.6% | 204 | 13 | 8 | 2 | 4 | 0.185 |
| dropper | 8,243 | 5.7% | 13.5% | 0.0% / 23.3% | 16 | 1 | 4 | 1 | 3 | 0.109 |
| keylogger | 4,378 | 26.3% | 20.3% | 13.8% / 29.4% | 169 | 6 | 15 | 1 | 3 | 0.169 |
| ransomware | 9,627 | 0.0% | 2.3% | 0.0% / 0.0% | 180 | 0 | 1 | 0 | 1 | 0.015 |
| rat | 1,697 | 13.8% | 15.4% | 13.8% / 19.9% | 157 | 5 | 12 | 1 | 3 | 0.121 |
| trojan | 8,733 | 15.2% | 17.9% | 1.8% / 30.8% | 72 | 2 | 6 | 1 | 2 | 0.163 |
| clean | 24,433 | 2.3% | 9.8% | 0.0% / 11.1% | 175 | 1 | 2 | 1 | 3 | 0.075 |
| windows_syswow64 | 235 | 0.0% | 2.8% | 0.0% / 0.0% | 8 | 0 | 1 | 0 | 1 | 0.018 |

## Per-report statistics, WITHOUT the constant filter

|  | reports with >= 1 call | linked calls: median | linked calls: mean | Q1 / Q3 | components (incl. single calls): median | non-trivial components: median | largest component: median | longest chain: median | longest chain: p90 | edges per call (mean) |
|---|---|---|---|---|---|---|---|---|---|---|
| all | 75,298 | 37.5% | 39.3% | 18.3% / 55.6% | 87 | 8 | 28 | 2 | 9 | 0.372 |
| benign | 24,668 | 31.5% | 34.2% | 19.4% / 41.9% | 79 | 11 | 17 | 7 | 8 | 0.320 |
| malware | 50,630 | 44.7% | 41.7% | 16.7% / 57.2% | 87 | 7 | 35 | 1 | 9 | 0.397 |
| backdoor | 11,061 | 27.5% | 38.0% | 24.8% / 44.5% | 392 | 16 | 63 | 8 | 10 | 0.361 |
| coinminer | 6,891 | 48.0% | 54.4% | 45.6% / 67.6% | 139 | 15 | 47 | 8 | 9 | 0.552 |
| dropper | 8,243 | 45.8% | 43.2% | 0.0% / 75.2% | 7 | 2 | 6 | 1 | 8 | 0.391 |
| keylogger | 4,378 | 67.7% | 57.7% | 55.6% / 75.8% | 69 | 13 | 56 | 1 | 8 | 0.539 |
| ransomware | 9,627 | 41.9% | 28.3% | 0.0% / 53.3% | 91 | 7 | 30 | 1 | 2 | 0.258 |
| rat | 1,697 | 55.6% | 48.3% | 44.7% / 55.6% | 87 | 9 | 56 | 8 | 10 | 0.510 |
| trojan | 8,733 | 44.4% | 40.7% | 4.6% / 68.9% | 34 | 6 | 8 | 1 | 8 | 0.385 |
| clean | 24,433 | 31.5% | 34.5% | 19.6% / 41.9% | 97 | 11 | 17 | 7 | 8 | 0.323 |
| windows_syswow64 | 235 | 0.0% | 3.3% | 0.0% / 0.0% | 8 | 0 | 1 | 0 | 1 | 0.022 |

## The 20 most frequent linked API-name pairs A -> B, constant edges removed

**benign** (390,688 edges)

| pair | edges | share of the class's edges |
|---|---|---|
| getprocessheap -> heapalloc | 52,468 | 13.4% |
| heapalloc -> heapfree | 50,579 | 12.9% |
| charnextw -> charnextw | 44,746 | 11.5% |
| encodepointer -> decodepointer | 33,583 | 8.6% |
| charnexta -> charnexta | 25,161 | 6.4% |
| getthreadlocale -> getlocaleinfoa | 21,904 | 5.6% |
| decodepointer -> heapsize | 11,691 | 3.0% |
| heaprealloc -> heaprealloc | 10,926 | 2.8% |
| heapcreate -> heapalloc | 9,908 | 2.5% |
| heaprealloc -> heapsize | 9,169 | 2.3% |
| heapalloc -> _lread | 8,559 | 2.2% |
| loadlibrarya -> getprocaddress | 8,551 | 2.2% |
| getenvironmentstringsw -> freeenvironmentstringsw | 8,455 | 2.2% |
| heapalloc -> widechartomultibyte | 8,321 | 2.1% |
| getenvironmentstringsw -> widechartomultibyte | 6,701 | 1.7% |
| heapalloc -> heapsize | 6,414 | 1.6% |
| getprocessheap -> heapfree | 5,405 | 1.4% |
| _lopen -> _lread | 4,014 | 1.0% |
| getthreadlocale -> getlocaleinfow | 3,995 | 1.0% |
| findfirstfilew -> findclose | 3,441 | 0.9% |

**malware** (1,053,707 edges)

| pair | edges | share of the class's edges |
|---|---|---|
| encodepointer -> decodepointer | 132,306 | 12.6% |
| getthreadlocale -> getlocaleinfow | 102,144 | 9.7% |
| heapalloc -> entercriticalsection | 68,351 | 6.5% |
| heapalloc -> leavecriticalsection | 66,459 | 6.3% |
| charnexta -> charnexta | 56,804 | 5.4% |
| charnextw -> charnextw | 56,127 | 5.3% |
| getthreadlocale -> getlocaleinfoa | 52,739 | 5.0% |
| heapalloc -> heapfree | 48,458 | 4.6% |
| loadlibrarya -> getprocaddress | 45,517 | 4.3% |
| decodepointer -> heapsize | 35,757 | 3.4% |
| heapcreate -> heapalloc | 33,704 | 3.2% |
| _beginthreadex -> closehandle | 23,976 | 2.3% |
| createfilea -> writefile | 21,702 | 2.1% |
| heapalloc -> interlockedincrement | 19,762 | 1.9% |
| heapcreate -> heapfree | 17,290 | 1.6% |
| heapalloc -> heapsize | 14,945 | 1.4% |
| getenvironmentstringsw -> widechartomultibyte | 13,392 | 1.3% |
| getdc -> getdevicecaps | 10,095 | 1.0% |
| getenvironmentstringsw -> freeenvironmentstringsw | 10,069 | 1.0% |
| createfilew -> setfilepointer | 9,952 | 0.9% |

## The 20 most frequent linked API-name pairs A -> B, no filter

**benign** (1,599,246 edges)

| pair | edges | share of the class's edges |
|---|---|---|
| getprocessheap -> heapalloc | 252,933 | 15.8% |
| getmodulehandlew -> getprocaddress | 161,415 | 10.1% |
| loadlibrarya -> getprocaddress | 110,448 | 6.9% |
| loadlibraryexw -> getprocaddress | 86,931 | 5.4% |
| getacp -> multibytetowidechar | 77,432 | 4.8% |
| heapalloc -> heapfree | 62,051 | 3.9% |
| getprocessheap -> heapfree | 55,459 | 3.5% |
| multibytetowidechar -> multibytetowidechar | 50,631 | 3.2% |
| charnextw -> charnextw | 44,756 | 2.8% |
| heapcreate -> heapalloc | 42,736 | 2.7% |
| getstdhandle -> getfiletype | 41,547 | 2.6% |
| encodepointer -> decodepointer | 40,651 | 2.5% |
| getmodulehandlea -> getprocaddress | 37,687 | 2.4% |
| multibytetowidechar -> lcmapstringex | 30,507 | 1.9% |
| getmodulehandlea -> loadstringa | 29,828 | 1.9% |
| getacp -> widechartomultibyte | 28,096 | 1.8% |
| getacp -> getcpinfo | 27,359 | 1.7% |
| charnexta -> charnexta | 25,161 | 1.6% |
| getthreadlocale -> getlocaleinfoa | 21,904 | 1.4% |
| getprocessheap -> heapsize | 18,488 | 1.2% |

**malware** (4,339,295 edges)

| pair | edges | share of the class's edges |
|---|---|---|
| loadlibrarya -> getprocaddress | 934,763 | 21.5% |
| getmodulehandlea -> getprocaddress | 514,070 | 11.8% |
| getmodulehandlew -> getprocaddress | 336,795 | 7.8% |
| encodepointer -> decodepointer | 201,879 | 4.7% |
| heapcreate -> heapalloc | 189,730 | 4.4% |
| getprocessheap -> heapalloc | 182,287 | 4.2% |
| getmodulehandlew -> loadstringw | 130,044 | 3.0% |
| getacp -> multibytetowidechar | 118,697 | 2.7% |
| getthreadlocale -> getlocaleinfow | 102,144 | 2.4% |
| decodepointer -> heapsize | 86,624 | 2.0% |
| multibytetowidechar -> multibytetowidechar | 79,138 | 1.8% |
| heapalloc -> entercriticalsection | 78,371 | 1.8% |
| heapalloc -> leavecriticalsection | 76,479 | 1.8% |
| heapalloc -> heapfree | 71,155 | 1.6% |
| getmodulehandlea -> loadstringa | 66,627 | 1.5% |
| heapcreate -> heapsize | 62,034 | 1.4% |
| getstdhandle -> getfiletype | 60,864 | 1.4% |
| charnexta -> charnexta | 56,804 | 1.3% |
| charnextw -> charnextw | 56,127 | 1.3% |
| getthreadlocale -> getlocaleinfoa | 52,739 | 1.2% |

## Post hoc: the constant-filter threshold and what the top values are (not used in the GO test)

Median share of linked calls per report for other thresholds of the 'global constant' rule (same edges, same nearest-producer rule):

| rule | values removed | malware: median linked calls | malware: mean | benign: median linked calls |
|---|---|---|---|---|
| > 1% of reports | 169 | 0.4% | 5.8% | 0.0% |
| > 5% of reports (pre-registered) | 43 | 6.4% | 12.8% | 2.3% |
| > 20% of reports | 8 | 25.9% | 27.2% | 7.5% |
| > 50% of reports | 1 | 30.4% | 31.3% | 21.6% |
| no filter | 0 | 44.7% | 41.7% | 31.5% |

The 10 most frequent link values, the three functions that produce them (A) and the three that use them (B):

| value | produced by | used by |
|---|---|---|
| `0x77000000` | loadlibrarya (497,223), getmodulehandlew (454,238), getmodulehandlea (317,980) | getprocaddress (1,358,761), isbadreadptr (3,593), freelibrary (1,684) |
| `0x46d0` | getprocessheap (220,483), heapcreate (194,361), getcommandlinew (131) | heapalloc (275,026), heapsize (94,689), heapfree (43,610) |
| `0x45f0` | getprocessheap (300,793), heapcreate (97,307), getcommandlinew (803) | heapalloc (285,692), heapfree (64,685), heapsize (33,456) |
| `0x4e4` | getacp (362,138), createfilea (11), _beginthreadex (10) | multibytetowidechar (196,129), widechartomultibyte (71,626), getcpinfo (66,928) |
| `0x77d10000` | loadlibrarya (174,472), getmodulehandlea (120,674), loadlibraryexa (531) | getprocaddress (295,783), freelibrary (48), interlockedexchange (16) |
| `0x400000` | getmodulehandlew (139,386), getmodulehandlea (111,996), loadlibraryexw (1,067) | loadstringw (135,612), loadstringa (95,594), getmodulefilenamea (5,752) |
| `0x100` | multibytetowidechar (210,087), widechartomultibyte (41,708), createfilea (43) | widechartomultibyte (66,267), multibytetowidechar (63,726), lcmapstringw (47,816) |
| `0xc000` | getthreadlocale (181,348), addatoma (63), heapalloc (51) | getlocaleinfow (106,139), getlocaleinfoa (74,643), virtualalloc (477) |
| `0x78000000` | loadlibrarya (144,047), getmodulehandlea (12,580), loadlibraryw (2,701) | getprocaddress (159,435), freelibrary (302), interlockedexchange (39) |
| `0x10c` | multibytetowidechar (77,973), lcmapstringex (31,533), lcmapstringw (20,610) | multibytetowidechar (51,993), lcmapstringex (31,460), widechartomultibyte (25,976) |


Post hoc: edges between the functions of the process-injection chain of the motivating example (edge A -> B between the two functions, anywhere in the report; not used in the GO test):

| graph | class | openprocess -> virtualallocex | openprocess -> writeprocessmemory | openprocess -> createremotethread | virtualallocex -> writeprocessmemory | virtualallocex -> createremotethread | writeprocessmemory -> createremotethread |
|---|---|---|---|---|---|---|---|
| with filter | benign | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports |
| with filter | malware | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports |
| no filter | benign | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports |
| no filter | malware | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports | 0 edges in 0 reports |


## Padding check

50 calls inserted in memory into 2,000 malware and 2,000 benign January reports (numpy seed 12, reports with >= 1 call), the merged call list of the report as Nebula sees it; random or natural-order padding, prepend or insert; calls from the raw call lists of the 21,507 benign reports with >= 1 call of the fold-9 training part. Graph rebuilt with the same rules on the merged list (nearest earlier producer). 'Linked to original' = share of the inserted calls that have an edge to an original call; 'any edge' also counts edges to other inserted calls. 'Original components change' = original components before minus the number of distinct components that hold original calls after (positive = components of the original report are merged by inserted calls; negative = split, which happens when an inserted call re-produces a value and takes over the 'nearest producer' role).

| class | padding | constant filter | inserted calls linked to an ORIGINAL call | inserted calls with ANY edge | original components: mean change | reports with components merged | reports with components split |
|---|---|---|---|---|---|---|---|
| benign | random prepend | with | 0.17% | 0.54% | +0.07 | 0.7% | 0.0% |
| benign | random prepend | without | 0.94% | 12.53% | +0.25 | 13.1% | 0.0% |
| benign | random insert | with | 0.27% | 0.62% | +0.08 | 0.4% | 0.8% |
| benign | random insert | without | 9.96% | 18.29% | -0.23 | 7.0% | 25.9% |
| benign | natural prepend | with | 0.15% | 9.47% | +0.08 | 1.0% | 0.0% |
| benign | natural prepend | without | 0.57% | 31.82% | +0.18 | 6.2% | 0.0% |
| benign | natural insert | with | 0.15% | 8.38% | +0.02 | 0.6% | 0.3% |
| benign | natural insert | without | 6.00% | 34.24% | -0.09 | 3.4% | 14.2% |
| malware | random prepend | with | 0.08% | 0.55% | +0.06 | 0.2% | 0.0% |
| malware | random prepend | without | 0.76% | 12.58% | +4.75 | 15.8% | 0.0% |
| malware | random insert | with | 0.20% | 0.57% | +0.01 | 0.1% | 0.2% |
| malware | random insert | without | 7.38% | 17.13% | +1.27 | 9.8% | 16.8% |
| malware | natural prepend | with | 0.05% | 9.90% | +0.30 | 0.5% | 0.0% |
| malware | natural prepend | without | 0.57% | 33.69% | +4.14 | 11.8% | 0.0% |
| malware | natural insert | with | 0.13% | 9.83% | +0.04 | 0.1% | 0.2% |
| malware | natural insert | without | 4.98% | 35.34% | +0.86 | 5.0% | 9.1% |

**Graph part (ii) of the GO test (<= 10% of inserted calls linked to an original call, constant filter, all eight cells): pass.**

