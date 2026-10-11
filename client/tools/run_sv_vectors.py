"""Execute all 1068 C6 vectors; expectations never enter client.exe."""
import json
import math
from pathlib import Path
import subprocess
import time

from asset_inventory import GAME, MODS
from c4b_profile import identity, write, OUT, REPO
from run_c4_vectors import stimulus, outcome


def c6e_differences(actual, expected, family, group, path='actual'):
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return [path+': expected object']
        return [error for key, value in expected.items() for error in
                ([path+'.'+key+': absent'] if key not in actual else
                 c6e_differences(actual[key], value, family, group, path+'.'+key))]
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            return [path+': array length/type differs']
        return [error for i, value in enumerate(expected) for error in
                c6e_differences(actual[i], value, family, group, path+f'[{i}]')]
    if type(expected) in (int, float) and type(actual) in (int, float):
        tolerance = 0
        if group in ('shade', 'blend', 'color') or (family=='C6-GRID' and group=='composition'):
            tolerance = 1e-6
        elif group in ('geometry', 'placement', 'composition', 'coverage', 'base', 'label', 'health'):
            if any(key in path for key in ('origin', 'size', 'rect', 'vertices', 'bounds')) and not path.endswith('.slot'):
                tolerance = 1e-5
            if any(key in path for key in ('rgba', 'uv')):
                tolerance = 1e-6
        return [] if math.isfinite(actual) and abs(actual-expected)<=tolerance else [f'{path}: {actual!r} != {expected!r} (absolute tolerance {tolerance})']
    return [] if type(actual) is type(expected) and actual==expected else [f'{path}: {actual!r} != {expected!r}']


def c6_outcome(response, vector, family):
    new = {'C6-BORDERS','C6-CITIES','C6-FOG','C6-GRID','C6-PICK','C6-RIVERS','C6-ROUTES','C6-UNITS'}
    if family not in new or 'actual' not in response:
        return outcome(response, vector['expected'])
    errors = c6e_differences(response['actual'], vector['expected'], family, vector['input']['group'])
    return ('FAIL' if errors else 'PASS'), errors


def main():
    out = OUT / 'sv-vectors'
    out.mkdir(exist_ok=True)
    executable = identity(OUT / 'client.exe')
    summary = dict(PASS=0, FAIL=0, **{'NOT RUN': 0}, families={}, vectors=[],
                   started=time.time(), executable=executable, inputs={})
    for path in sorted((REPO / 'client/spec/contract-vectors').glob('C6-*.json')):
        doc = json.loads(path.read_text(encoding='utf-8'))
        target = out / path.name
        write(target, stimulus(doc))
        summary['inputs'][path.name] = dict(contract=identity(path), stimulus=identity(target))
        result = subprocess.run([str(OUT / 'client.exe'), '--sv-vectors', str(target),
            '--install', str(GAME), '--mods', str(MODS), '--profile', str(OUT / 'c3c-profile.json')],
            cwd=REPO, capture_output=True, text=True, encoding='utf-8', errors='replace')
        (out / (path.stem + '.stdout.log')).write_text(result.stdout, encoding='utf-8')
        (out / (path.stem + '.stderr.log')).write_text(result.stderr, encoding='utf-8')
        try:
            received = json.loads(result.stdout)['results'] if result.returncode == 0 else []
            actual = {r['id']: r for r in received}
            assert len(received) == len(actual) and set(actual) == {v['id'] for v in doc['vectors']}
        except (ValueError, KeyError, TypeError, AssertionError):
            actual = {}
        counts = dict(PASS=0, FAIL=0, **{'NOT RUN': 0})
        rows = []
        for vector in doc['vectors']:
            response = actual.get(vector['id'], dict(error=f'no valid runtime response; exit={result.returncode}'))
            status, errors = c6_outcome(response, vector, doc['family'])
            counts[status] += 1
            row = dict(id=vector['id'], rules=vector['rules'], status=status, errors=errors, response=response)
            rows.append(row)
            summary['vectors'].append(row)
        summary['families'][path.stem] = counts
        for status in counts:
            summary[status] += counts[status]
        write(out / (path.stem + '.result.json'), rows)
        print(path.stem, counts, flush=True)
    assert len(summary['vectors']) == 1068 and sum(summary[s] for s in ('PASS', 'FAIL', 'NOT RUN')) == 1068
    assert identity(OUT / 'client.exe') == executable
    summary['completed'] = time.time()
    write(OUT / 'sv-vectors.json', summary)
    return int(summary['FAIL'] != 0)


if __name__ == '__main__':
    assert 'expected' not in json.dumps(stimulus(dict(family='probe', vectors=[dict(id='x', input={}, expected=12)])))
    assert outcome({'not_run': 'unqualified bridge'}, 1)[0] == 'NOT RUN'
    assert outcome({'actual': 2}, 1)[0] == 'FAIL'
    assert c6e_differences({'plot':[1.000001,2]}, {'plot':[1,2]}, 'C6-PICK', 'ties')
    assert not c6e_differences({'uv':[.1875]}, {'uv':[.1875000028]}, 'C6-RIVERS', 'placement')
    assert c6e_differences({'uv':[.1876]}, {'uv':[.1875]}, 'C6-RIVERS', 'placement')
    raise SystemExit(main())
