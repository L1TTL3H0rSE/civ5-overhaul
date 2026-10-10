"""All S1 vectors: expectations and tolerances remain outside the executable."""
import argparse
import json
import math
from pathlib import Path
import subprocess
from support import ROOT, OUT, SPEC, GAME, owned, check_profile, sha, write


def compare(actual, expected):
    errors, largest = [], 0.0
    def walk(a, e, path, tolerance=0):
        nonlocal largest
        if isinstance(e, dict):
            if not isinstance(a, dict):
                errors.append(path + ': missing object'); return
            tolerance = e.get('absolute_tolerance', tolerance)
            for k, v in e.items():
                if k.endswith('absolute_tolerance'):
                    continue
                tol = tolerance
                if 'channel_absolute_tolerance' in e:
                    tol = e['matrix_absolute_tolerance'] if k == 'world_matrices' else e[
                        'skinned_position_absolute_tolerance' if k.startswith('vertex') else 'channel_absolute_tolerance']
                if k not in a:
                    errors.append(path + '.' + k + ': absent')
                else:
                    walk(a[k], v, path + '.' + k, tol)
        elif isinstance(e, list):
            if not isinstance(a, list) or len(a) != len(e):
                errors.append(path + ': array length/type'); return
            for i, v in enumerate(e):
                walk(a[i], v, f'{path}[{i}]', tolerance)
        elif type(e) in (float, int) and type(a) in (float, int):
            error = abs(a-e)
            largest = max(largest, error)
            # Integer fields (counts, indices, bytes) are always exact.
            allowed = tolerance if type(e) is float else 0
            if not math.isfinite(a) or error > allowed:
                errors.append(f'{path}: {a!r} != {e!r} (tol {allowed})')
        elif type(a) is not type(e) or a != e:
            errors.append(f'{path}: {a!r} != {e!r}')
    walk(actual, expected, 'actual')
    return errors, largest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, default=OUT / 'build/s1.exe')
    parser.add_argument('--install', default=GAME)
    parser.add_argument('--out', type=Path, default=OUT / 'vectors')
    parser.add_argument('--family')
    args = parser.parse_args()
    out = owned(args.out)
    out.mkdir(parents=True, exist_ok=True)
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    summary = dict(profile=check_profile(), implementation_revision=revision, executable_sha256=sha(args.exe),
                   PASS=0, FAIL=0, ERROR=0, SKIP=0, families={}, vectors=[])
    for p in sorted((SPEC / 'contract-vectors').glob('*.json')):
        if args.family and args.family != p.stem:
            continue
        doc = json.loads(p.read_text())
        stimulus = dict(family=doc['family'], vectors=[dict(id=v['id'], input=v['input'], assets=v['assets']) for v in doc['vectors']])
        input_path = out / p.name
        write(input_path, stimulus)
        command = [str(args.exe.resolve()), '--vectors', str(input_path), '--install', args.install]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
        (out / (p.stem + '.stderr.log')).write_text(result.stderr, encoding='utf-8')
        (out / (p.stem + '.result.json')).write_text(result.stdout, encoding='utf-8')
        try:
            response = json.loads(result.stdout)
            rows = response['results']
            actual = {r['id']:r for r in rows}
            assert result.returncode == 0 and len(actual) == len(rows) and set(actual) == {v['id'] for v in doc['vectors']}
            assert response['input_hashes_verified'] is True
        except (ValueError, KeyError, TypeError, AssertionError):
            actual = {}
        counts = dict(PASS=0, FAIL=0, ERROR=0, SKIP=0)
        details = []
        for v in doc['vectors']:
            row = actual.get(v['id'], dict(error='missing result; exit=' + str(result.returncode)))
            errors, largest = ([row['error']], 0) if 'error' in row else compare(row.get('actual'), v['expected'])
            status = 'ERROR' if 'error' in row else 'FAIL' if errors else 'PASS'
            counts[status] += 1
            record = dict(id=v['id'], status=status, largest_numeric_error=largest, errors=errors)
            summary['vectors'].append(record)
            details.append(dict(**record, actual=row.get('actual'), expected=v['expected'],
                                implementation_revision=revision, input_hashes_verified=bool(actual)))
            if status != 'PASS':
                print(status, v['id'], '; '.join(errors[:5]), flush=True)
        write(out / (p.stem + '.comparison.json'), details)
        summary['families'][p.stem] = counts
        for key, value in counts.items(): summary[key] += value
        print(p.stem, counts, flush=True)
    write(out / 'summary.json', summary)
    return int(summary['FAIL'] != 0 or summary['ERROR'] != 0 or (not args.family and summary['PASS'] != 303))


if __name__ == '__main__':
    raise SystemExit(main())
