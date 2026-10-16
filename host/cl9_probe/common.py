"""CL9 private paths and admission; all run outputs resolve onto E:."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl3_probe import run as cl3
from host import memory_gate

WORK = ROOT/'host/work/cl9'
BUNDLE = (ROOT/'host/out/cl9').resolve()
BASE = Path('D:/civ5-cl8-20261012')


def configure():
    assert ROOT == Path('C:/Dev/_Personal/_Mods/civ5-cl9')
    assert BUNDLE.drive.lower() == 'e:' and WORK.resolve().drive.lower() == 'e:', 'CL9 outputs require E: junctions'
    for key in ('CIV5_CL8_ROOT', 'CIV5_CL7_ROOT', 'CIV5_CL6_ROOT'):
        os.environ.pop(key, None)
    os.environ.update(cl3.ENVIRONMENT, CIV5_CL9_ROOT=str(ROOT),
        CIV5_CL4_DISK_GATE_LOG=str(WORK/'disk-gates.jsonl'))
    temporary = Path('E:/civ5-cl9-20261016/tmp')
    temporary.mkdir(parents=True, exist_ok=True)
    os.environ.update(TEMP=str(temporary), TMP=str(temporary), PYTHONDONTWRITEBYTECODE='1')
    # Relaunch admission is explicit; never reuse a deadline embedded in source.
    # Expiry refuses a new native step and never terminates a running process.
    if 'CIV5_CL8_ADMISSION_DEADLINE' not in os.environ:
        admission = cl3.read(WORK/'admission.json')
        os.environ['CIV5_CL8_ADMISSION_DEADLINE'] = str(admission['deadline_epoch'])
    os.environ.setdefault('CIV5_CL8_ADMISSION_EXPIRED',str(WORK/'admission-expired.json'))


def gate(name, minimum=6144):
    configure()
    memory_gate.wait(name, WORK/'memory-gates.jsonl', minimum)
