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
            '[math]::Round((Get-PSDrive C).Free/1GB,1)'],
            capture_output=True, text=True, check=True)
        free = float(result.stdout.strip().replace(',', '.'))
        assert free >= 0, 'invalid C: free-space result'
        wait = 0 if free >= 10 else 60
        row = dict(command=command, time=time.time(), free_c_gb=free, wait_seconds=wait)
        record(row)
        print(f'DISK {command}: {free:.1f} GB on C:; ' + ('WAIT 60 s' if wait else 'PASS'), flush=True)
        if not wait:
            return
        time.sleep(wait)
