"""CL4 disk admission: preserve files and wait for at least 10 GiB on C:."""
import json
import os
from pathlib import Path
import subprocess
import threading
import time

_log_lock = threading.Lock()

def wait(name, log):
    try:
        from .memory_gate import check_deadline
    except ImportError:
        from memory_gate import check_deadline
    log = Path(log)
    while True:
        check_deadline(name)
        sample = subprocess.run(['powershell', '-NoProfile', '-Command',
            '(Get-PSDrive C).Free/1GB'],
            capture_output=True, text=True, check=True)
        free = float(sample.stdout.strip().replace(',', '.'))
        extra = {}
        admitted = free >= 10
        task_root = os.environ.get('CIV5_CL9_ROOT') or os.environ.get('CIV5_CL8_ROOT') or os.environ.get('CIV5_CL7_ROOT') or os.environ.get('CIV5_CL6_ROOT')
        if task_root:
            sample_d = subprocess.run(['powershell', '-NoProfile', '-Command',
                '(Get-PSDrive D).Free/1GB'],
                capture_output=True, text=True, check=True)
            free_d = float(sample_d.stdout.strip().replace(',', '.'))
            root = Path(task_root).resolve()
            expected = (str(Path(__file__).resolve().parents[1]) if os.environ.get('CIV5_CL9_ROOT') else
                        'D:/civ5-cl8-20261012' if os.environ.get('CIV5_CL8_ROOT') else
                        'D:/civ5-cl7-20261012' if os.environ.get('CIV5_CL7_ROOT') else 'D:/civ5-cl6-20261011')
            if root != Path(expected).resolve():
                raise ValueError('disk accounting requires the task private root')
            used = sum(p.stat().st_size for p in root.rglob('*') if p.is_file()) / 1024**3
            limit = 40 if os.environ.get('CIV5_CL9_ROOT') else 60
            extra = dict(d_free_gb=free_d, d_minimum_gb=60, task_used_gb=used, task_limit_gb=limit)
            admitted = admitted and free_d >= 60 and used < limit
        row = dict(command=name, time=time.time(), free_gb=free, minimum_gb=10,
                   wait_seconds=0 if admitted else 60, **extra)
        print(f'DISK {name}: C={free:.1f} GB {extra}; ' + ('PASS' if admitted else 'WAIT 60 s'), flush=True)
        # This small admission log is the only write permitted while waiting.
        log.parent.mkdir(parents=True, exist_ok=True)
        with _log_lock, log.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row)+'\n')
        if admitted:
            check_deadline(name)
            return row
        time.sleep(60)
