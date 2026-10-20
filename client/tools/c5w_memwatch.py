"""C5w external memory watcher: every 10 s, private/working set of every client.exe/civ5host64.exe under a run root,
appended to a JSONL on E:. Gate: a client over the cap (default 8 GiB) is stopped (own process only) with the reason logged.
usage: c5w_memwatch.py <run-root> <log.jsonl> [cap_gib]"""
import ctypes
import ctypes.wintypes as w
import json
import os
from pathlib import Path
import subprocess
import sys
import time


class Counters(ctypes.Structure):
    _fields_ = [('cb', w.DWORD), ('PageFaultCount', w.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t),
                ('WorkingSetSize', ctypes.c_size_t), ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
                ('QuotaPagedPoolUsage', ctypes.c_size_t), ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                ('QuotaNonPagedPoolUsage', ctypes.c_size_t), ('PagefileUsage', ctypes.c_size_t),
                ('PeakPagefileUsage', ctypes.c_size_t), ('PrivateUsage', ctypes.c_size_t)]


k32 = ctypes.WinDLL('kernel32', use_last_error=True)
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = w.HANDLE


def processes(root):
    # wmic is gone on 11; PowerShell CIM gives pid + executable path.
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          "Get-CimInstance Win32_Process -Filter \"Name='client.exe' or Name='civ5host64.exe'\" | "
                          "ForEach-Object { \"$($_.ProcessId)|$($_.ExecutablePath)\" }"],
                         capture_output=True, text=True).stdout
    for line in out.splitlines():
        pid, _, path = line.partition('|')
        if path and Path(path).resolve().is_relative_to(root):
            yield int(pid), path


def counters(pid):
    h = k32.OpenProcess(0x1000 | 0x0001, False, pid)  # QUERY_LIMITED_INFORMATION | TERMINATE
    if not h:
        return None, None
    c = Counters(); c.cb = ctypes.sizeof(c)
    ok = psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb)
    return h, c if ok else None


def main():
    root, log = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    cap = float(sys.argv[3]) if len(sys.argv) > 3 else 8.0
    started, seen = time.time(), False
    while True:
        rows = []
        for pid, path in processes(root):
            h, c = counters(pid)
            if not c:
                continue
            seen = True
            row = dict(t=round(time.time() - started, 1), at=time.strftime('%H:%M:%S'), pid=pid, exe=Path(path).name,
                       private_mb=c.PrivateUsage >> 20, ws_mb=c.WorkingSetSize >> 20, peak_ws_mb=c.PeakWorkingSetSize >> 20,
                       peak_commit_mb=c.PeakPagefileUsage >> 20)
            if row['exe'] == 'client.exe' and c.PrivateUsage > cap * 1024**3:
                row['gate'] = 'client private %.2f GiB > cap %.1f GiB: stopped by c5w_memwatch' % (c.PrivateUsage / 1024**3, cap)
                k32.TerminateProcess(h, 87)
            k32.CloseHandle(h)
            rows.append(row)
        with log.open('a', encoding='utf-8') as f:
            for row in rows:
                f.write(json.dumps(row) + '\n')
        if seen and not rows:
            return
        time.sleep(10)


if __name__ == '__main__':
    main()
