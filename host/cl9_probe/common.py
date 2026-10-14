"""CL9 private paths and admission; no inherited D: run junctions."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl3_probe import run as cl3
from host import memory_gate

WORK = ROOT/'host/work/cl9'
BUNDLE = ROOT/'host/out/cl9'
BASE = Path('D:/civ5-cl8-20261012')


def configure():
    assert ROOT == Path('C:/Dev/_Personal/_Mods/civ5-cl9')
    for key in ('CIV5_CL8_ROOT', 'CIV5_CL7_ROOT', 'CIV5_CL6_ROOT'):
        os.environ.pop(key, None)
    os.environ.update(cl3.ENVIRONMENT, CIV5_CL9_ROOT=str(ROOT),
        CIV5_CL4_DISK_GATE_LOG=str(WORK/'disk-gates.jsonl'))


def gate(name, minimum=6144):
    configure()
    memory_gate.wait(name, WORK/'memory-gates.jsonl', minimum)
