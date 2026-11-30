# Q1: are paths, keys and addresses already in the API arguments?

Calls of the file / registry / network / process families (`baseline/tg_families.py`), all 75,298 January reports, raw arguments. Per call: **locator** = at least one argument that reads as a path, key, URL, host or command; **text only** = readable text but no locator; **hex / numeric only** = every argument is hex, a number, empty or one character; **no arguments**. Readable = locator + text only.

## file calls (FILE_OPEN, FILE_READ, FILE_WRITE, FILE_DELETE, FILE_MOVE, FILE_COPY)

|  | calls | locator | readable (locator + text) | hex / numeric only | no arguments |
|---|---|---|---|---|---|
| all | 98,583 | 42.3% | 77.2% | 22.8% | 0.0% |
| benign | 25,102 | 57.0% | 59.4% | 40.6% | 0.0% |
| malware | 73,481 | 37.3% | 83.3% | 16.7% | 0.0% |

By family (file; the first seven are malware, clean and windows_syswow64 are benign):

| family | calls | locator | readable (locator + text) | hex / numeric only | no arguments |
|---|---|---|---|---|---|
| backdoor | 44,593 | 47.4% | 85.5% | 14.5% | 0.0% |
| coinminer | 4,862 | 41.8% | 41.8% | 58.2% | 0.0% |
| dropper | 3,877 | 48.2% | 64.7% | 35.3% | 0.0% |
| keylogger | 1,241 | 41.4% | 59.8% | 40.2% | 0.0% |
| ransomware | 612 | 54.9% | 55.1% | 44.9% | 0.0% |
| rat | 98 | 62.2% | 72.4% | 27.6% | 0.0% |
| trojan | 18,198 | 7.9% | 95.7% | 4.3% | 0.0% |
| clean | 25,102 | 57.0% | 59.4% | 40.6% | 0.0% |

By API family (file):

| API family | calls | locator | readable (locator + text) | hex / numeric only | no arguments |
|---|---|---|---|---|---|
| FILE_OPEN | 40,569 | 85.2% | 99.6% | 0.4% | 0.0% |
| FILE_READ | 20,724 | 0.0% | 0.0% | 100.0% | 0.0% |
| FILE_WRITE | 28,861 | 0.0% | 99.0% | 1.0% | 0.0% |
| FILE_DELETE | 7,066 | 98.7% | 99.1% | 0.9% | 0.0% |
| FILE_MOVE | 1,203 | 0.0% | 0.0% | 100.0% | 0.0% |
| FILE_COPY | 160 | 97.5% | 97.5% | 2.5% | 0.0% |

## registry calls (REG_OPEN, REG_SET, REG_QUERY, REG_DELETE)

|  | calls | locator | readable (locator + text) | hex / numeric only | no arguments |
|---|---|---|---|---|---|
| all | 29,071 | 97.6% | 97.8% | 2.2% | 0.0% |
| benign | 7,403 | 96.3% | 97.1% | 2.9% | 0.0% |
| malware | 21,668 | 98.0% | 98.0% | 2.0% | 0.0% |

By family (registry; the first seven are malware, clean and windows_syswow64 are benign):

| family | calls | locator | readable (locator + text) | hex / numeric only | no arguments |
|---|---|---|---|---|---|
| backdoor | 1,458 | 97.9% | 97.9% | 2.1% | 0.0% |
| coinminer | 259 | 66.0% | 66.0% | 34.0% | 0.0% |
| dropper | 3,232 | 91.0% | 91.0% | 9.0% | 0.0% |
| keylogger | 12,860 | 100.0% | 100.0% | 0.0% | 0.0% |
| ransomware | 263 | 97.0% | 97.0% | 3.0% | 0.0% |
| rat | 596 | 100.0% | 100.0% | 0.0% | 0.0% |
| trojan | 3,000 | 99.5% | 99.5% | 0.5% | 0.0% |
| clean | 7,398 | 96.3% | 97.1% | 2.9% | 0.0% |
| windows_syswow64 | 5 | 100.0% | 100.0% | 0.0% | 0.0% |

By API family (registry):

| API family | calls | locator | readable (locator + text) | hex / numeric only | no arguments |
|---|---|---|---|---|---|
| REG_OPEN | 28,509 | 99.2% | 99.2% | 0.8% | 0.0% |
| REG_SET | 338 | 0.0% | 0.0% | 100.0% | 0.0% |
| REG_QUERY | 216 | 36.6% | 63.0% | 37.0% | 0.0% |
| REG_DELETE | 8 | 0.0% | 0.0% | 100.0% | 0.0% |

## network calls (NET_TRAFFIC, NET_DNS, NET_RECV)

|  | calls | locator | readable (locator + text) | hex / numeric only | no arguments |
|---|---|---|---|---|---|
| all | 3,163 | 7.2% | 9.4% | 90.6% | 0.0% |
| benign | 47 | 0.0% | 2.1% | 97.9% | 0.0% |
| malware | 3,116 | 7.3% | 9.5% | 90.5% | 0.0% |

