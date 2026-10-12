"""Rebuild only changed host objects in the private CL8 x64 bundle."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host import memory_gate
from host.cl5_probe.build import validate_output
from host.cl2_probe.run_host import info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True)
    parser.add_argument('--jobs', type=int, choices=[2], required=True)
    parser.add_argument('commands', nargs='+', choices=['host', 'civ5core64', 'cl4_native', 'r1_closed_data',
        'civ5host64-link-final', 'civ5core64-link-final', 'CvGameCore_Expansion2-link-final'])
    args = parser.parse_args()
    work = ROOT/'host/work/cl8'
    bundle = (ROOT/'host/out/cl8').resolve()
    os.environ.update(CIV5_CL8_ROOT='D:/civ5-cl8-20261012', CIV5_CL4_DISK_GATE_LOG=str(work/'disk-gates.jsonl'))
    memory_gate.disk_wait('CL8 build writes', work/'disk-gates.jsonl')
    recipe = json.loads((bundle/'build.json').read_text())
    assert recipe['completed'] and recipe['major_civs'] == 43 and recipe['jobs'] == 2
    tc = ROOT.with_name('civ5')/'toolchain'
    env = dict(os.environ, INCLUDE=str(tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0/Include')+';'+str(tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7/include'), CIV5_VP_SRC=recipe['vp'])
    receipt = work/(args.name+'.json')
    assert not receipt.exists()
    report = dict(status='RUNNING', jobs=2, native_slots=1, recipe=info(bundle/'build.json'), commands=[])
    try:
        if any(name in args.commands for name in ('host', 'civ5core64')):
            subprocess.run([sys.executable, ROOT/'host/gen_stubs.py'], env=env, check=True)
        for name in args.commands:
            row = next(row for row in recipe['commands'] if row['name'] == name)
            validate_output(row, bundle)
            memory_gate.wait(name, work/'memory-gates.jsonl', 8192 if name.startswith('CvGameCore') else 6144)
            began = time.perf_counter()
            child = subprocess.run(row['argv'], cwd=work, env=env, capture_output=True)
            (work/(args.name+'-'+name+'.log')).write_bytes(child.stdout+child.stderr)
            report['commands'].append(dict(name=name, argv=row['argv'], exit=child.returncode, seconds=time.perf_counter()-began))
            if child.returncode:
                raise RuntimeError((child.stdout+child.stderr).decode('utf-8', 'replace')[-8000:])
        report['binaries'] = [info(bundle/name) for name in ('civ5host64.exe', 'civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll')]
        report['status'] = 'PASS'
    finally:
        if report['status'] == 'RUNNING': report['status'] = 'FAIL'
        receipt.write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
