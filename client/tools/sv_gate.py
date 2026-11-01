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
C5X = Path(__file__).resolve().parents[2].name == 'civ5-c5x' or os.environ.get('CIV5_C5X') == '1'
C5W = C5X or Path(__file__).resolve().parents[2].name == 'civ5-c5w' or os.environ.get('CIV5_C5W') == '1'
C5V = C5W or Path(__file__).resolve().parents[2].name == 'civ5-c5v' or os.environ.get('CIV5_C5V') == '1'
C5U = C5V or Path(__file__).resolve().parents[2].name == 'civ5-c5u' or os.environ.get('CIV5_C5U') == '1'
C5T = C5U or Path(__file__).resolve().parents[2].name == 'civ5-c5t' or os.environ.get('CIV5_C5T') == '1'
C5S = C5T or Path(__file__).resolve().parents[2].name == 'civ5-c5s' or os.environ.get('CIV5_C5S') == '1'
C5R = C5S or Path(__file__).resolve().parents[2].name == 'civ5-c5r' or os.environ.get('CIV5_C5R') == '1'
C5Q = C5R or Path(__file__).resolve().parents[2].name == 'civ5-c5q' or os.environ.get('CIV5_C5Q') == '1'
C5O = C5Q or Path(__file__).resolve().parents[2].name == 'civ5-c5o' or os.environ.get('CIV5_C5O') == '1'
C5N = C5O or Path(__file__).resolve().parents[2].name == 'civ5-c5n' or os.environ.get('CIV5_C5N') == '1'
C5M = C5N or Path(__file__).resolve().parents[2].name == 'civ5-c5m' or os.environ.get('CIV5_C5M') == '1'
C5L = C5M or Path(__file__).resolve().parents[2].name == 'civ5-c5l' or os.environ.get('CIV5_C5L') == '1'
C5K = C5L or Path(__file__).resolve().parents[2].name == 'civ5-c5k' or os.environ.get('CIV5_C5K') == '1'
C5J = C5K or Path(__file__).resolve().parents[2].name == 'civ5-c5j' or os.environ.get('CIV5_C5J') == '1'
C5I = C5J or Path(__file__).resolve().parents[2].name == 'civ5-c5i' or os.environ.get('CIV5_C5I') == '1'
C5H = C5I or Path(__file__).resolve().parents[2].name == 'civ5-c5h' or os.environ.get('CIV5_C5H') == '1'
STORAGE_ROOT = 'E:/civ5-c5x-20261021' if C5X else 'E:/civ5-c5w-20261020' if C5W else 'E:/civ5-c5v-20261020' if C5V else 'E:/civ5-c5u-20261020' if C5U else 'E:/civ5-c5t-20261020' if C5T else 'E:/civ5-c5s-20261020' if C5S else 'E:/civ5-c5r-20261019' if C5R else 'E:/civ5-c5q-20261019' if C5Q else 'E:/civ5-c5o-20261019' if C5O else 'E:/civ5-c5n-20261018' if C5N else 'E:/civ5-c5m-20261018' if C5M else 'E:/civ5-c5l-20261018' if C5L else 'E:/civ5-c5k-20261018' if C5K else 'E:/civ5-c5j-20261018' if C5J else 'E:/civ5-c5i-20261017' if C5I else 'E:/civ5-c5h-20261017'
PLAY = os.environ.get('CIV5_PLAY_ROOT')  # C5y play.py: one owner data root on E:, any checkout
if PLAY:
    STORAGE_ROOT = PLAY.replace(chr(92), '/')
    C7D = True
    os.environ['CIV5_CLIENT_RUNS_ROOT'] = STORAGE_ROOT + '/runs'
if C5X:
    os.environ['CIV5_C5X'] = '1'
if C5W:
    os.environ['CIV5_C5W'] = '1'
elif C5V:
    os.environ['CIV5_C5V'] = '1'
elif C5U:
    os.environ['CIV5_C5U'] = '1'
if C5T:
    os.environ['CIV5_C5T'] = '1'
if C5S:
    os.environ['CIV5_C5S'] = '1'
