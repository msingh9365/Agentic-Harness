# Representations R0, T1, T2 (January, all 75,298 reports; `baseline/tm_build.py`, `baseline/tm_stats.py`)

R0 = the Nebula-filtered report. T1 = events attached to their calls (key `evt`, Job C's matching), unmatched events stay in the front blocks. T2 = T1 + `dropped_files`, `process_events`, `file_data` (first 8 items each) before `apis`. Format in `NOTES.md` section 2. Tokenizer bpe50k_fix, unchanged.

| | R0 | T1 | T2 |
|---|---|---|---|
| median tokens per call | 5 | 5 | 5 |
| mean tokens per call | 5.4 | 5.4 | 5.4 |
| calls in total | 15,967,200 | 15,967,200 | 15,967,200 |
| tokens in front of the first call: median | 1 | 1 | 1 |
| tokens in front of the first call: mean | 8.3 | 1.1 | 6.1 |
| share of the 512-token window taken by that part: mean | 1.6% | 0.2% | 1.2% |
| share of the window: median | 0.2% | 0.2% | 0.2% |
| reports whose front part alone fills the window (>= 512 tokens) | 0.02% | 0.01% | 0.01% |
| calls completely inside the 512-token window: median | 83 | 83 | 82 |
| calls completely inside the window: mean | 66.4 | 67.1 | 66.2 |

Reports with fewer calls inside the window than in R0: T1 6.7%, T2 10.1% (more calls: T1 18.8%, T2 13.9%; T1 moves events out of the front blocks, so a report with many events can gain room). **Share of reports whose first 512 tokens (the model input) differ from R0: T1 32.6%, T2 32.7%** (T2 against T1: 12.7%); every other report has an input identical to R0's. T2 block: present in 12.7% of the reports, median 33 tokens when present; where present it takes 8.0% of the window on average (front part in total).

## Three short examples (single records of January reports; normalised strings; cut at 15 lines)

**a call with an attached write event (T1 and T2)** (row 0)

    {"api_name": "KERNEL32.WriteFile", "args": ["0x4ae4", "0x9000(b2acb2afcdffceffc7ffd1ffcaffcbff)", "0x200", "0x120df04", "0x0"], "ret_val": "0x1", "evt": {"event": "write", "path": "<drive>\\windows\\temp\\golfinfo.ini", "size": 512}}

**a registry call with its key attached (T1 and T2)** (row 19)

    {"api_name": "ADVAPI32.RegOpenKeyExW", "args": ["HKEY_CURRENT_USER", "Software\\Microsoft\\WindowsNT\\CurrentVersion\\Windows", "0x0", "0x3", "0x121154c"], "ret_val": "0x3", "evt": {"event": "open_key", "path": "HKEY_CURRENT_USER\\Software\\Microsoft\\Windows NT\\CurrentVersion\\Windows"}}

**the T2 block of a report that has all three fields (inserted before `apis`)** (row 19)

    {"dropped_files": [{"path": "<drive>\\windows\\temp\\golfinfo.ini", "size": 512}, {"path": "cb.exedows\\temp\\hgdraw.dll", "size": 118784}, {"path": "<drive>\\windows\\temp\\sanfdr.bat", "size": 270}], "process_events": [{"event": "create", "path": "cb.exedows\\temp\\hgdraw.dll"}, {"event": "create", "path": "<drive>\\windows\\temp\\sanfdr.bat"}], "file_data": ["sqyyr83/zv/H/9H/yv/L/9H/y//I/9H/", "TVqQAAMAAAAEAAAA//8AALgAAAAAAAAA", "OlJlcGVhdA0KZGVsICJDOlxXaW5kb3dz"]}

Check (`checks_representation.json`): R0 is reproduced token for token for 500 random reports; T1 and T2 have the API-name sequence of R0; T1 attaches exactly the events that Job C counted as matched; T2 differs from T1 only in the front piece.
