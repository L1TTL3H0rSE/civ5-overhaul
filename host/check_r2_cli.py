"""Read-only regression: legacy AMD64 --command move --turns 1 against existing action pins.

Usage: python host/check_r2_cli.py <run-directory> [<run-directory> ...]
The legacy after_command snapshot corresponds to the action scenario's after_move.
The four-checkpoint action scenario still requires its separate pins.py --check.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stand'))
import pins
import snapdiff


def check(directory, reference):
    problems, projection = [], {}
    result = snapdiff.load(str(directory / 'result.json'))
    if result.get('status') != 'pass':
        problems.append('host execution did not pass')
    for actual, expected in [('initial', 'initial'), ('after_command', 'after_move'), ('final', 'final')]:
        snap = snapdiff.load(str(directory / f'snap_{actual}.json'))
        projection[actual] = {}
        for path in pins.PATHS:
            value = snapdiff.get_path(snap, path)
            difference = snapdiff.first_diff(value, reference['checkpoints'][expected][path], path)
            if difference:
                problems.append(f'{actual}: {snapdiff.describe(difference)}')
            projection[actual][path] = value
    present = {name for name in pins.JOURNALS if (directory / name).is_file()}
    if present != set(reference['journals']):
        problems.append('callback journal presence differs')
    for name in sorted(present & set(reference['journals'])):
        difference = snapdiff.first_diff(pins.read_journal(str(directory / name)), reference['journals'][name], name)
        if difference:
            problems.append(snapdiff.describe(difference))
    return problems, projection


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    reference = pins.read(str(Path(__file__).resolve().parents[1] / 'stand/scenarios/tiny_map_move_turn.json'))
    previous = None
    for value in sys.argv[1:]:
        problems, projection = check(Path(value), reference)
        if previous is not None and projection != previous:
            problems.append('semantic snapshots differ between fresh processes')
        print(json.dumps({'run': value, 'problems': problems}))
        if problems:
            raise SystemExit(1)
        previous = projection
