# Q2: can events be matched to the calls that caused them?

Per entry point and event group, the n-th event is matched to the n-th call of the API family (table `EVENT_GROUP` in `baseline/tg_families.py`). Events of a type that is not in the table are **unmapped and count as unmatched**.

## Overall, by class and by malware family

|  | reports | events | events matched (unmapped = unmatched) | reports with events | of these: ALL events matched |
|---|---|---|---|---|---|
| all | 75,298 | 86,779 | 95.9% | 24,707 | 99.1% |
| benign | 24,668 | 14,176 | 97.7% | 7,921 | 98.2% |
| malware | 50,630 | 72,603 | 95.5% | 16,786 | 99.5% |
| backdoor | 11,061 | 40,987 | 92.5% | 6,289 | 99.9% |
| coinminer | 6,891 | 4,080 | 99.9% | 1,419 | 99.8% |
| dropper | 8,243 | 6,289 | 99.6% | 3,012 | 99.7% |
| keylogger | 4,378 | 10,010 | 100.0% | 2,339 | 100.0% |
| ransomware | 9,627 | 1,078 | 94.2% | 346 | 98.3% |
| rat | 1,697 | 444 | 100.0% | 120 | 100.0% |
| trojan | 8,733 | 9,715 | 99.3% | 3,261 | 98.3% |
| clean | 24,433 | 14,172 | 97.7% | 7,918 | 98.2% |
| windows_syswow64 | 235 | 4 | 100.0% | 3 | 100.0% |

Events of unmapped types: 101 of 86,779 (0.1%); events matched among the MAPPED types only: 96.0%.

## By event type

| list | event | events | matched | share | table |
|---|---|---|---|---|---|
| file_access | create | 28,446 | 28,301 | 99.5% | mapped |
| registry_access | open_key | 22,828 | 22,828 | 100.0% | mapped |
| file_access | write | 10,743 | 10,634 | 99.0% | mapped |
| file_access | open | 9,244 | 9,243 | 100.0% | mapped |
| file_access | read | 6,937 | 6,937 | 100.0% | mapped |
| process_events | create | 4,489 | 4,489 | 100.0% | mapped |
| network_events.traffic | None | 3,893 | 688 | 17.7% | mapped |
| registry_access | read_value | 79 | 0 | 0.0% | **unmapped** |
| process_events | mem_alloc | 40 | 40 | 100.0% | mapped |
| registry_access | create_key | 37 | 37 | 100.0% | mapped |
| network_events.dns | None | 21 | 21 | 100.0% | mapped |
| process_events | mem_read | 11 | 0 | 0.0% | **unmapped** |
| file_access | directory_create | 10 | 0 | 0.0% | **unmapped** |
| process_events | mem_write | 1 | 0 | 0.0% | **unmapped** |

## By group: events against calls of the family (entry points that have the group)

| group | entry points | events | calls of the family | matched | EPs with MORE events than calls | EPs with MORE calls than events |
|---|---|---|---|---|---|---|
| FILE_OPEN | 18,909 | 37,690 | 40,569 | 37,544 | 0.6% | 3.7% |
| REG_OPEN | 7,890 | 22,865 | 28,509 | 22,865 | 0.0% | 34.1% |
| FILE_WRITE | 8,303 | 10,743 | 28,861 | 10,634 | 0.9% | 46.9% |
| FILE_READ | 6,943 | 6,937 | 20,724 | 6,937 | 0.0% | 53.5% |
| PROC_CREATE | 3,520 | 4,489 | 4,495 | 4,489 | 0.0% | 0.2% |
| NET_TRAFFIC | 685 | 3,893 | 695 | 688 | 60.7% | 0.9% |
| MEM_ALLOC | 14,130 | 40 | 67,648 | 40 | 0.0% | 100.0% |
| NET_DNS | 21 | 21 | 22 | 21 | 0.0% | 4.8% |
| FILE_DELETE | 6,239 | 0 | 7,066 | 0 | 0.0% | 100.0% |
| FILE_MOVE | 1,203 | 0 | 1,203 | 0 | 0.0% | 100.0% |
| REG_DELETE | 4 | 0 | 8 | 0 | 0.0% | 100.0% |
| REG_SET | 308 | 0 | 338 | 0 | 0.0% | 100.0% |
| FILE_COPY | 115 | 0 | 160 | 0 | 0.0% | 100.0% |
| REG_QUERY | 167 | 0 | 216 | 0 | 0.0% | 100.0% |