By family (network; the first seven are malware, clean and windows_syswow64 are benign):

| family | calls | locator | readable (locator + text) | hex / numeric only | no arguments |
|---|---|---|---|---|---|
| backdoor | 2,802 | 0.1% | 0.1% | 99.9% | 0.0% |
| dropper | 1 | 100.0% | 100.0% | 0.0% | 0.0% |
| keylogger | 7 | 42.9% | 42.9% | 57.1% | 0.0% |
| ransomware | 248 | 79.4% | 99.6% | 0.4% | 0.0% |
| trojan | 58 | 43.1% | 72.4% | 27.6% | 0.0% |
| clean | 47 | 0.0% | 2.1% | 97.9% | 0.0% |

By API family (network):

| API family | calls | locator | readable (locator + text) | hex / numeric only | no arguments |
|---|---|---|---|---|---|
| NET_TRAFFIC | 695 | 32.4% | 39.6% | 60.4% | 0.0% |
| NET_DNS | 22 | 13.6% | 95.5% | 4.5% | 0.0% |
| NET_RECV | 2,446 | 0.0% | 0.0% | 100.0% | 0.0% |

## process calls (PROC_CREATE)

|  | calls | locator | readable (locator + text) | hex / numeric only | no arguments |
|---|---|---|---|---|---|
| all | 4,495 | 99.8% | 99.8% | 0.2% | 0.0% |
| benign | 50 | 84.0% | 88.0% | 12.0% | 0.0% |
| malware | 4,445 | 100.0% | 100.0% | 0.0% | 0.0% |

By family (process; the first seven are malware, clean and windows_syswow64 are benign):

| family | calls | locator | readable (locator + text) | hex / numeric only | no arguments |
|---|---|---|---|---|---|
| backdoor | 2,215 | 100.0% | 100.0% | 0.0% | 0.0% |
| coinminer | 1,245 | 100.0% | 100.0% | 0.0% | 0.0% |
| dropper | 377 | 100.0% | 100.0% | 0.0% | 0.0% |
| keylogger | 8 | 100.0% | 100.0% | 0.0% | 0.0% |
| ransomware | 15 | 100.0% | 100.0% | 0.0% | 0.0% |
| rat | 1 | 100.0% | 100.0% | 0.0% | 0.0% |
| trojan | 584 | 100.0% | 100.0% | 0.0% | 0.0% |
| clean | 50 | 84.0% | 88.0% | 12.0% | 0.0% |

By API family (process):

| API family | calls | locator | readable (locator + text) | hex / numeric only | no arguments |
|---|---|---|---|---|---|
| PROC_CREATE | 4,495 | 99.8% | 99.8% | 0.2% | 0.0% |

## The 15 most frequent functions of each group (calls; share with readable text)

**file**

| function | calls | calls with readable text |
|---|---|---|
| `createfilew` | 32,056 | 100.0% |
| `writefile` | 28,857 | 99.0% |
| `readfile` | 11,585 | 0.0% |
| `_lread` | 9,139 | 0.0% |
| `createfilea` | 8,347 | 100.0% |
| `deletefilew` | 6,158 | 99.8% |
| `movefilea` | 1,198 | 0.0% |
| `deletefilea` | 908 | 94.7% |
| `_lopen` | 147 | 0.0% |
| `copyfilew` | 82 | 100.0% |
| `copyfilea` | 78 | 94.9% |
| `openfile` | 18 | 0.0% |
| `_lwrite` | 4 | 0.0% |
| `movefileexa` | 3 | 0.0% |
| `movefilew` | 2 | 0.0% |

**registry**

| function | calls | calls with readable text |
|---|---|---|
| `regopenkeyexw` | 20,415 | 100.0% |
| `regopenkeyexa` | 6,694 | 100.0% |
| `regopenkeya` | 1,116 | 100.0% |
| `regsetvalueexa` | 329 | 0.0% |
| `regcreatekeyexw` | 116 | 0.0% |
| `regcreatekeyexa` | 102 | 0.0% |
| `reggetvaluew` | 80 | 96.2% |
| `regqueryvaluea` | 76 | 0.0% |
| `regqueryvalueexa` | 48 | 97.9% |
| `regcreatekeyw` | 28 | 100.0% |
| `regcreatekeya` | 27 | 77.8% |
| `regopenkeyw` | 11 | 100.0% |
| `regqueryvalueexw` | 10 | 100.0% |
| `regsetvalueexw` | 9 | 0.0% |
| `regdeletevaluea` | 5 | 0.0% |

**network**

| function | calls | calls with readable text |
|---|---|---|
| `recv` | 2,416 | 0.0% |
| `send` | 400 | 0.0% |
| `internetopenurla` | 250 | 100.0% |
| `recvfrom` | 30 | 0.0% |
| `connect` | 25 | 100.0% |
| `gethostbyname` | 21 | 95.2% |
| `sendto` | 15 | 0.0% |
| `wsaconnect` | 4 | 0.0% |
| `getaddrinfo` | 1 | 100.0% |
| `internetreadfile` | 1 | 0.0% |

