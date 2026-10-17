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


PAGEFILE_MAXIMUM_MB = 49152  # Z:\pagefile.sys system-managed maximum (decision 118).


def sample():
    """Free commit, Z: pagefile expansion room and available physical memory, in MB."""
    script = ('$m=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory;'
              '$z=Get-CimInstance Win32_PageFileUsage | ? { $_.Name -like "Z:*" };'
              '"{0} {1} {2}" -f (($m.CommitLimit-$m.CommittedBytes)/1MB),'
              '($(if($z){$z.AllocatedBaseSize}else{' + str(PAGEFILE_MAXIMUM_MB) + '})),$m.AvailableMBytes')
    out = subprocess.run(['powershell', '-NoProfile', '-Command', script],
                         capture_output=True, text=True, check=True).stdout.split()
    free, allocated, available = (float(v.replace(',', '.')) for v in out)
    return free, max(0.0, PAGEFILE_MAXIMUM_MB - allocated), available


def wait(name, log, minimum_mb=6144):
    log = Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    requested_minimum = minimum_mb
    if os.environ.get('CIV5_CL12_ROOT'):
        # Decision 113 phases for retained runners; other profiles keep their gates.
        starts = ('cl3-load-caller-dlls', 'cl3-standalone-host-load',
                  'cl4-standalone-native-reference-load', 'r12-standalone-v2-load',
                  'r12-v2-host-load', 'cl6-selection-fixture-library')
        if name in starts or name.startswith('cl3-regression-'):
            minimum_mb = 4096
        elif name.startswith(('cl3-open-', 'cl3-load-')):
            # The frozen CL12 core retains 6144 guards in both open and load_save;
            # CL13 cores apply decision 113 (4096) inside the engine itself.
            minimum_mb = 4096 if os.environ.get('CIV5_CL13_ROOT') else 6144
    # CL12 can yield the single native slot before loading any caller DLL.
    # A running engine is never suspended or terminated by this admission pause.
    if os.environ.get('CIV5_CL12_ROOT') and name == 'cl3-load-caller-dlls' and not os.environ.get('CIV5_CL12_SLOT_OWNER'):
        work=Path(os.environ['CIV5_CL12_ROOT'])/'host/work/cl12'
        pause=work/'native-slot-pause.json'
        while pause.is_file():
            check_deadline(name)
            row=dict(command=name,pid=os.getpid(),time=time.time(),wait_seconds=60,
                reason='Yield native slot before caller DLL load',pause=str(pause))
            (work/'native-slot-paused.json').write_text(json.dumps(row)+'\n',encoding='utf-8')
            with (work/'native-slot-pauses.jsonl').open('a',encoding='utf-8') as stream:
                stream.write(json.dumps(row)+'\n')
            print('CL12 native slot yielded before caller DLL load; WAIT 60 s',flush=True)
            time.sleep(60)
    while True:
        check_deadline(name)
        if os.environ.get('CIV5_CL4_DISK_GATE_LOG'):
            # Recheck disk after every memory wait, including unchanged CL2/CL3 callers.
            try:
                from . import disk_gate
            except ImportError:
                import disk_gate
            disk_gate.wait(name, os.environ['CIV5_CL4_DISK_GATE_LOG'])
        free, room, available = sample()
        # Decision 118: the system-expandable Z: pagefile counts while physical memory remains.
        admitted = free >= minimum_mb or (free + room >= minimum_mb and available >= 4096)
        if name.startswith(('cl3-open-', 'cl3-load-')) and os.environ.get('CIV5_CL13_ROOT'):
            # The engine's own open/load check (kept) counts raw free commit only.
            admitted = free >= minimum_mb
        row = dict(command=name, time=time.time(), free_commit_mb=free, expansion_room_mb=room,
                   available_physical_mb=available, minimum_mb=minimum_mb,
                   wait_seconds=0 if admitted else 60)
        if requested_minimum != minimum_mb:
            row['historical_requested_minimum_mb'] = requested_minimum
        with _log_lock, log.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row) + '\n')
        print(f'MEMORY {name}: free {free:.1f} MB, expansion room {room:.1f} MB, available {available:.1f} MB; '
              + ('PASS' if admitted else 'WAIT 60 s'), flush=True)
        if admitted:
            check_deadline(name)
            return row
        time.sleep(60)


if __name__ == '__main__':
    import sys
    wait(sys.argv[1], sys.argv[2])
