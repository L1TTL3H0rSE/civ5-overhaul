"""D1: list Section objects in object-manager directories (default \\BaseNamedObjects and session dirs),
group by name prefix, and query sizes where the DACL lets a standard user open SECTION_QUERY.
Usage: named_sections.py [dir ...]"""
import ctypes, ctypes.wintypes as w, collections, json, re, sys

nt = ctypes.WinDLL("ntdll")


class US(ctypes.Structure):
    _fields_ = [("Length", w.USHORT), ("MaximumLength", w.USHORT), ("Buffer", w.LPWSTR)]


class OA(ctypes.Structure):
    _fields_ = [("Length", w.ULONG), ("RootDirectory", w.HANDLE), ("ObjectName", ctypes.POINTER(US)),
                ("Attributes", w.ULONG), ("SecurityDescriptor", ctypes.c_void_p), ("SecurityQualityOfService", ctypes.c_void_p)]


class DIRINFO(ctypes.Structure):
    _fields_ = [("Name", US), ("TypeName", US)]


class SBI(ctypes.Structure):
    _fields_ = [("Base", ctypes.c_void_p), ("Attr", w.ULONG), ("Size", ctypes.c_longlong)]


def oa(name, root=None):
    us = US(len(name) * 2, len(name) * 2 + 2, name)
    o = OA(ctypes.sizeof(OA), root, ctypes.pointer(us), 0x40, None, None)  # OBJ_CASE_INSENSITIVE
    o._keep = us
    return o


def opendir(path):
    h = w.HANDLE()
    st = nt.NtOpenDirectoryObject(ctypes.byref(h), 0x0001, ctypes.byref(oa(path)))  # DIRECTORY_QUERY
    return h if st == 0 else None


def listdir(h):
    ctx, out = w.ULONG(0), []
    buf = ctypes.create_string_buffer(1 << 16)
    while True:
        ret = w.ULONG()
        st = nt.NtQueryDirectoryObject(h, buf, len(buf), False, False, ctypes.byref(ctx), ctypes.byref(ret)) & 0xFFFFFFFF
        if st not in (0, 0x105):  # SUCCESS / MORE_ENTRIES
            return out
        arr = ctypes.cast(buf, ctypes.POINTER(DIRINFO))
        i = 0
        while arr[i].Name.Length:
            out.append((arr[i].Name.Buffer[:arr[i].Name.Length // 2], arr[i].TypeName.Buffer[:arr[i].TypeName.Length // 2]))
            i += 1
        if st == 0:
            return out


def section_size(dirh, name):
    h = w.HANDLE()
    if nt.NtOpenSection(ctypes.byref(h), 0x0001, ctypes.byref(oa(name, dirh))) != 0:
        return None
    s = SBI()
    st = nt.NtQuerySection(h, 0, ctypes.byref(s), ctypes.sizeof(s), None)
    ctypes.WinDLL("kernel32").CloseHandle(h)
    return (s.Size, s.Attr) if st == 0 else None


def scan(path):
    h = opendir(path)
    if not h:
        return {"dir": path, "error": "open denied"}
    ents = listdir(h)
    groups = collections.defaultdict(lambda: [0, 0, 0, 0, ""])  # count, sized, bytes(commit, non-file), denied, example
    for name, typ in ents:
        if typ != "Section":
            continue
        key = re.sub(r"[0-9A-Fa-f]{4,}|\d+", "#", name)[:80]
        g = groups[key]
        g[0] += 1
        g[4] = g[4] or name
        r = section_size(h, name)
        if r is None:
            g[3] += 1
        else:
            g[1] += 1
            if not r[1] & (0x800000 | 0x1000000 | 0x4000000):
                g[2] += r[0]
    rows = sorted(groups.items(), key=lambda kv: (-kv[1][2], -kv[1][0]))
    return {"dir": path, "entries": len(ents), "sections": sum(g[0] for g in groups.values()),
            "sized_commit_mb": round(sum(g[2] for g in groups.values()) / 2 ** 20, 1),
            "groups": [{"pattern": k, "count": g[0], "sized": g[1], "commit_mb": round(g[2] / 2 ** 20, 1), "denied": g[3], "example": g[4]}
                       for k, g in rows[:20]]}


if __name__ == "__main__":
    dirs = sys.argv[1:] or [r"\BaseNamedObjects", r"\Sessions\0\BaseNamedObjects", r"\Sessions\1\BaseNamedObjects",
                            r"\Sessions\2\BaseNamedObjects"]
    for d in dirs:
        print(json.dumps(scan(d), ensure_ascii=False))
