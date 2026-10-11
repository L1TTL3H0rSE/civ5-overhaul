"""CL4 disk admission: preserve files and wait for at least 10 GiB on C:."""
import json
import os
from pathlib import Path
import subprocess
import threading
import time

_log_lock = threading.Lock()

def wait(name, log):
    log = Path(log)
    while True:
        sample = subprocess.run(['powershell', '-NoProfile', '-Command',
            '[math]::Round((Get-PSDrive C).Free/1GB,1)'],
            capture_output=True, text=True, check=True)
        free = float(sample.stdout.strip().replace(',', '.'))
        extra = {}
        admitted = free >= 10
        if os.environ.get('CIV5_CL6_ROOT'):
            sample_d = subprocess.run(['powershell', '-NoProfile', '-Command',
                '[math]::Round((Get-PSDrive D).Free/1GB,1)'],
                capture_output=True, text=True, check=True)
            free_d = float(sample_d.stdout.strip().replace(',', '.'))
            root = Path(os.environ['CIV5_CL6_ROOT']).resolve()
            if root != Path('D:/civ5-cl6-20261011').resolve():
                raise ValueError('CL6 disk accounting requires its private D: root')
            used = sum(p.stat().st_size for p in root.rglob('*') if p.is_file()) / 1024**3
            extra = dict(d_free_gb=free_d, d_minimum_gb=60, task_used_gb=used, task_limit_gb=60)
            admitted = admitted and free_d >= 60 and used < 60
        row = dict(command=name, time=time.time(), free_gb=free, minimum_gb=10,
                   wait_seconds=0 if admitted else 60, **extra)
        print(f'DISK {name}: C={free:.1f} GB {extra}; ' + ('PASS' if admitted else 'WAIT 60 s'), flush=True)
        # This small admission log is the only write permitted while waiting.
        log.parent.mkdir(parents=True, exist_ok=True)
        with _log_lock, log.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row)+'\n')
        if admitted:
            return row
        time.sleep(60)
