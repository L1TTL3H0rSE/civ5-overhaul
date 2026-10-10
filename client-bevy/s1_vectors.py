"""S1 computational runner: only stimuli reach the executable; all oracles stay here."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SPEC = ROOT / 'client/spec/3d'
OUT = HERE / 'out/s1'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def compare(actual, expected, path='', tolerance=0, errors=None, numeric=None):
    errors = [] if errors is None else errors
    numeric = [] if numeric is None else numeric
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            errors.append(f'{path}: missing object')
            return errors, numeric
        tolerance = expected.get('absolute_tolerance', tolerance)
        for key, value in expected.items():
            if key.endswith('tolerance'):
                continue
            tol = tolerance
            if 'channel_absolute_tolerance' in expected:
                tol = expected['matrix_absolute_tolerance'] if key == 'world_matrices' else (
                    expected['skinned_position_absolute_tolerance'] if key.startswith('vertex') else expected['channel_absolute_tolerance'])
            if key not in actual:
                errors.append(f'{path}.{key}: absent')
            else:
                compare(actual[key], value, path + '.' + key, tol, errors, numeric)
    elif isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            errors.append(f'{path}: array length/type')
        else:
            for i, value in enumerate(expected):
                compare(actual[i], value, f'{path}[{i}]', tolerance, errors, numeric)
    elif isinstance(expected, float):
        if type(actual) not in (int, float) or not math.isfinite(actual):
            errors.append(f'{path}: nonnumeric/nonfinite')
        else:
            delta = abs(actual - expected)
            numeric.append(delta)
            if delta > tolerance:
                errors.append(f'{path}: {actual} != {expected} (delta {delta}, tolerance {tolerance})')
    elif type(actual) is not type(expected) or actual != expected:
        errors.append(f'{path}: {actual!r} != {expected!r}')
    return errors, numeric


def pin():
    data = dict(profile='S1-3D-v1', s1a_commit=subprocess.check_output(['git', 'rev-parse', 'c6afea2'], text=True).strip(),
                launch_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                specifications={str(p.relative_to(ROOT)): hashlib.sha256(p.read_text(encoding='utf-8').replace('\r\n', '\n').encode()).hexdigest()
                                for p in sorted(SPEC.rglob('*')) if p.is_file()},
                bv1_lock_sha256=sha(HERE/'Cargo.lock'), assets=json.loads((SPEC/'assets.json').read_text()))
    save(HERE/'s1-profile.json', data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pin', action='store_true')
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--exe', type=Path, default=HERE/'target/release/civ5-s1.exe')
    parser.add_argument('--install', default="Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V")
    parser.add_argument('--label', default='vectors')
    args = parser.parse_args()
    if args.pin:
        pin()
        return 0
    if args.self_test:
        assert not compare({'x': [1., 2]}, {'x': [1.0001, 2], 'absolute_tolerance': .001})[0]
        assert compare({'x': 1.1}, {'x': 1.0, 'absolute_tolerance': .001})[0]
        assert compare({'x': float('nan')}, {'x': 1.0})[0]
        assert compare({'x': 1.0}, {'x': 1})[0]
        assert compare({}, {'x': None})[0]
        print('PASS S1 comparator self-checks')
        return 0
    profile = json.loads((HERE/'s1-profile.json').read_text(encoding='utf-8'))
    for name, digest in profile['specifications'].items():
        canonical = (ROOT/name).read_text(encoding='utf-8').replace('\r\n', '\n').encode()
        if hashlib.sha256(canonical).hexdigest() != digest:
            raise ValueError('frozen S1 specification changed: '+name)
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    summary = dict(revision=revision, binary_sha256=sha(args.exe), families={}, vectors=[])
    for path in sorted((SPEC/'contract-vectors').glob('S1-*.json')):
        doc = json.loads(path.read_text(encoding='utf-8'))
        stimulus = dict(family=doc['family'], vectors=[dict(id=v['id'], input=v['input']) for v in doc['vectors']])
        request = OUT/args.label/path.name
        save(request, stimulus)
        from s1_build import gate
        gate('vectors '+path.stem, 6144)
        proc = subprocess.run([str(args.exe), '--install', args.install, '--vectors', str(request)],
                              capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=ROOT)
        (request.parent/(path.stem+'.stderr.log')).write_text(proc.stderr, encoding='utf-8')
        try:
            received = json.loads(proc.stdout) if proc.returncode == 0 else {}
            rows = received.get('results', [])
            actual = {row['id']: row for row in rows}
            if len(actual) != len(rows) or set(actual) != {v['id'] for v in doc['vectors']}:
                actual = {}
        except (ValueError, KeyError, TypeError):
            actual = {}
        details = []
        for vector in doc['vectors']:
            row = actual.get(vector['id'], dict(error=f'exit {proc.returncode}; missing result'))
            errors, numeric = ([row['error']], []) if 'error' in row else compare(row.get('actual'), vector['expected'])
            status = 'ERROR' if 'error' in row else 'FAIL' if errors else 'PASS'
            result = dict(id=vector['id'], status=status, errors=errors, largest_numeric_error=max(numeric, default=0))
            summary['vectors'].append(result)
            details.append(dict(**result, actual=row, expected=vector['expected'], revision=revision))
            print(status, vector['id'], '; '.join(errors[:2]))
        save(request.parent/(path.stem+'.actual.json'), dict(input_hashes=received.get('input_hashes'), vectors=details))
        summary['families'][path.stem] = {s:sum(r['status']==s for r in details) for s in ('PASS','FAIL','ERROR','SKIP')}
    summary['totals'] = {s:sum(r['status']==s for r in summary['vectors']) for s in ('PASS','FAIL','ERROR','SKIP')}
    save(OUT/(args.label+'-summary.json'), summary)
    print(summary['totals'])
    return int(summary['totals']['PASS'] != 303)


if __name__ == '__main__':
    raise SystemExit(main())
