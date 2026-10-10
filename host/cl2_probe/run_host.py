"""One read-only owner-save observation with private DBs, admission gate, no kill timeout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.memory_gate import wait
from stand.save_registry import registry


def info(path):
    path = Path(path)
    return dict(path=str(path.resolve()), bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True, type=Path)
    parser.add_argument('--save', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    host, save, out = args.host.resolve(), args.save.resolve(), args.out.resolve()
    work = ROOT/'host/work/cl2'
    if work not in save.parents or work not in out.parents:
        parser.error('save and output must be private host/work/cl2 paths')
    out.mkdir(parents=True, exist_ok=False)
    for name in ('modded.db', 'localization.db'):
        shutil.copy2(work/name, out/name)
    (out/'mods.json').write_text(json.dumps(registry(save), indent=2)+'\n')
    command = [str(host), '--mode', 'load', '--out', str(out), '--game', str(host.parent),
        '--dll', str(host.parent/'CvGameCore_Expansion2.dll'), '--db', str(out/'modded.db'),
        '--text', str(out/'localization.db'), '--save', str(save), '--turns', '0', '--command', 'none',
        '--diagnostics', 'full', '--observe-players', '0', '--observation-version', '2', '--mods', str(out/'mods.json')]
    env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0',
               CIV5_CL2_HUD_SCRIPT=str(ROOT/'host/cl2_probe/hud.lua'))
    record = dict(command=command, input_before=info(save), binaries=[info(p) for p in [host, *host.parent.glob('*.dll')]],
                  db_before=[info(out/name) for name in ('modded.db', 'localization.db')])
    wait('host-load-'+str(save.name), work/'memory-gates.jsonl')
    started = time.perf_counter()
    with (out/'host.log').open('wb') as log:
        child = subprocess.Popen(command, env=env, cwd=out, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        record['pid'] = child.pid
        record['exit'] = child.wait()
    record.update(wall_seconds=time.perf_counter()-started, input_after=info(save))
    if (out/'result.json').exists():
        record['result'] = json.loads((out/'result.json').read_text())
    record['status'] = 'PASS' if record['exit'] == 0 and record.get('result', {}).get('status') == 'pass' and record['input_before'] == record['input_after'] else 'FAIL'
    (out/'cl2-run.json').write_text(json.dumps(record, indent=2)+'\n')
    print(record['status'], record['exit'], record['wall_seconds'], flush=True)
    return 0 if record['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