if C5R:
    os.environ['CIV5_C5R'] = '1'
if C5Q:
    os.environ['CIV5_C5Q'] = '1'
if C5O:
    os.environ['CIV5_C5O'] = '1'
if C5N:
    os.environ['CIV5_C5N'] = '1'
if C5M:
    os.environ['CIV5_C5M'] = '1'
if C5L:
    os.environ['CIV5_C5L'] = '1'
if C5K:
    os.environ['CIV5_C5K'] = '1'
if C5J:
    os.environ['CIV5_C5J'] = '1'
if C5I:
    os.environ['CIV5_C5I'] = '1'
if C5H:
    # C7d phase gates inside the client; the frozen CL12 gamecore still needs 6144 MiB at load start.
    os.environ['CIV5_C5H'] = os.environ['CIV5_C7D'] = '1'
    os.environ.pop('CIV5_C5G', None)
    os.environ.pop('CIV5_C5F', None)
    C5G = C5F = False
    C7D = True
    os.environ['CIV5_CLIENT_RUNS_ROOT'] = STORAGE_ROOT + '/runs'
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
    os.environ['CIV5_CLIENT_DISK_POLICY'] = 'C4p-D' if PLAY and Path(PLAY).drive.upper() == 'D:' else 'C4p-E'
    temp = LOG.parent / 'c4p-temp'
    assert temp.resolve().drive.upper() in (('D:', 'E:') if PLAY else ('E:',)), 'C4p outputs require the qualified storage drive'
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


COMMIT = ("$m=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory; "
    "$z=(Get-CimInstance Win32_PageFileUsage | ? { $_.Name -like 'Z:*' }).AllocatedBaseSize; "
    "'{0} {1} {2}' -f (($m.CommitLimit-$m.CommittedBytes)/1MB), [int]$z, $m.AvailableMBytes")


def commit_gate(minimum):
    """Decision 118: free commit, or free commit plus the unexpanded Z: pagefile with >= 4096 MB physical available."""
    out = subprocess.run(['powershell', '-NoProfile', '-Command', COMMIT], capture_output=True, text=True, check=True).stdout
    free, z, physical = (float(v.replace(',', '.')) for v in out.split())
    assert free > 0 and physical > 0, 'invalid memory probe: ' + out
    expandable = free + max(0.0, 49152 - z) if z else free
    admitted = free >= minimum or (expandable >= minimum and physical >= 4096)
    return dict(free_commit_mb=free, expandable_commit_mb=expandable, z_pagefile_allocated_mb=z,
                available_physical_mb=physical, minimum_mb=minimum, wait_seconds=0 if admitted else 60)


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
                rows = [r for r in rows if str(r.get('Path') or '').lower().startswith(STORAGE_ROOT.lower().replace('/', chr(92)))]
            if not rows:
                break
            with (LOG.parent / 'native-process-waits.jsonl').open('a', encoding='utf-8') as log:
                log.write(json.dumps(dict(time=time.time(), wait_seconds=60, active=active.stdout.strip())) + '\n')
            print('NATIVE CORE WAIT 60 s: ' + active.stdout.strip(), flush=True)
            time.sleep(60)
    if command == 'core' and (C7D or C5G):
        minimum = 4096 if C5I or not (C5G or C5H) else 6144
        while True:
            gate = commit_gate(minimum)
            wait = gate['wait_seconds']
            with (LOG.parent / 'memory-gates.jsonl').open('a', encoding='utf-8') as log:
                log.write(json.dumps(dict(command='native process start', time=time.time(), **gate)) + '\n')
            print(f"MEMORY core start: {gate['free_commit_mb']:.0f} MB free commit, {gate['expandable_commit_mb']:.0f} with Z: "
                  f"expansion, {gate['available_physical_mb']:.0f} MB physical; " + ('WAIT 60 s' if wait else 'PASS'), flush=True)
            if not wait:
                break
            time.sleep(wait)
    drive, minimum_c, minimum_output = (('D' if PLAY and Path(PLAY).drive.upper() == 'D:' else 'E'), 30, 100) if C4P else ('D', 10, 60)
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
