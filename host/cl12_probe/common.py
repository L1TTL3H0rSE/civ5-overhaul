"""CL12 private paths and phase-specific admission; never clean or kill."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
STORAGE = Path('E:/civ5-cl12-20261017')
WORK = ROOT/'host/work/cl12'
BUNDLE = Path(os.environ.get('CIV5_CL12_BUNDLE',str(ROOT/'host/out/dev-cl12')))
BASE = Path('E:/civ5-cl10-20261016/host-out/cl10')
CL11 = Path('E:/civ5-bundles/cl11')
DEADLINE = 1792232598  # 2026-10-17 10:23:18 UTC, five hours from launch.
sys.path.insert(0, str(ROOT))
from host import memory_gate
from host.cl3_probe import run as cl3


def usage():
    total = 0
    seen = set()
    for directory, folders, files in os.walk(STORAGE):
        folders[:] = [n for n in folders if not (Path(directory)/n).is_junction()
                      and not (Path(directory)/n).is_symlink()]
        for name in files:
            path=Path(directory)/name
            if path.is_symlink():continue
            stat=path.stat();identity=(stat.st_dev,stat.st_ino)
            if identity not in seen:
                seen.add(identity);total+=stat.st_size
    return total


def configure():
    assert ROOT == Path('C:/Dev/_Personal/_Mods/civ5-cl12')
    assert STORAGE in WORK.resolve().parents and STORAGE in BUNDLE.resolve().parents
    deadline=min(DEADLINE,float(os.environ.get('CIV5_CL8_ADMISSION_DEADLINE',DEADLINE)))
    expired=os.environ.get('CIV5_CL8_ADMISSION_EXPIRED',str(WORK/'admission-expired.json'))
    os.environ.update(cl3.ENVIRONMENT, CIV5_CL12_ROOT=str(ROOT),
        CIV5_CL4_DISK_GATE_LOG=str(WORK/'disk-gates.jsonl'),
        CIV5_CL8_ADMISSION_DEADLINE=str(deadline),
        CIV5_CL8_ADMISSION_EXPIRED=expired,
        TEMP=str(STORAGE/'tmp'), TMP=str(STORAGE/'tmp'), PYTHONDONTWRITEBYTECODE='1')
    (STORAGE/'tmp').mkdir(exist_ok=True)


def disk_wait(name, log):
    assert Path(os.environ['CIV5_CL12_ROOT']).resolve() == ROOT
    log = Path(log)
    while True:
        memory_gate.check_deadline(name)
        sample = subprocess.run(['powershell', '-NoProfile', '-Command',
            '[pscustomobject]@{c=(Get-PSDrive C).Free/1GB;e=(Get-PSDrive E).Free/1GB}|ConvertTo-Json -Compress'],
            capture_output=True, text=True, check=True)
        free = json.loads(sample.stdout)
        used = usage()/1024**3
        admitted = free['c'] >= 30 and free['e'] >= 100 and used < 40
        row = dict(command=name, time=time.time(), c_free_gb=free['c'], e_free_gb=free['e'],
                   task_used_gb=used, c_minimum_gb=30, e_minimum_gb=100, task_limit_gb=40,
                   wait_seconds=0 if admitted else 60)
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row)+'\n')
        print(f'DISK {name}: C={free["c"]:.2f} E={free["e"]:.2f} task={used:.2f} GiB; '
              + ('PASS' if admitted else 'WAIT 60 s'), flush=True)
        if admitted:
            return row
        time.sleep(60)


def gate(name, minimum=4096):
    configure()
    return memory_gate.wait(name, WORK/'memory-gates.jsonl', minimum)


def copy(source, target, receipts):
    before = cl3.info(source)
    assert not target.exists(), target
    if before['bytes'] >= 1024*1024:
        disk_wait('copy '+target.name, WORK/'disk-gates.jsonl')
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    after, actual = cl3.info(source), cl3.info(target)
    assert before == after and before['sha256'] == actual['sha256']
    receipts.append(dict(source_before=before, source_after=after, copy=actual))


def loaded_gamecore():
    """Borrow the core-owned module; never retain an extra DLL loader reference."""
    import ctypes as c
    kernel=c.WinDLL('kernel32',use_last_error=True)
    kernel.GetModuleHandleW.argtypes=[c.c_wchar_p];kernel.GetModuleHandleW.restype=c.c_void_p
    kernel.GetModuleFileNameW.argtypes=[c.c_void_p,c.c_wchar_p,c.c_uint32]
    module=kernel.GetModuleHandleW('CvGameCore_Expansion2.dll');assert module
    path=c.create_unicode_buffer(32768);assert kernel.GetModuleFileNameW(module,path,len(path))
    assert Path(path.value).resolve()==(BUNDLE/'CvGameCore_Expansion2.dll').resolve()
    return c.CDLL('CvGameCore_Expansion2.dll',handle=module)
