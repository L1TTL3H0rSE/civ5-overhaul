"""Execute the separate 435-vector C6 suite; expectations never enter client.exe."""
import json
from pathlib import Path
import subprocess
import time

from asset_inventory import GAME, MODS
from c4b_profile import identity, write, OUT, REPO
from run_c4_vectors import stimulus, outcome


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
            status, errors = outcome(response, vector['expected'])
            counts[status] += 1
            row = dict(id=vector['id'], rules=vector['rules'], status=status, errors=errors, response=response)
            rows.append(row)
            summary['vectors'].append(row)
        summary['families'][path.stem] = counts
        for status in counts:
            summary[status] += counts[status]
        write(out / (path.stem + '.result.json'), rows)
        print(path.stem, counts, flush=True)
    total = sum(len(json.loads(path.read_text())['vectors'])
                for path in (REPO / 'client/spec/contract-vectors').glob('C6-*.json'))
    assert len(summary['vectors']) == total and sum(summary[s] for s in ('PASS', 'FAIL', 'NOT RUN')) == total
    assert identity(OUT / 'client.exe') == executable
    summary['completed'] = time.time()
    write(OUT / 'sv-vectors.json', summary)
    return int(summary['FAIL'] != 0)


if __name__ == '__main__':
    assert 'expected' not in json.dumps(stimulus(dict(family='probe', vectors=[dict(id='x', input={}, expected=12)])))
    assert outcome({'not_run': 'unqualified bridge'}, 1)[0] == 'NOT RUN'
    assert outcome({'actual': 2}, 1)[0] == 'FAIL'
    raise SystemExit(main())