**process**

| function | calls | calls with readable text |
|---|---|---|
| `shellexecutew` | 2,075 | 100.0% |
| `winexec` | 1,236 | 100.0% |
| `shellexecutea` | 1,007 | 100.0% |
| `createprocessw` | 112 | 100.0% |
| `createprocessa` | 58 | 100.0% |
| `shellexecuteexw` | 6 | 0.0% |
| `createprocessasuserw` | 1 | 0.0% |

## Three example calls of each kind (random choice from all candidates, numpy seed 11; single calls, arguments cut at 200 characters)

**file, arguments with a locator**

    {"api": "KERNEL32.DeleteFileW", "args": ["C:\\Windows\\temp\\HGDraw.dll"]}
    {"api": "KERNEL32.CreateFileW", "args": ["C:\\Windows\\system32\\Required\\TW10428.DAT", "GENERIC_READ", "0x1", "0x0", "OPEN_EXISTING", "0x8000000", "0x0"]}
    {"api": "KERNEL32.CreateFileW", "args": ["C:\\Windows\\temp\\golfinfo.ini", "GENERIC_WRITE", "0x0", "0x120f7a4", "CREATE_ALWAYS", "0x80", "0x0"]}

**file, hex / numeric arguments only**

    {"api": "KERNEL32._lopen", "args": ["0x4031c0", "0x0"]}
    {"api": "KERNEL32.MoveFileA", "args": ["0x95d0", "0x3f3080", "0x3f3040", "0x3f3030"]}
    {"api": "KERNEL32.ReadFile", "args": ["0xbc", "0x1c000", "0x1a000", "0x1211fc8", "0x0"]}

**registry, arguments with a locator**

    {"api": "advapi32.RegOpenKeyExW", "args": ["HKEY_LOCAL_MACHINE", "Software\\CodeGear\\Locales", "0x0", "0xf0019", "0x1211f48"]}
    {"api": "ADVAPI32.RegOpenKeyExW", "args": ["HKEY_CURRENT_USER", "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run", "0x0", "0x1", "0x120fd70"]}
    {"api": "ADVAPI32.RegOpenKeyA", "args": ["HKEY_LOCAL_MACHINE", "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run\\", "0x1211c40"]}

**registry, hex / numeric arguments only**

    {"api": "ADVAPI32.RegQueryValueA", "args": ["0x80000000", "0x1211904", "0x1211804", "0x1211a04"]}
    {"api": "ADVAPI32.RegSetValueExA", "args": ["0x0", "0x41312c", "0x0", "0x1"]}
    {"api": "ADVAPI32.RegSetValueExA", "args": ["0x0", "0x41312c", "0x0", "0x1"]}

**network, arguments with a locator**

    {"api": "WININET.InternetOpenUrlA", "args": ["0x1f4", "http://www.iuqerfsodp9ifjaposdfjhgosurijfaewrwergwea.com", "0x0", "0x0", "INTERNET_FLAG_DONT_CACHE | INTERNET_FLAG_RELOAD", "0x0"]}
    {"api": "WININET.InternetOpenUrlA", "args": ["0x164", "http://www.iuqerfsodp9ifjaposdfjhgosurijfaewrwergwea.com", "0x0", "0x0", "INTERNET_FLAG_DONT_CACHE | INTERNET_FLAG_RELOAD", "0x0"]}
    {"api": "WININET.InternetOpenUrlA", "args": ["0xe0", "http://www.iuqerfsodp9ifjaposdfjhgosurijfaewrwergwff.com", "0x0", "0x0", "INTERNET_FLAG_DONT_CACHE | INTERNET_FLAG_RELOAD", "0x0"]}

**network, hex / numeric arguments only**

    {"api": "ws2_32.recv", "args": ["0x4", "0x1211e34", "0x4", "0x0"]}
    {"api": "ws2_32.recv", "args": ["0x4", "0x1211e34", "0x4", "0x0"]}
    {"api": "WS2_32.WSAConnect", "args": ["0x4", "0x40f1f4", "0x10", "0x0"]}

**process, arguments with a locator**

    {"api": "shell32.ShellExecuteW", "args": ["0x0", "open", "Cq\\Windows\\temp\\", "0x0", "C:\\Windows\\temp\\", "0x0"]}
    {"api": "kernel32.WinExec", "args": ["HDD Regenerator.dl", "0x2"]}
    {"api": "kernel32.WinExec", "args": ["HDD Regenerator.dl", "0x2"]}

**process, hex / numeric arguments only**

    {"api": "SHELL32.ShellExecuteExW", "args": ["0x120ff50", "0x0", "0x413284", "0x3c"]}
    {"api": "SHELL32.ShellExecuteExW", "args": ["0x1fae844", "0xffffffff", "0x3c", "0x40"]}
    {"api": "SHELL32.ShellExecuteExW", "args": ["0x12114b8", "0x41be0c", "0x0", "0x3c"]}

