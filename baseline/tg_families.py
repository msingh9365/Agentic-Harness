"""
TIMELINE / GRAPH feasibility (results/timeline_graph/NOTES.md): the executable definitions of the API families, the event-to-family table and the string / link-value tests.   (OURS; fixed BEFORE any statistic was computed)

An API name is `module.Function` (e.g. kernel32.CreateFileW); the family test uses the lower-case function name after the last dot.
"""
import re

# ----------------------------------------------------------------------------- API families (regex on the lower-case function name)
FAMILY = {
    "FILE_OPEN": r"^(createfile(a|w|2|transacteda|transactedw)?|openfile|ntcreatefile|ntopenfile|zwcreatefile|zwopenfile|_lopen|_lcreat)$",
    "FILE_READ": r"^(readfile(ex|scatter)?|ntreadfile|zwreadfile|_lread)$",
    "FILE_WRITE": r"^(writefile(ex|gather)?|ntwritefile|zwwritefile|_lwrite)$",
    "FILE_DELETE": r"^(deletefile(a|w|transacteda|transactedw)?|ntdeletefile|zwdeletefile)$",
    "FILE_MOVE": r"^(movefile(a|w|exa|exw|transacteda|transactedw|withprogressa|withprogressw)?|replacefile(a|w)?)$",
    "FILE_COPY": r"^(copyfile(a|w|exa|exw|2|transacteda|transactedw)?)$",
    "REG_OPEN": r"^(regopenkey(a|w|exa|exw|transacteda|transactedw)?|regcreatekey(a|w|exa|exw|transacteda|transactedw)?|ntopenkey(ex)?|ntcreatekey|zwopenkey(ex)?|zwcreatekey)$",
    "REG_SET": r"^(regsetvalue(a|w|exa|exw)?|regsetkeyvalue(a|w)?|ntsetvaluekey|zwsetvaluekey)$",
    "REG_QUERY": r"^(regqueryvalue(a|w|exa|exw)?|reggetvalue(a|w)?|ntqueryvaluekey|zwqueryvaluekey)$",
    "REG_DELETE": r"^(regdeletekey(a|w|exa|exw)?|regdeletevalue(a|w)?|regdeletekeyvalue(a|w)?|ntdeletekey|ntdeletevaluekey|zwdeletekey|zwdeletevaluekey)$",
    "NET_TRAFFIC": r"^(connect|wsaconnect|internet(connect|openurl|readfile|writefile)(a|w)?|http(openrequest|sendrequest)(a|w|exa|exw)?|urldownloadtofile(a|w)?|send|sendto|wsasend|wsasendto)$",
    "NET_DNS": r"^(gethostbyname|getaddrinfo|getaddrinfow|getaddrinfoex(a|w)?|dnsquery(_a|_w|_utf8|a|w)?|wsaasyncgethostbyname)$",
    "NET_RECV": r"^(recv|recvfrom|wsarecv|wsarecvfrom)$",
    "PROC_CREATE": r"^(createprocess(a|w|asusera|asuserw|internala|internalw|withlogonw|withtokenw)?|winexec|shellexecute(a|w|exa|exw)?|ntcreateuserprocess|zwcreateuserprocess|ntcreateprocess(ex)?|zwcreateprocess(ex)?)$",
    "MEM_ALLOC": r"^(virtualalloc(ex)?|ntallocatevirtualmemory|zwallocatevirtualmemory)$",
}
FAMILY_RE = {k: re.compile(v) for k, v in FAMILY.items()}

# ----------------------------------------------------------------------------- event -> matching group (the n-th event of a group is matched to the n-th call of that API family)
# (list name, event value or None = every item) -> group; events of a type that is not in the table are "unmapped"
EVENT_GROUP = {
    ("file_access", "create"): "FILE_OPEN", ("file_access", "open"): "FILE_OPEN", ("file_access", "read"): "FILE_READ", ("file_access", "write"): "FILE_WRITE",
    ("file_access", "delete"): "FILE_DELETE", ("file_access", "move"): "FILE_MOVE", ("file_access", "rename"): "FILE_MOVE", ("file_access", "copy"): "FILE_COPY",
    ("registry_access", "open_key"): "REG_OPEN", ("registry_access", "create_key"): "REG_OPEN", ("registry_access", "set_value"): "REG_SET", ("registry_access", "query_value"): "REG_QUERY",
    ("registry_access", "delete_key"): "REG_DELETE", ("registry_access", "delete_value"): "REG_DELETE",
    ("network_events.traffic", None): "NET_TRAFFIC", ("network_events.dns", None): "NET_DNS",
    ("process_events", "create"): "PROC_CREATE", ("process_events", "mem_alloc"): "MEM_ALLOC",
}
GROUP_KIND = {"FILE_OPEN": "file", "FILE_READ": "file", "FILE_WRITE": "file", "FILE_DELETE": "file", "FILE_MOVE": "file", "FILE_COPY": "file", "REG_OPEN": "registry", "REG_SET": "registry", "REG_QUERY": "registry",
              "REG_DELETE": "registry", "NET_TRAFFIC": "network", "NET_DNS": "network", "NET_RECV": "network", "PROC_CREATE": "process", "MEM_ALLOC": "process"}
