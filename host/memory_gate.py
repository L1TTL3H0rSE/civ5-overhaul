"""Admission gate for CL2 compiler/linker and native load operations."""
import json
from pathlib import Path
import subprocess
import time


def wait(name, log):
    log = Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    while True:
        result = subprocess.run(['powershell', '-NoProfile', '-Command',
            '(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | % { ($_.CommitLimit - $_.CommittedBytes)/1MB })'],
            capture_output=True, text=True, check=True)
        free = float(result.stdout.strip().replace(',', '.'))
        row = dict(command=name, time=time.time(), free_commit_mb=free,
                   wait_seconds=0 if free >= 6144 else 60)
        with log.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row) + '\n')
        print(f'MEMORY {name}: {free:.1f} MB; ' + ('PASS' if free >= 6144 else 'WAIT 60 s'), flush=True)
        if free >= 6144:
            return row
        time.sleep(60)


if __name__ == '__main__':
    import sys
    wait(sys.argv[1], sys.argv[2])
