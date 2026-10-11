"""CL4 disk admission: preserve files and wait for at least 10 GiB on C:."""
import json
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
        row = dict(command=name, time=time.time(), free_gb=free, minimum_gb=10,
                   wait_seconds=0 if free >= 10 else 60)
        print(f'DISK {name}: {free:.1f} GB; ' + ('PASS' if free >= 10 else 'WAIT 60 s'), flush=True)
        # This small admission log is the only write permitted while waiting.
        log.parent.mkdir(parents=True, exist_ok=True)
        with _log_lock, log.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row)+'\n')
        if free >= 10:
            return row
        time.sleep(60)
