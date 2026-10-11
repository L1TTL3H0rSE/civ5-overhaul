"""C6b recovery disk gate; preserve artifacts and wait without deleting anything."""
import json
import msvcrt
from pathlib import Path
import subprocess
import time

LOG = Path(__file__).resolve().parents[1] / 'out/disk-gates.jsonl'


def record(row):
    with LOG.open('a', encoding='utf-8') as log:
        log.seek(0)
        msvcrt.locking(log.fileno(), msvcrt.LK_LOCK, 1)
        try:
            log.seek(0, 2)
            log.write(json.dumps(row) + '\n')
            log.flush()
        finally:
            log.seek(0)
            msvcrt.locking(log.fileno(), msvcrt.LK_UNLCK, 1)


def disk_gate(command):
    while True:
        result = subprocess.run(['powershell', '-NoProfile', '-Command',
            '[math]::Round((Get-PSDrive C).Free/1GB,1); [math]::Round((Get-PSDrive D).Free/1GB,1)'],
            capture_output=True, text=True, check=True)
        free, free_d = (float(v.replace(',', '.')) for v in result.stdout.split())
        assert free >= 0 and free_d >= 0, 'invalid free-space result'
        wait = 0 if free >= 10 and free_d >= 60 else 60
        row = dict(command=command, time=time.time(), free_c_gb=free, free_d_gb=free_d, wait_seconds=wait)
        record(row)
        print(f'DISK {command}: C {free:.1f}, D {free_d:.1f} GB; ' + ('WAIT 60 s' if wait else 'PASS'), flush=True)
        if not wait:
            return
        time.sleep(wait)
