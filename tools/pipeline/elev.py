"""elev.py pid... -> whether each process token is readable/elevated from this (non-elevated) process."""
import ctypes, sys
from ctypes import wintypes as w
k, a = ctypes.WinDLL('kernel32', use_last_error=True), ctypes.WinDLL('advapi32', use_last_error=True)
for pid in map(int, sys.argv[1:]):
    h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        print(pid, 'OpenProcess error', ctypes.get_last_error()); continue
    t = w.HANDLE()
    if not a.OpenProcessToken(h, 0x0008, ctypes.byref(t)):  # TOKEN_QUERY
        print(pid, 'token unreadable (error %d) -> higher integrity / elevated' % ctypes.get_last_error()); continue
    e, n = w.DWORD(), w.DWORD()
    a.GetTokenInformation(t, 20, ctypes.byref(e), 4, ctypes.byref(n))  # TokenElevation
    print(pid, 'elevated' if e.value else 'not elevated')
