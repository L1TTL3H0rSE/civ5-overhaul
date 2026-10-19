"""Suspend or resume whole process trees: python freeze.py suspend|resume <root pid>..."""
import ctypes
import json
import subprocess
import sys

ntdll = ctypes.WinDLL('ntdll')
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
PROCESS_SUSPEND_RESUME = 0x0800


def processes():
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          'Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name | ConvertTo-Json -Compress'],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def tree(roots):
    rows = processes()
    names = {r['ProcessId']: r['Name'] for r in rows}
    found, frontier = [], [p for p in roots if p in names]
    while frontier:
        pid = frontier.pop()
        found.append(pid)
        frontier += [r['ProcessId'] for r in rows if r['ParentProcessId'] == pid and r['ProcessId'] not in found]
    return [(p, names[p]) for p in found]


def main():
    action, roots = sys.argv[1], [int(x) for x in sys.argv[2:]]
    call = ntdll.NtSuspendProcess if action == 'suspend' else ntdll.NtResumeProcess
    for pid, name in tree(roots):
        handle = kernel32.OpenProcess(PROCESS_SUSPEND_RESUME, False, pid)
        if not handle:
            print(f'{action} FAIL {pid} {name} open error {ctypes.get_last_error()}')
            continue
        status = call(handle) & 0xFFFFFFFF
        kernel32.CloseHandle(handle)
        print(f'{action} {"OK" if status == 0 else hex(status)} {pid} {name}')


if __name__ == '__main__':
    main()