# Q1 groups (calls whose arguments should carry a path / key / URL / host / command): the file, registry, network, process families of the user's list (MEM_ALLOC has no text and is not in Q1)
Q1_GROUPS = {"file": ["FILE_OPEN", "FILE_READ", "FILE_WRITE", "FILE_DELETE", "FILE_MOVE", "FILE_COPY"], "registry": ["REG_OPEN", "REG_SET", "REG_QUERY", "REG_DELETE"],
             "network": ["NET_TRAFFIC", "NET_DNS", "NET_RECV"], "process": ["PROC_CREATE"]}
# the text fields of an event that can be compared with the call arguments
EVENT_TEXT_KEYS = {"file_access": ["path"], "registry_access": ["path"], "network_events.traffic": ["server"], "network_events.dns": ["query"], "process_events": ["path", "cmdline"]}


def fn_of(api_name):
    return str(api_name).lower().rsplit(".", 1)[-1]


def groups_of(api_name):
    """the families (usually 0 or 1) a call belongs to"""
    f = fn_of(api_name)
    return [g for g, rx in FAMILY_RE.items() if rx.match(f)]


# ----------------------------------------------------------------------------- argument strings
HEX = re.compile(r"^0x[0-9a-fA-F]+$")
NUM = re.compile(r"^-?\d+$")


def arg_kind(a):
    """'hex' | 'num' | 'empty' | 'text' (anything else with at least 2 characters after stripping) | 'short'"""
    s = str(a).strip()
    if s == "":
        return "empty"
    if HEX.match(s):
        return "hex"
    if NUM.match(s):
        return "num"
    return "text" if len(s) >= 2 else "short"


def is_locator(a):
    """readable text that looks like a path / registry key / URL / host name / command: contains a path separator, a colon, or a dot between letters, or starts with http / hkey, and has >= 3 alphanumerics"""
    s = str(a).strip()
    if arg_kind(s) != "text" or sum(c.isalnum() for c in s) < 3:
        return False
    low = s.lower()
    return ("\\" in s) or ("/" in s) or (":" in s) or bool(re.search(r"[a-z]\.[a-z]", low)) or low.startswith(("http", "hkey"))


def norm_path(s):
    """normal form for the comparison of an event path with a call argument: lower case, '/' -> '\\', quotes / NUL stripped, repeated backslashes collapsed, trailing backslash dropped"""
    s = str(s).replace("\x00", "").strip().strip("\"'").lower().replace("/", "\\")
    s = re.sub(r"\\+", r"\\", s)
    return s.rstrip("\\")


def agree(arg, event_text, min_len=4):
    """(strict, lenient): strict = equal after normalisation; lenient = strict, or one normalised string contains the other (the shorter has >= min_len characters)"""
    a, e = norm_path(arg), norm_path(event_text)
    if not a or not e:
        return False, False
    if a == e:
        return True, True
    short, long_ = (a, e) if len(a) <= len(e) else (e, a)
    return False, len(short) >= min_len and short in long_


# ----------------------------------------------------------------------------- link values (Q4)
TRIVIAL = {0x0, 0x1, 0xffffffff, 0xffffffffffffffff}


def link_value(v):
    """the lower-case hex string if `v` can be a link value, else None: matches ^0x[0-9a-f]+$, integer >= 0x100, not 0xffffffff / 0xffffffffffffffff"""
    s = str(v).strip().lower()
    if not HEX.match(s):
        return None
    n = int(s, 16)
    return None if (n < 0x100 or n in TRIVIAL) else s
