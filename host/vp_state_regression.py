"""V1 regression driver; existing scenarios/pin values are never rewritten.

python -m host.vp_state_regression before|after --dll PATH
For the unmodified unittest entry point, sitecustomize may call install_guard().
"""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import subprocess
import time

from stand.test_stand import run, pins, snapdiff
from stand.bench.run_episode import x86_slot

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT.with_name('civ5')
WORK = ROOT / 'host/work/v1'
STOCK = ('tiny_map_move_turn', 'tiny_map_city_five_turns', 'tiny_map_policy_completion')


def install_guard():
    """Check tasklist immediately before every Python-launched host/Rust process."""
    original = subprocess.Popen.__init__
    if getattr(original, '_v1_guard', False):
        return
    WORK.mkdir(parents=True, exist_ok=True)

    def guarded(self, args, *pos, **kw):
        name = Path(args[0]).name.lower() if isinstance(args, (list, tuple)) else ''
        if name not in ('civ5host.exe', 'civ5-runtime.exe'):
            return original(self, args, *pos, **kw)
        with x86_slot(WORK / 'process-gate.jsonl'):
            # B1's helper names two game executables; V1 requires the whole prefix.
            while True:
                listing = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'],
                                         capture_output=True, text=True, check=True, timeout=15)
                rows = list(csv.reader(io.StringIO(listing.stdout)))
                if not any(len(r) > 1 and r[1].isdigit() for r in rows):
                    raise RuntimeError('tasklist returned no process inventory')
                blockers = [r[:2] for r in rows if r and (
                    r[0].lower().startswith('civilizationv') or
                    r[0].lower() in ('civ5host.exe', 'civ5-runtime.exe'))]
                with (WORK / 'launch-gate.jsonl').open('a', encoding='utf-8') as out:
                    out.write(json.dumps(dict(utc=time.time(), command=args, blockers=blockers)) + '\n')
                if not blockers:
                    return original(self, args, *pos, **kw)
                print('V1 waiting for x86 slot:', blockers, flush=True)
                time.sleep(5)
    guarded._v1_guard = True
    subprocess.Popen.__init__ = guarded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('before', 'after'))
    parser.add_argument('--dll', required=True, type=Path)
    args = parser.parse_args()
    install_guard()
    out = WORK / args.phase
    out.mkdir(parents=True, exist_ok=False)
    scenarios = sorted((ROOT / 'stand/scenarios').glob('*.json'))
    results = []
    for path in scenarios:
        if path.name.endswith('.pins.json') or args.phase == 'before' and path.stem not in STOCK:
            continue
        exp = run.read_experiment(path)
        original_pins = pins.read(path)
        assert original_pins is not None
        fixture = (path.parent / exp['fixture']['path']).resolve()
        if exp['mode'] == 'load':
            fixture = MAIN / 'stand/runs/20261007-162151-load-1/AutoSave_Initial_0000 BC-4000.Civ5Save'
        active = path
        if args.phase == 'after':
            # Explicit experimental provenance only; expected semantic values stay byte-for-byte equal.
            exp['fixture']['path'] = str(fixture)
            exp['environment']['dll_sha256'] = run.sha256(args.dll)
            active = out / path.name
            active.write_text(json.dumps(exp, indent=2) + '\n', encoding='utf-8')
            experimental_pins = json.loads(json.dumps(original_pins))
            experimental_pins['provenance']['dll_sha256'] = exp['environment']['dll_sha256']
            assert experimental_pins['checkpoints'] == original_pins['checkpoints']
            assert experimental_pins['journals'] == original_pins['journals']
            Path(pins.path_for(active)).write_text(json.dumps(experimental_pins, indent=2) + '\n', encoding='utf-8')
        command = ['--experiment', str(active), '--dll', str(args.dll),
                   '--host', os.environ.get('CIV5_SESSION_HOST', str(MAIN / 'host/out/civ5host.exe')),
                   '--db-source', str(MAIN / 'host/work/modded.db'),
                   '--text-source', str(MAIN / 'host/work/localization.db'),
                   '--runs-dir', str(ROOT / 'stand/runs/v1' / args.phase), '--timeout', '300']
        command += ['--save' if exp['mode'] == 'load' else '--map', str(fixture)]
        if exp['conformance']['required']:
            command += ['--reference-dir', str(MAIN / 'stand/runs/p15-reference-bundle')]
        code, records = run.main(command)
        results.append(dict(scenario=path.stem, command=command, exit_code=code,
                            original_experiment_sha256=run.sha256(path),
                            original_pins_sha256=run.sha256(Path(pins.path_for(path))),
                            records=records))
        (out / 'results.json').write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
        print('V1 RESULT', path.stem, code, flush=True)
    return int(any(r['exit_code'] for r in results))


if __name__ == '__main__':
    raise SystemExit(main())
