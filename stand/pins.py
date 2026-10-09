"""Regression pins: the semantic projection of one reviewed host run, compared at every named checkpoint.

    python stand/pins.py --experiment stand/scenarios/X.json --run-dir <run> --reviewed-by <who>   # writes X.pins.json
    python stand/pins.py --experiment stand/scenarios/X.json --check <run>                         # exit 1 on a difference

A pin proves the host still does what a reviewed run did on the pinned DLL/data (regression). It is not
original-client conformance: that needs --reference-dir with an independent-original-client provenance.
Pinned values are the DLL's own getters, never raw block hashes (the stock DLL has uninitialised bytes).
"""
import argparse
import datetime
import json
import os
import sys

if __package__:
    from . import snapdiff
else:
    import snapdiff

KIND = 'host-regression-pin'
PATHS = ('turn', 'active_player', 'players', 'map', 'diagnostics.rng.sync', 'diagnostics.economy',
         'diagnostics.work', 'diagnostics.combat.events', 'diagnostics.city_health')
JOURNALS = ('events.jsonl', 'combat.jsonl', 'city_damage.jsonl')


def path_for(experiment):
    base, ext = os.path.splitext(experiment)
    return base + '.pins.json'


def checkpoints_of(exp):
    return ['initial'] + [c['params']['name'] for c in exp['actions'] if c['type'] == 'checkpoint'] + ['final']


def read_journal(path):
    with open(path, encoding='utf-8') as f:
        lines = f.readlines()
    if any(not line.endswith('\n') for line in lines):
        raise ValueError(f'{path}: truncated entry')
    return [json.loads(line) for line in lines]


def make(run_dir, exp, reviewed_by):
    manifest = snapdiff.load(os.path.join(run_dir, 'manifest.json'))
    checkpoints = {}
    for name in checkpoints_of(exp):
        snap = snapdiff.load(os.path.join(run_dir, f'snap_{name}.json'))
        values = {p: snapdiff.get_path(snap, p) for p in PATHS}
        absent = [p for p, v in values.items() if v is snapdiff.MISSING or v is None]
        if absent:
            raise ValueError(f'snap_{name}.json: cannot pin unobserved {absent}')
        checkpoints[name] = values
    journals = {j: read_journal(os.path.join(run_dir, j)) for j in JOURNALS if os.path.isfile(os.path.join(run_dir, j))}
    provenance = dict(kind=KIND, experiment=exp['name'], reviewed_by=reviewed_by,
                      generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
                      run_dir=os.path.abspath(run_dir), git=manifest['git'], host_sha256=manifest['host']['sha256'],
                      dll_sha256=manifest['inputs']['dll']['sha256'], db_sha256=manifest['inputs']['db']['source']['sha256'],
                      fixture_sha256=exp['fixture']['sha256'])
    if 'mods_sha256' in exp['environment']:
        provenance['mods_sha256'] = manifest['inputs']['mods']['source']['sha256']
    return dict(provenance=provenance, paths=list(PATHS), checkpoints=checkpoints, journals=journals)


def read(experiment):
    """None when the scenario has no pins; ValueError when it has invalid ones."""
    path = path_for(experiment)
    if not os.path.isfile(path):
        return None
    pins = snapdiff.load(path)
    if (not isinstance(pins, dict) or set(pins) != {'provenance', 'paths', 'checkpoints', 'journals'}
            or not isinstance(pins['provenance'], dict) or pins['provenance'].get('kind') != KIND
            or pins['paths'] != list(PATHS) or not isinstance(pins['checkpoints'], dict) or not pins['checkpoints']
            or not isinstance(pins['journals'], dict)):
        raise ValueError(f'{path}: not a {KIND} file')
    return pins


def check(run_dir, exp, pins):
    """Problems (first difference per checkpoint/journal); empty means the run matches the pinned run."""
    problems = []
    for key in ('dll_sha256', 'db_sha256', 'fixture_sha256', *(
            ['mods_sha256'] if 'mods_sha256' in exp['environment'] or 'mods_sha256' in pins['provenance'] else [])):
        pinned, declared = pins['provenance'].get(key), (exp['environment'] if key != 'fixture_sha256' else exp['fixture']).get(key.replace('fixture_', ''))
        if pinned != declared:
            problems.append(f'pins {key} {pinned} differs from experiment {declared}')
    if set(pins['checkpoints']) != set(checkpoints_of(exp)):
        problems.append('pinned checkpoints differ from the experiment checkpoints')
        return problems
    for name in checkpoints_of(exp):
        expected = pins['checkpoints'][name]
        try:
            snap = snapdiff.load(os.path.join(run_dir, f'snap_{name}.json'))
        except (OSError, ValueError) as e:
            problems.append(f'snap_{name}.json: {e}')
            continue
        for path, value in expected.items():
            d = snapdiff.first_diff(snapdiff.get_path(snap, path), value, path)
            if d:
                problems.append(f'snap_{name}.json: {snapdiff.describe(d)}')
                break
    present = {j for j in JOURNALS if os.path.isfile(os.path.join(run_dir, j))}
    if present != set(pins['journals']):
        problems.append(f'journals present {sorted(present)} differ from pinned {sorted(pins["journals"])}')
    for name in sorted(present & set(pins['journals'])):
        try:
            d = snapdiff.first_diff(read_journal(os.path.join(run_dir, name)), pins['journals'][name], name)
        except (OSError, ValueError) as e:
            d = (name, str(e), 'pinned journal')
        if d:
            problems.append(snapdiff.describe(d))
    return problems


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--experiment', required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--run-dir', help='reviewed run to pin; writes <experiment>.pins.json')
    mode.add_argument('--check', help='run directory to compare against the existing pins')
    p.add_argument('--reviewed-by', default=os.environ.get('USERNAME', 'unknown'))
    a = p.parse_args(argv)
    if __package__:
        from . import run
    else:
        import run
    exp = run.read_experiment(a.experiment)
    if a.run_dir:
        pins = make(a.run_dir, exp, a.reviewed_by)
        with open(path_for(a.experiment), 'w', encoding='utf-8') as f:
            json.dump(pins, f, indent=1, sort_keys=True)
            f.write('\n')
        print(f'pinned {len(pins["checkpoints"])} checkpoints, {len(pins["journals"])} journals -> {path_for(a.experiment)}')
        return 0
    pins = read(a.experiment)
    if pins is None:
        print(f'no pins for {a.experiment}')
        return 2
    problems = check(a.check, exp, pins)
    for problem in problems:
        print('PIN DIFF ' + problem)
    print('pins match' if not problems else f'{len(problems)} pin differences')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
