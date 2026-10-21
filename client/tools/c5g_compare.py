"""Compare two completed original-UI M3 runs; never call a native core."""
import argparse
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity
from c5b_compare import differences, equal
from c5d_snapshot_check import byte_delta
from c5g_check import STORAGE
from sv_storage import write


def read(path):
    assert path.resolve(strict=True).is_relative_to(STORAGE)
    return json.loads(path.read_text(encoding='utf-8'))


def checkpoint_fields(a, b):
    fields = {name: dict(equal=a[name] == b[name], differences=differences(a[name], b[name]))
              for name in ('legal', 'ui', 'hud', 'journals')}
    assert all(isinstance(a[k], dict) and a[k] and isinstance(b[k], dict) and b[k] for k in fields)
    return fields


def snapshot(checkpoint):
    """C5x: R129/H130 snapshots live on disk (snapshot_path + snapshot_sha256); older reports embed them."""
    if 'snapshot' in checkpoint:
        return checkpoint['snapshot']
    path = Path(checkpoint['snapshot_path'])
    assert path.resolve(strict=True).is_relative_to(STORAGE) and identity(path)['sha256'] == checkpoint['snapshot_sha256']
    return json.loads(path.read_text())


def compare(left, right):
    runs = [read(p / 'm3-ui-run.json') for p in (left, right)]
    result = dict(runs=[identity(p / 'm3-ui-run.json') for p in (left, right)], checkpoints={}, normalization=False)
    if not all(r.get('status') == 'PASS' and r.get('actions_completed') == 5 and r.get('decisions_completed') == 2 and
               'H130' in r.get('checkpoints', {}) for r in runs):
        result.update(status='NOT RUN', reason='Both complete original-UI scripts are required')
        return result
    allowed = json.loads((REPO / 'stand/evidence/c5f-m3.json').read_text())['comparison'][
        'client_vs_standalone_pending']['exact_CL8_exception'][0]['delta']
    for name in ('R129', 'H130'):
        a, b = (r['checkpoints'][name] for r in runs)
        row = dict(fields=checkpoint_fields(a, b), observation=equal(
            left / ('m3-' + name + '-observation.json'), right / ('m3-' + name + '-observation.json')))
        changes = differences(*(snapshot(x) for x in (a, b)))
        paths = [Path(x['state_path']) for x in (a, b)]
        for path, checkpoint in zip(paths, (a, b)):
            assert path.resolve(strict=True).is_relative_to(STORAGE)
            assert identity(path)['sha256'] == checkpoint['state_sha256']
        with paths[0].open('rb') as x, paths[1].open('rb') as y:
            delta = byte_delta(x, y)
        exact = delta['equal_length'] and delta['different_bytes'] == 0 and not changes
        exception = (delta['equal_length'] and delta['different_bytes'] == allowed['different_bytes'] and
                     delta['different_ranges'] == allowed['different_ranges'] and
                     [r['path'] for r in changes] == ['$.volatile.state_hash_players'])
        row.update(snapshot_differences=changes, state_delta=delta, exact_state=exact,
                   exact_CL8_offsets_and_count=exception)
        row['equal'] = row['observation']['equal'] and all(v['equal'] for v in row['fields'].values()) and (exact or exception)
        result['checkpoints'][name] = row
    result['status'] = 'PASS' if all(r['equal'] for r in result['checkpoints'].values()) else 'FAIL'
    return result


def self_test():
    good = dict(legal={'turn':129}, ui={'active':0}, hud={'gold':62}, journals={'combat.jsonl':{'bytes':1,'sha256':'a'}})
    assert all(r['equal'] for r in checkpoint_fields(good, good).values())
    for field in good:
        changed = json.loads(json.dumps(good))
        changed[field]['different'] = True
        assert not checkpoint_fields(good, changed)[field]['equal'], field
    print('PASS changed legal/UI/HUD/journal fields cannot pass equality')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('left', type=Path, nargs='?')
    parser.add_argument('right', type=Path, nargs='?')
    parser.add_argument('--output', type=Path, default=OUT / 'c5g-repeat.json')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    assert args.left and args.right and not args.output.exists() and args.output.resolve().is_relative_to(STORAGE)
    result = compare(args.left, args.right)
    write(args.output, result)
    print(result['status'])


if __name__ == '__main__':
    main()
