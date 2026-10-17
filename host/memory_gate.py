"""Admission gate for CL2 compiler/linker and native load operations."""
import json
import os
from pathlib import Path
import subprocess
import threading
import time

_log_lock = threading.Lock()

def check_deadline(name):
    """CL8 relaunch budget bounds admission waits, never a running native call."""
    deadline = os.environ.get('CIV5_CL8_ADMISSION_DEADLINE')
    if not deadline or time.time() < float(deadline):
        return
    path = Path(os.environ['CIV5_CL8_ADMISSION_EXPIRED'])
    path.write_text(json.dumps(dict(command=name, time=time.time(),
        deadline=float(deadline), status='NOT RUN',
        reason='CL8 admission budget expired; no native step started'))+'\n', encoding='utf-8')
    raise TimeoutError('CL8 admission budget expired before ' + name)


def disk_wait(name, log):
    if os.environ.get('CIV5_CL12_ROOT') or os.environ.get('CIV5_CL11_ROOT') or os.environ.get('CIV5_CL10_ROOT') or os.environ.get('CIV5_CL9_ROOT') or os.environ.get('CIV5_CL8_ROOT') or os.environ.get('CIV5_CL7_ROOT') or os.environ.get('CIV5_CL6_ROOT'):
        from host import disk_gate
        return disk_gate.wait(name, log)
    log = Path(log)
    while True:
        check_deadline(name)
        result = subprocess.run(['powershell', '-NoProfile', '-Command',
            '(Get-PSDrive C).Free/1GB'],
            capture_output=True, text=True, check=True)
        free = float(result.stdout.strip().replace(',', '.'))
        row = dict(command=name, time=time.time(), free_gb=free, minimum_gb=10,
                   wait_seconds=0 if free >= 10 else 60)
        # Gate receipts live on D: with the run, including while C: is full.
        log.parent.mkdir(parents=True, exist_ok=True)
        with _log_lock, log.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row) + '\n')
        print(f'DISK {name}: {free:.1f} GB; ' + ('PASS' if free >= 10 else 'WAIT 60 s'), flush=True)
        if free >= 10:
            check_deadline(name)
            return row
        time.sleep(60)


def wait(name, log, minimum_mb=6144):
    log = Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    while True:
        check_deadline(name)
        if os.environ.get('CIV5_CL4_DISK_GATE_LOG'):
            # Recheck disk after every memory wait, including unchanged CL2/CL3 callers.
            try:
                from . import disk_gate
            except ImportError:
                import disk_gate
            disk_gate.wait(name, os.environ['CIV5_CL4_DISK_GATE_LOG'])
        result = subprocess.run(['powershell', '-NoProfile', '-Command',
            '(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | % { ($_.CommitLimit - $_.CommittedBytes)/1MB })'],
            capture_output=True, text=True, check=True)
        free = float(result.stdout.strip().replace(',', '.'))
        row = dict(command=name, time=time.time(), free_commit_mb=free, minimum_mb=minimum_mb,
                   wait_seconds=0 if free >= minimum_mb else 60)
        with _log_lock, log.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row) + '\n')
        print(f'MEMORY {name}: {free:.1f} MB; ' + ('PASS' if free >= minimum_mb else 'WAIT 60 s'), flush=True)
        if free >= minimum_mb:
            check_deadline(name)
            return row
        time.sleep(60)


if __name__ == '__main__':
    import sys
    wait(sys.argv[1], sys.argv[2])
