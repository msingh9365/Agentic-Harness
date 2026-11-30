# Process-injection chain of the motivating example: does it occur in the January data? (post hoc, NOTES.md deviation 4e)

Reports that contain at least one call of the function (all entry points), by class; and reports that contain ALL FOUR of OpenProcess, VirtualAllocEx, WriteProcessMemory, CreateRemoteThread.

| function | benign reports | malware reports |
|---|---|---|
| OpenProcess | 22 (0.09%) | 102 (0.20%) |
| VirtualAllocEx | 0 (0.00%) | 40 (0.08%) |
| WriteProcessMemory | 1 (0.00%) | 0 (0.00%) |
| CreateRemoteThread | 0 (0.00%) | 0 (0.00%) |
| NtAllocateVirtualMemory | 0 (0.00%) | 0 (0.00%) |
| NtWriteVirtualMemory | 0 (0.00%) | 0 (0.00%) |
| NtCreateThreadEx | 0 (0.00%) | 0 (0.00%) |
| NtOpenProcess | 0 (0.00%) | 0 (0.00%) |
| **all four of the classic chain** | 0 | 0 |

Return values of OpenProcess / VirtualAllocEx / CreateRemoteThread calls: number of calls with a value >= 0x100 (usable as a link value) and with a smaller or non-hex value (excluded by the trivial-value rule):

| function | class | ret_val >= 0x100 | ret_val < 0x100 or not hex |
|---|---|---|---|
| OpenProcess | benign | 27 | 7 |
| OpenProcess | malware | 57 | 72 |
| VirtualAllocEx | malware | 40 | 0 |