Count mismatches are normal: a call of the family does not always produce an event (failed open, repeated read of an open file), and an event can come from an API outside the family. Examples of event surplus or call surplus (group, row, EP, events, calls, first event):

    FILE_READ row 0 ep 0: 1 events, 2 calls, first event {'event': 'read', 'path': 'C:\\Windows\\system32\\0009064322cdc719a82317553b805cbbc64230a9212d3b8aad1ea1b78d3bf10a', 'size': 455632, 'buffer': '0x71000'}
    MEM_ALLOC row 1 ep 0: 0 events, 2 calls, first event 
    FILE_DELETE row 1 ep 0: 0 events, 1 calls, first event 
    FILE_WRITE row 3 ep 0: 1 events, 4 calls, first event {'event': 'write', 'path': '', 'data': 'd29yay5oZWxzaW5raS5maQ==DQo=dHJpem5hZG1zaW5raS5maQ==DQo=', 'size': 36, 'buffer': '0x1210f35'}
    FILE_DELETE row 4 ep 0: 0 events, 1 calls, first event 
    FILE_READ row 4 ep 0: 1 events, 2 calls, first event {'event': 'read', 'path': 'C:\\Windows\\system32\\002a878755f82b7e2e04fabc845438718df3cfab04429202abb37b801e4526b4', 'size': 675725, 'buffer': '0xa6000'}
    FILE_READ row 5 ep 0: 1 events, 2 calls, first event {'event': 'read', 'path': 'C:\\Windows\\system32\\002ff34698cb96c978e64615adc2aea4abef6a2e85e1dee5d46968db5d215129', 'size': 419118, 'buffer': '0x68000'}
    FILE_WRITE row 6 ep 0: 1 events, 4 calls, first event {'event': 'write', 'path': '', 'data': 'd29yay5oZWxzaW5raS5maQ==DQo=dHJpem5hZG1zaW5raS5maQ==DQo=', 'size': 36, 'buffer': '0x1210f35'}
    FILE_READ row 8 ep 0: 1 events, 2 calls, first event {'event': 'read', 'path': 'C:\\Windows\\system32\\004b22bb512030d3a10c5d5027881084a3ddeff4f9ec0a93ddf760b13c3cf0e4', 'size': 468376, 'buffer': '0x74000'}
    FILE_WRITE row 10 ep 0: 1 events, 4 calls, first event {'event': 'write', 'path': '', 'data': 'd29yay5oZWxzaW5raS5maQ==DQo=dHJpem5hZG1zaW5raS5maQ==DQo=', 'size': 36, 'buffer': '0x1210f35'}
    FILE_WRITE row 12 ep 0: 1 events, 4 calls, first event {'event': 'write', 'path': '', 'data': 'd29yay5oZWxzaW5raS5maQ==DQo=dHJpem5hZG1zaW5raS5maQ==DQo=', 'size': 36, 'buffer': '0x1210f35'}
    MEM_ALLOC row 13 ep 0: 0 events, 2 calls, first event 
    MEM_ALLOC row 14 ep 0: 0 events, 2 calls, first event 
    FILE_WRITE row 15 ep 0: 1 events, 4 calls, first event {'event': 'write', 'path': '', 'data': 'd29yay5oZWxzaW5raS5maQ==DQo=dHJpem5hZG1zaW5raS5maQ==DQo=', 'size': 36, 'buffer': '0x1210f35'}
    FILE_DELETE row 19 ep 0: 0 events, 1 calls, first event 
    FILE_READ row 19 ep 0: 1 events, 2 calls, first event {'event': 'read', 'path': 'C:\\Windows\\system32\\006cae5159480d2deea3156d976bcbee5fca69d321d29be036a536111c0b3d70', 'size': 122718, 'buffer': '0x1f000'}
    FILE_DELETE row 20 ep 0: 0 events, 1 calls, first event 
    REG_OPEN row 22 ep 0: 0 events, 1 calls, first event 
    MEM_ALLOC row 25 ep 0: 0 events, 2 calls, first event 
    MEM_ALLOC row 31 ep 0: 0 events, 2 calls, first event 
    FILE_DELETE row 39 ep 0: 0 events, 1 calls, first event 
    REG_OPEN row 185 ep 0: 0 events, 1 calls, first event 
    FILE_OPEN row 187 ep 0: 5 events, 6 calls, first event {'event': 'create', 'path': 'C:\\Windows\\temp\\golfinfo.ini', 'open_flags': ['OPEN_EXISTING'], 'access_flags': ['GENERIC_READ']}
    FILE_OPEN row 445 ep 0: 0 events, 1 calls, first event 
    REG_OPEN row 495 ep 0: 0 events, 1 calls, first event 
    FILE_OPEN row 948 ep 0: 5 events, 6 calls, first event {'event': 'create', 'path': 'C:\\Windows\\temp\\golfinfo.ini', 'open_flags': ['OPEN_EXISTING'], 'access_flags': ['GENERIC_READ']}
    REG_OPEN row 1180 ep 0: 1 events, 3 calls, first event {'event': 'open_key', 'path': 'HKEY_CURRENT_USER\\Software\\Microsoft\\Windows NT\\CurrentVersion\\Windows'}
    REG_OPEN row 1229 ep 0: 0 events, 1 calls, first event 
    FILE_OPEN row 1302 ep 0: 5 events, 6 calls, first event {'event': 'create', 'path': 'C:\\Windows\\temp\\golfinfo.ini', 'open_flags': ['OPEN_EXISTING'], 'access_flags': ['GENERIC_READ']}
    FILE_MOVE row 1351 ep 0: 0 events, 1 calls, first event 
    FILE_OPEN row 1461 ep 0: 5 events, 6 calls, first event {'event': 'create', 'path': 'C:\\Windows\\temp\\golfinfo.ini', 'open_flags': ['OPEN_EXISTING'], 'access_flags': ['GENERIC_READ']}
    REG_DELETE row 4680 ep 0: 0 events, 3 calls, first event 
    REG_SET row 7465 ep 0: 0 events, 5 calls, first event 
    REG_DELETE row 7479 ep 0: 0 events, 1 calls, first event 
    REG_DELETE row 8678 ep 0: 0 events, 3 calls, first event 
    REG_SET row 9016 ep 0: 0 events, 5 calls, first event 
    REG_SET row 9044 ep 0: 0 events, 5 calls, first event 
    FILE_MOVE row 10624 ep 0: 0 events, 1 calls, first event 
    REG_SET row 10876 ep 0: 0 events, 5 calls, first event 
    FILE_COPY row 11173 ep 0: 0 events, 1 calls, first event 
    REG_QUERY row 11534 ep 0: 0 events, 1 calls, first event 
    REG_QUERY row 11592 ep 0: 0 events, 1 calls, first event 
    REG_QUERY row 11626 ep 0: 0 events, 1 calls, first event 
    REG_QUERY row 11832 ep 0: 0 events, 1 calls, first event 
    REG_QUERY row 11859 ep 0: 0 events, 1 calls, first event 
    FILE_COPY row 12100 ep 0: 0 events, 1 calls, first event 
    REG_SET row 12106 ep 0: 0 events, 1 calls, first event 
    PROC_CREATE row 12883 ep 0: 0 events, 1 calls, first event 
    FILE_COPY row 13137 ep 0: 0 events, 1 calls, first event 
    FILE_COPY row 13438 ep 0: 0 events, 1 calls, first event 
    FILE_COPY row 13641 ep 0: 0 events, 1 calls, first event 
    PROC_CREATE row 14651 ep 0: 0 events, 1 calls, first event 
    FILE_MOVE row 15681 ep 0: 0 events, 1 calls, first event 
    REG_DELETE row 18502 ep 1: 0 events, 1 calls, first event 
    NET_TRAFFIC row 19395 ep 0: 129 events, 15 calls, first event {'server': '0.0.0.0', 'proto': 'udp', 'port': 15000, 'method': 'winsock.bind', 'type': 'bind'}
    NET_TRAFFIC row 21251 ep 0: 2 events, 0 calls, first event {'server': '0.0.0.0', 'proto': 'tcp', 'port': 8892, 'method': 'winsock.bind', 'type': 'bind'}
    PROC_CREATE row 23163 ep 0: 0 events, 1 calls, first event 
    PROC_CREATE row 30692 ep 0: 0 events, 1 calls, first event 
    NET_TRAFFIC row 32144 ep 0: 3 events, 0 calls, first event {'server': '0.0.0.0', 'proto': 'tcp', 'port': 0, 'method': 'winsock.bind', 'type': 'bind'}
    NET_TRAFFIC row 32563 ep 0: 2 events, 0 calls, first event {'server': '0.0.0.0', 'proto': 'tcp', 'port': 12000, 'method': 'winsock.bind', 'type': 'bind'}
    NET_DNS row 33051 ep 2: 0 events, 1 calls, first event 
    PROC_CREATE row 33544 ep 0: 0 events, 1 calls, first event 
    FILE_MOVE row 35330 ep 0: 0 events, 1 calls, first event 
    FILE_MOVE row 35497 ep 0: 0 events, 1 calls, first event 
    NET_TRAFFIC row 51230 ep 2: 0 events, 1 calls, first event 

