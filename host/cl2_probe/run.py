"""Run the two-cycle in-process probe; preserve inputs, logs, timings and binary identities."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl2_probe.run_host import info
from stand.save_registry import registry

SAVES = [('AutoSave_Post_0128 BC-0800.Civ5Save', '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff'),
         ('astra-cl0-20261010.Civ5Save', '020749c8b98913a56c646bc8bdae2745b22d425b9f9ae82f0245c36e040fa25e')]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, default=ROOT/'host/out/x64-43')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    work, bundle, out = ROOT/'host/work/cl2', args.bundle.resolve(), args.out.resolve()
    if work not in out.parents or out.exists():
        parser.error('output must be new and inside host/work/cl2')
    inputs = [info(work/name) for name, _ in SAVES]
    if [row['sha256'] for row in inputs] != [sha for _, sha in SAVES]:
        raise ValueError('owner save copy hashes differ from CL0/R11')
    mods = registry(work/SAVES[0][0])
    if mods != registry(work/SAVES[1][0]):
        raise ValueError('owner saves have different activated registries')
    registry_path = work/'probe-mods.json'
    registry_path.write_text(json.dumps(mods, indent=2)+'\n')
    inputs += [info(work/name) for name in ('modded.db', 'localization.db')]
    inputs += [info(registry_path), info(ROOT/'host/cl2_probe/hud.lua')]
    command = list(map(str, [bundle/'cl2_probe.exe', bundle, work/'modded.db', work/'localization.db',
        *[work/name for name, _ in SAVES], out, ROOT/'host/cl2_probe/hud.lua', ROOT/'host/memory_gate.py', registry_path]))
    env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0')
    report = dict(command=command, inputs_before=inputs, binaries=[info(p) for p in [bundle/'cl2_probe.exe', *bundle.glob('*.dll')]],
                  environment={key: env[key] for key in ('CIV5_R1_JOURNAL_SUMMARY', 'CIV5_R1_JOURNAL_PERSISTENT', 'CIV5_R7_PERF')})
    started = time.perf_counter()
    with out.with_suffix('.log').open('wb') as log:
        child = subprocess.Popen(command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        report['pid'] = child.pid
        report['exit'] = child.wait()
    report.update(wall_seconds=time.perf_counter()-started, inputs_after=[info(row['path']) for row in inputs])
    if (out/'probe.json').exists():
        report['probe'] = json.loads((out/'probe.json').read_text())
    report['unsupported'] = []
    for path in out.glob('cycle*/calls.jsonl'):
        with path.open() as stream:
            report['unsupported'] += [json.loads(line) for line in stream if '"event":"unsupported"' in line]
    report['status'] = 'PASS' if report['exit'] == 0 and report.get('probe', {}).get('status') == 'PASS' and inputs == report['inputs_after'] and not report['unsupported'] else 'FAIL'
    out.mkdir(exist_ok=True)
    (out/'run.json').write_text(json.dumps(report, indent=2)+'\n')
    print(report['status'], report['exit'], report['wall_seconds'], flush=True)
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
