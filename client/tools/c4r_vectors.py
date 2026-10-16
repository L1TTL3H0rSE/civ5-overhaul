"""Run C4q stimuli through client controls/Lua; keep expectations outside the client."""
import argparse
import copy
import json
from pathlib import Path
import subprocess

from asset_inventory import GAME, MODS
from c4b_profile import OUT, REPO, identity
from run_vectors import differences
from sv_storage import write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--families', nargs='+', default=['stack', 'bar', 'text', 'scroll'])
    parser.add_argument('--client', type=Path, default=OUT / 'client.exe')
    parser.add_argument('--label', default='c4r-vectors')
    args = parser.parse_args()
    assert args.label.replace('-', '').isalnum()
    destination = OUT / args.label
    destination.mkdir(exist_ok=True)
    report = dict(executable=identity(args.client), vectors=[])
    for family in args.families:
        document = json.loads((REPO / f'client/spec/contract-vectors/c4q-{family}.json').read_text())
        vectors = []
        for vector in document['vectors']:
            value = copy.deepcopy(vector['input'])
            if family == 'stack' and 'control' in value:
                control = value['control']
                value = copy.deepcopy(next(v['input'] for v in document['vectors']
                                           if v['id'] == 'C4-QSTACK.TopPanelDiploStack'))
                value['retained_control'] = control
            # Analyst scenarios carry retained/expected rectangles alongside stimulus.
            for child in value.get('children', []):
                if isinstance(child, dict):
                    for key in ('flow', 'expected_rect', 'c4p_rect'):
                        child.pop(key, None)
            value.pop('measured_layout', None)
            if family == 'text' and 'new_text' in value:
                value['font'] = next(v['input']['font'] for v in document['vectors']
                                     if v['input'].get('text') == value['new_text'])
            if family == 'text' and 'glyph' in value:
                value['font'] = vector['id'].split('.ink-')[1]
            vectors.append(dict(id=vector['id'], input=value))
        stimulus = destination / f'{family}.input.json'
        write(stimulus, dict(family=document['family'], vectors=vectors))
        command = [str(args.client), '--c4-vectors', str(stimulus), '--install', GAME,
                   '--mods', MODS, '--profile', str(OUT / 'm2-profile.json')]
        result = subprocess.run(command, cwd=REPO, capture_output=True, text=True, encoding='utf-8')
        (destination / f'{family}.stderr.log').write_text(result.stderr, encoding='utf-8')
        assert result.returncode == 0, result.stderr
        received = json.loads(result.stdout)
        write(destination / f'{family}.actual.json', received)
        actual = {v['id']: v for v in received['results']}
        assert len(actual) == len(vectors)
        for vector in document['vectors']:
            row = actual[vector['id']]
            expected = dict(vector['expected'])
            old_rect = expected.pop('c4p_rect_is_not_expected', None)
            errors = [row['error']] if 'error' in row else differences(row.get('actual'), expected)
            if old_rect is not None and row.get('actual', {}).get('rect') == old_rect:
                errors.append('retained incorrect C4p rectangle')
            if 'scenario' in vector['input'] and 'children' in vector['input'] and 'actual' in row:
                errors += differences(row['actual'].get('child_rects'),
                                      [c['expected_rect'] for c in vector['input']['children']], 'child_rects')
            status = 'NOT RUN' if 'not_run' in row else 'FAIL' if errors else 'PASS'
            report['vectors'].append(dict(id=vector['id'], status=status,
                                         errors=[row['not_run']] if status == 'NOT RUN' else errors))
            if status != 'PASS':
                print(status, vector['id'], report['vectors'][-1]['errors'])
    for status in ('PASS', 'FAIL', 'NOT RUN'):
        report[status] = sum(v['status'] == status for v in report['vectors'])
    write(destination / 'summary.json', report)
    print({k: report[k] for k in ('PASS', 'FAIL', 'NOT RUN')})
    return int(report['FAIL'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