## Agreement of the matched event text with the call arguments

Pairs whose call has a locator among its arguments; strict = equal after normalisation, lenient = equal or one contains the other (shorter >= 4 characters).

| event kind | pairs with a locator | strict agreement | lenient agreement |
|---|---|---|---|
| all | 59,275 | 59.0% | 99.3% |
| file | 31,708 | 98.7% | 98.7% |
| registry | 22,854 | 0.0% | 99.9% |
| process | 4,487 | 81.4% | 100.0% |
| network | 226 | 1.3% | 100.0% |

## Post hoc control: the same events against a DIFFERENT call of the same family (the next call of the family in the entry point; pairs where both calls have a locator)

If the agreement above were only an artefact of the shared prefix of paths and keys, this table would show similar values. Not used in any GO test.

| event kind | pairs | strict agreement | lenient agreement |
|---|---|---|---|
| all | 42,784 | 1.6% | 31.4% |
| file | 21,187 | 3.3% | 3.4% |
| process | 1,950 | 0.0% | 0.1% |
| registry | 19,644 | 0.0% | 64.8% |
| network | 3 | 0.0% | 33.3% |

## GO / NO-GO of the timeline

- events matched (all events, unmapped = unmatched): **95.9%** (threshold 90%) -> pass
- lenient agreement of the matched text: **99.3%** (threshold 95%) -> pass
- **GO**

