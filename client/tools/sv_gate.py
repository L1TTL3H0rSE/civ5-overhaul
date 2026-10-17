"""C6b recovery disk gate; preserve artifacts and wait without deleting anything."""
import json
import msvcrt
import os
from pathlib import Path
import subprocess
import time

LOG = Path(__file__).resolve().parents[1] / 'out/disk-gates.jsonl'
C4R = Path(__file__).resolve().parents[2].name == 'civ5-c4r'
C4T = Path(__file__).resolve().parents[2].name == 'civ5-c4t'
C5F = Path(__file__).resolve().parents[2].name == 'civ5-c5f' or os.environ.get('CIV5_C5F') == '1'
C7D = Path(__file__).resolve().parents[2].name == 'civ5-c7d' or os.environ.get('CIV5_C7D') == '1'
C5G = Path(__file__).resolve().parents[2].name == 'civ5-c5g' or os.environ.get('CIV5_C5G') == '1'
C5H = Path(__file__).resolve().parents[2].name == 'civ5-c5h' or os.environ.get('CIV5_C5H') == '1'
if C5H:
    # C7d phase gates inside the client; the frozen CL12 gamecore still needs 6144 MiB at load start.
    os.environ['CIV5_C5H'] = os.environ['CIV5_C7D'] = '1'
    os.environ.pop('CIV5_C5G', None)
    os.environ.pop('CIV5_C5F', None)
    C5G = C5F = False
    C7D = True
    os.environ['CIV5_CLIENT_RUNS_ROOT'] = 'E:/civ5-c5h-20261017/runs'
    os.environ['CIV5_C4T_SINGLE_CORE'] = '1'
if C5G:
    os.environ['CIV5_C5G'] = '1'
    os.environ.pop('CIV5_C7D', None)
    os.environ.pop('CIV5_C5F', None)
    C7D = C5F = False
    os.environ['CIV5_CLIENT_RUNS_ROOT'] = 'E:/civ5-c5g-20261017/runs'
    os.environ['CIV5_C4T_SINGLE_CORE'] = '1'
if C7D and not C5H:
    os.environ['CIV5_C7D'] = '1'
    os.environ.setdefault('CIV5_CLIENT_RUNS_ROOT', 'E:/civ5-c7d-20261016/runs')
    os.environ['CIV5_C4T_SINGLE_CORE'] = '1'
if C5F:
    os.environ['CIV5_C5F'] = '1'
    os.environ.setdefault('CIV5_CLIENT_RUNS_ROOT', 'E:/civ5-c5f-20261016/runs')
    os.environ['CIV5_C4T_SINGLE_CORE'] = '1'
if C4T:
    os.environ.setdefault('CIV5_CLIENT_RUNS_ROOT', 'E:/civ5-c4t-20261016/runs')
    os.environ['CIV5_C4T_SINGLE_CORE'] = '1'
if C4R:
    os.environ.setdefault('CIV5_CLIENT_RUNS_ROOT', 'E:/civ5-c4r-20261016/runs')
C4P = C5H or C5G or C7D or C5F or C4T or C4R or Path(__file__).resolve().parents[2].name == 'civ5-c4p' or os.environ.get('CIV5_CLIENT_DISK_POLICY') == 'C4p-E'
if C4P:
    # Inherited by the native gate, compiler and shader compiler subprocesses.
    os.environ['CIV5_CLIENT_DISK_POLICY'] = 'C4p-E'
    temp = LOG.parent / 'c4p-temp'
    assert temp.resolve().drive.upper() == 'E:', 'C4p outputs require the owner E: junction'
    temp.mkdir(exist_ok=True)
    os.environ['TEMP'] = os.environ['TMP'] = str(temp.resolve())
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'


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
    if command == 'core' and os.environ.get('CIV5_C4T_SINGLE_CORE') == '1':
        while True:
            active = subprocess.run(['powershell', '-NoProfile', '-Command',
                'Get-Process client,civ5host64 -ErrorAction SilentlyContinue | Select-Object Id,Path | ConvertTo-Json -Compress'],
                capture_output=True, text=True)
            assert not active.stderr.strip(), 'native process gate query failed: ' + active.stderr
            rows = json.loads(active.stdout) if active.stdout.strip() else []
            rows = rows if isinstance(rows, list) else [rows]
            if C5H:  # one native core process of ours; other tasks' processes (CL13) are not ours to serialize
                rows = [r for r in rows if str(r.get('Path') or '').lower().startswith(r'e:\civ5-c5h-20261017')]
            if not rows:
                break
            with (LOG.parent / 'native-process-waits.jsonl').open('a', encoding='utf-8') as log:
                log.write(json.dumps(dict(time=time.time(), wait_seconds=60, active=active.stdout.strip())) + '\n')
            print('NATIVE CORE WAIT 60 s: ' + active.stdout.strip(), flush=True)
            time.sleep(60)
    if command == 'core' and (C7D or C5G):
        minimum = 6144 if C5G or C5H else 4096
        while True:
            probe = subprocess.run(['powershell', '-NoProfile', '-Command',
                '(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | % { ($_.CommitLimit - $_.CommittedBytes)/1MB })'],
                capture_output=True, text=True, check=True)
            free = float(probe.stdout.strip().replace(',', '.'))
            assert free > 0, 'invalid free commit result'
            wait = 0 if free >= minimum else 60
            with (LOG.parent / 'memory-gates.jsonl').open('a', encoding='utf-8') as log:
                log.write(json.dumps(dict(command='native process start', time=time.time(),
                    free_commit_mb=free, minimum_mb=minimum, wait_seconds=wait)) + '\n')
            print(f'MEMORY core start: {free:.0f} MB free commit; ' + ('WAIT 60 s' if wait else 'PASS'), flush=True)
            if not wait:
                break
            time.sleep(wait)
    drive, minimum_c, minimum_output = ('E', 30, 100) if C4P else ('D', 10, 60)
    while True:
        result = subprocess.run(['powershell', '-NoProfile', '-Command',
            '(Get-PSDrive C).Free/1GB; (Get-PSDrive ' + drive + ').Free/1GB'],
            capture_output=True, text=True, check=True)
        free, free_d = (float(v.replace(',', '.')) for v in result.stdout.split())
        assert free >= 0 and free_d >= 0, 'invalid free-space result'
        wait = 0 if free >= minimum_c and free_d >= minimum_output else 60
        row = dict(command=command, time=time.time(), free_c_gb=free, wait_seconds=wait)
        row['free_' + drive.lower() + '_gb'] = free_d
        record(row)
        print(f'DISK {command}: C {free:.1f}, {drive} {free_d:.1f} GB; ' + ('WAIT 60 s' if wait else 'PASS'), flush=True)
        if not wait:
            return
        time.sleep(wait)
