# Q3: what do the fields that Nebula drops hold?

Presence = non-empty in at least one entry point. Items and extra tokens (the field added as `{'<field>': <items>}` to the filtered report, corrected tokenizer bpe50k_fix) are medians among the reports that have the field. 'Worth adding' = present in >= 5% of the reports of some class AND the presence differs between benign and malware by >= 5 points.

| field | reports with it | benign | malware | malware - benign (points) | median items | median extra tokens | mean extra tokens | texts cut at 2M characters | worth adding |
|---|---|---|---|---|---|---|---|---|---|
| `ep_type` | 100.0% | 100.0% | 100.0% | +0.0 | 1 | 5 | 6 | 0 | no |
| `start_addr` | 100.0% | 100.0% | 100.0% | +0.0 | 1 | 4 | 5 | 0 | no |
| `ep_args` | 100.0% | 100.0% | 100.0% | +0.0 | 4 | 5 | 6 | 0 | no |
| `apihash` | 100.0% | 100.0% | 100.0% | +0.0 | 1 | 27 | 38 | 0 | no |
| `ret_val` | 84.9% | 66.9% | 93.7% | +26.8 | 1 | 1 | 2 | 0 | **yes** |
| `error` | 59.2% | 58.7% | 59.5% | +0.8 | 1 | 350 | 679 | 0 | no |
| `handled_exceptions` | 26.4% | 33.8% | 22.8% | -11.1 | 1 | 74 | 84 | 0 | **yes** |
| `file_access.open_flags` | 24.8% | 25.4% | 24.6% | -0.8 | 1 | 4 | 6 | 0 | no |
| `file_access.access_flags` | 24.5% | 24.9% | 24.2% | -0.7 | 1 | 6 | 7 | 0 | no |
| `file_access.size` | 14.1% | 1.0% | 20.5% | +19.6 | 1 | 5 | 5 | 0 | **yes** |
| `file_access.buffer` | 14.1% | 1.0% | 20.5% | +19.6 | 1 | 5 | 6 | 0 | **yes** |
| `dropped_files` | 10.8% | 0.7% | 15.7% | +15.0 | 2 | 59 | 72 | 0 | **yes** |
| `file_access.data` | 10.8% | 0.4% | 15.8% | +15.4 | 1 | 77 | 359 | 0 | **yes** |
| `process_events` | 4.7% | 0.2% | 6.9% | +6.7 | 1 | 17 | 22 | 0 | **yes** |
| `dynamic_code_segments` | 2.5% | 0.1% | 3.6% | +3.5 | 1 | 16 | 17 | 0 | no |
| `network_events.traffic.proto` | 0.4% | 0.0% | 0.5% | +0.5 | 1 | 5 | 18 | 0 | no |
| `network_events.traffic.headers` | 0.3% | 0.0% | 0.5% | +0.5 | 1 | 7 | 7 | 0 | no |
| `registry_access.value_name` | 0.1% | 0.3% | 0.0% | -0.3 | 1 | 5 | 5 | 0 | no |
| `registry_access.size` | 0.1% | 0.3% | 0.0% | -0.3 | 1 | 4 | 4 | 0 | no |
| `registry_access.buffer` | 0.1% | 0.3% | 0.0% | -0.3 | 1 | 6 | 6 | 0 | no |
| `network_events.traffic.method` | 0.0% | 0.0% | 0.1% | +0.0 | 1 | 6 | 334 | 0 | no |
| `network_events.traffic.type` | 0.0% | 0.0% | 0.1% | +0.0 | 1 | 5 | 200 | 0 | no |
| `network_events.dns` | 0.0% | 0.0% | 0.0% | +0.0 | 1 | 16 | 17 | 0 | no |
| `network_events.traffic.data` | 0.0% | 0.0% | 0.0% | +0.0 | 2 | 17 | 346 | 0 | no |
| `registry_access.handle` | 0.0% | 0.0% | 0.0% | -0.0 | 1 | 5 | 5 | 0 | no |

## Presence by family (the 14 most common fields; the last two columns are the benign families)

| field | backdoor | coinminer | dropper | keylogger | ransomware | rat | trojan | clean | windows_syswow64 |
|---|---|---|---|---|---|---|---|---|---|
| `ep_type` | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| `start_addr` | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| `ep_args` | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| `apihash` | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| `ret_val` | 99.6% | 96.6% | 99.4% | 94.5% | 74.6% | 98.7% | 98.0% | 66.6% | 100.0% |
| `error` | 69.3% | 75.1% | 47.2% | 84.0% | 28.6% | 85.4% | 63.1% | 58.4% | 90.6% |
| `handled_exceptions` | 8.6% | 32.7% | 14.3% | 74.2% | 4.0% | 76.6% | 25.2% | 34.2% | 0.9% |
| `file_access.open_flags` | 56.6% | 20.3% | 18.7% | 10.5% | 3.1% | 0.8% | 28.3% | 25.6% | 0.0% |
| `file_access.access_flags` | 56.6% | 20.3% | 16.8% | 10.5% | 3.1% | 0.8% | 28.1% | 25.2% | 0.0% |
| `file_access.size` | 47.4% | 20.2% | 11.0% | 5.2% | 2.7% | 0.4% | 27.0% | 1.0% | 0.0% |
| `file_access.buffer` | 47.4% | 20.2% | 11.0% | 5.2% | 2.7% | 0.4% | 27.0% | 1.0% | 0.0% |
| `dropped_files` | 46.8% | 0.0% | 5.3% | 0.1% | 0.1% | 0.5% | 26.6% | 0.7% | 0.0% |
| `file_access.data` | 47.4% | 0.0% | 5.2% | 0.1% | 0.0% | 0.1% | 26.5% | 0.4% | 0.0% |
| `process_events` | 11.3% | 18.0% | 4.6% | 0.2% | 0.1% | 0.1% | 7.1% | 0.2% | 0.0% |

## Event values inside `process_events` (events over all reports)

| event | events |
|---|---|
| create | 4,489 |
| mem_alloc | 40 |
| mem_read | 11 |
| mem_write | 1 |

Fields that pass the 'worth adding' rule: `ret_val`, `handled_exceptions`, `file_access.size`, `file_access.buffer`, `dropped_files`, `file_access.data`, `process_events`.

