"""Check the exact CL8 might-cache exception at the first T128 pending stop."""
import argparse
import json
from pathlib import Path

from c4b_profile import OUT, REPO, identity
from c5b_compare import differences, equal, read


def byte_delta(left, right):
    offset, count, ranges, samples = 0, 0, [], []
    while True:
        a, b = left.read(1 << 20), right.read(1 << 20)
        if len(a) != len(b):
            return dict(equal_length=False)
        if not a:
            break
        if a != b:
            for i, (before, after) in enumerate(zip(a, b)):
                if before == after:
                    continue
                position = offset + i
                count += 1
                if len(samples) < 64:
                    samples.append([position, before, after])
                if ranges and ranges[-1][1] == position:
                    ranges[-1][1] += 1
                elif len(ranges) < 64:
                    ranges.append([position, position + 1])
        offset += len(a)
    return dict(equal_length=True, bytes=offset, different_bytes=count,
                different_ranges=ranges, first_64_byte_changes=samples)


def sealed(row):
    actual = identity(Path(row['path']))
    assert actual['bytes'] == row['bytes'] and actual['sha256'] == row['sha256'], 'reference identity changed'
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('client_core', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert args.client_core.resolve().is_relative_to((OUT / 'c5d-r3').resolve())
    assert args.out.resolve().is_relative_to((OUT / 'c5d-r3').resolve()) and not args.out.exists()
    assert read(args.client_core.parent / 'm2-core.json').get('close_success'), 'wait for the native writer to close'
    assert read(args.client_core.parent / 'm3-ui-run.json')['status'] != 'RUNNING', 'unfinished client run'
    contract = read(REPO / 'stand/evidence/cl8-attached-client.json')['snapshot_hash']
    baseline_receipt = sealed(contract['baseline'])
    reproduction_receipt = sealed(contract['reproduction'])
    baseline = read(Path(baseline_receipt['path']))
    reproduction = read(Path(reproduction_receipt['path']))
    reference_dump = sealed(baseline['state_dump'])
    reproduced_dump = sealed(reproduction['state_dump'])
    client_dump = identity(args.client_core / 'state_step_1.bin')
    with Path(reference_dump['path']).open('rb') as a, Path(client_dump['path']).open('rb') as b:
        delta = byte_delta(a, b)
    reference_core = Path(reference_dump['path']).parent
    snapshot = read(args.client_core / 'snap_step_1.json')
    reference_snapshot = read(reference_core / 'snap_step_1.json')
    assert reference_snapshot == baseline['snapshot']
    changes = differences(reference_snapshot, snapshot)
    observation = equal(reference_core / 'obs_step_1_p0.json', args.client_core / 'obs_step_1_p0.json')
    matches = (delta['equal_length'] and delta['different_bytes'] == contract['different_bytes'] and
               delta['different_ranges'] == contract['different_ranges'] and
               client_dump['sha256'] == reproduced_dump['sha256'] and observation['equal'] and
               [r['path'] for r in changes] == ['$.volatile.state_hash_players'] and
               reference_snapshot['volatile']['state_hash_players'] == contract['baseline_hash'] and
               snapshot['volatile']['state_hash_players'] == contract['reproduced_hash'])
    result = dict(status='PASS' if matches else 'FAIL', scope='first T128 pending only; R129/H130 parity NOT RUN',
                  normalization=False, reference_receipt=baseline_receipt, reproduction_receipt=reproduction_receipt,
                  reference_dump=reference_dump, reproduced_dump=reproduced_dump, client_dump=client_dump,
                  delta=delta, expected_ranges=contract['different_ranges'], snapshot_differences=changes,
                  observation=observation)
    args.out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(result['status'], delta, flush=True)
    return 0 if matches else 1


if __name__ == '__main__':
    raise SystemExit(main())
