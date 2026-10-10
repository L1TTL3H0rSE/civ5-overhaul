"""Evaluate all C2 behavior vectors in client.exe, with expectations kept in Python."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys


def differences(actual, expected, path='actual'):
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return [f'{path}: expected object, got {actual!r}']
        return [error for key, value in expected.items() for error in
                ([f'{path}.{key}: absent'] if key not in actual else differences(actual[key], value, f'{path}.{key}'))]
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            return [f'{path}: expected {expected!r}, got {actual!r}']
        return [error for index, value in enumerate(expected)
                for error in differences(actual[index], value, f'{path}[{index}]')]
    if type(expected) in (int, float) and type(actual) in (int, float):
        return [] if math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9) else [f'{path}: {actual!r} != {expected!r}']
    return [] if type(actual) is type(expected) and actual == expected else [f'{path}: {actual!r} != {expected!r}']


def arguments(argv=None):
    here = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client', '--exe', dest='client', type=Path, default=here / 'out/client.exe')
    parser.add_argument('--install', default=r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V")
    parser.add_argument('--mods', default=r"C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS")
    parser.add_argument('--family', help='diagnostic subset; omitted runs all 190')
    return parser.parse_args(argv)


def main():
    here = Path(__file__).resolve().parents[1]
    args = arguments()
    out = here / 'out/vectors'
    out.mkdir(parents=True, exist_ok=True)
    summary = {'families': {}, 'vectors': [], 'expected_total': 190 if not args.family else None}
    for path in sorted((here / 'spec/contract-vectors').glob('C2-*.json')):
        if args.family and path.stem != args.family:
            continue
        doc = json.loads(path.read_text(encoding='utf-8'))
        # The executable cannot echo an expected result: it never receives one.
        stimulus = {'family': doc['family'], 'vectors': [dict(id=v['id'], input=v['input']) for v in doc['vectors']]}
        input_path = out / path.name
        input_path.write_text(json.dumps(stimulus, ensure_ascii=False), encoding='utf-8')
        command = [str(args.client), '--vectors', str(input_path), '--install', args.install, '--mods', args.mods]
        result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=here.parent)
        (out / f'{path.stem}.stderr.log').write_text(result.stderr, encoding='utf-8')
        (out / f'{path.stem}.result.json').write_text(result.stdout, encoding='utf-8')
        try:
            received = json.loads(result.stdout) if result.returncode == 0 else {}
            rows = received.get('results', [])
            actual = {row['id']: row for row in rows}
            if len(actual) != len(rows) or set(actual) != {v['id'] for v in doc['vectors']}:
                actual = {}
        except (ValueError, KeyError, TypeError):
            actual = {}
        counts = {'PASS': 0, 'FAIL': 0}
        for vector in doc['vectors']:
            response = actual.get(vector['id'], {'error': f'client did not return result; exit={result.returncode}'})
            errors = [response['error']] if 'error' in response else differences(response.get('actual'), vector['expected'])
            status = 'FAIL' if errors else 'PASS'
            counts[status] += 1
            summary['vectors'].append(dict(id=vector['id'], status=status, errors=errors))
            print(status, vector['id'], '; '.join(errors))
        summary['families'][path.stem] = counts
    summary['PASS'] = sum(x['PASS'] for x in summary['families'].values())
    summary['FAIL'] = sum(x['FAIL'] for x in summary['families'].values())
    (out / 'summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'vectors'}, indent=2))
    return int(summary['FAIL'] != 0 or (not args.family and len(summary['vectors']) != 190))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
