"""Compare caller-owned Lua values with hash-verified R11 and fresh host evidence."""
import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIELDS = ('turn', 'active_player', 'player_name', 'civilization_short',
          'civilization_type', 'gold', 'gold_times100', 'num_cities', 'science',
          'happiness', 'excess_happiness', 'team', 'tech_count', 'city_id',
          'city_name', 'city_name_key', 'city_population', 'unit_id', 'unit_type',
          'unit_x', 'unit_y')
RUNS = {128: 'r11-t128-h', 139: 'r11-t139-j'}


def read_json(path, artifacts, expected=None):
    path = Path(path)
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    record = dict(path=str(path.resolve()), bytes=len(data), sha256=digest)
    if expected:
        record['expected_sha256'] = expected['sha256']
        if digest != expected['sha256']:
            raise ValueError(f'SHA256 mismatch: {path}')
        if len(data) != expected.get('size', expected.get('bytes', len(data))):
            raise ValueError(f'size mismatch: {path}')
    artifacts.append(record)
    return json.loads(data)


def by_id(rows, identity):
    return next((row for row in rows if row.get('id') == identity), {})


def extract(snapshot, observation):
    """Keep absent fields absent; ICvCity::GetName records the key, not Lua's name."""
    values = {key: snapshot[key] for key in ('turn', 'active_player') if key in snapshot}
    active = values.get('active_player', observation.get('viewer', {}).get('player'))
    player = by_id(snapshot.get('players', []), active)
    for source, target in (('civ', 'civilization_type'), ('gold', 'gold'), ('num_cities', 'num_cities')):
        if source in player:
            values[target] = player[source]
    own = observation.get('own', {}) if observation.get('viewer', {}).get('player') == active else {}
    economy = own.get('details', {}).get('economy', {})
    for source, target in (('treasury100', 'gold_times100'), ('happiness', 'happiness'),
                           ('excess_happiness', 'excess_happiness')):
        if source in economy:
            values[target] = economy[source]
    ai = by_id(snapshot.get('diagnostics', {}).get('ai', {}).get('players', []), active)
    team = ai.get('team', observation.get('viewer', {}).get('team'))
    if team is not None:
        values['team'] = team
        native_team = by_id(snapshot.get('diagnostics', {}).get('teams', []), team)
        if isinstance(native_team.get('techs'), list):
            values['tech_count'] = len(native_team['techs'])
    for kind, mapping in (
        ('cities', (('id', 'city_id'), ('name', 'city_name_key'), ('pop', 'city_population'))),
        ('units', (('id', 'unit_id'), ('type', 'unit_type'), ('x', 'unit_x'), ('y', 'unit_y'))),
    ):
        rows = player.get(kind, own.get(kind, []))
        if rows:
            first = min(rows, key=lambda row: row['id'])
            values.update({target: first[source] for source, target in mapping if source in first})
    return {key: value for key, value in values.items() if value is not None}


def r11_values(summary_path, artifacts):
    summary = read_json(summary_path, artifacts)
    values = {}
    inputs = {}
    for turn, name in RUNS.items():
        run = next(row for row in summary['items']['1']['runs'] if row['turn'] == turn)
        if run['status'] != 'PASS':
            raise ValueError(f'R11 T{turn} load did not pass')
        snapshot = read_json(run['snapshot']['path'], artifacts, run['snapshot'])
        ref = summary['items']['2']['runs'][name]['measurement']
        measurement = read_json(ref['path'], artifacts, ref)
        if measurement['status'] != 'PASS' or measurement['input']['sha256'] != run['input']['sha256']:
            raise ValueError(f'R11 T{turn} measurement/input mismatch')
        boundary = measurement['boundaries'][0]
        if boundary['turn'] != turn or boundary['step'] != 0:
            raise ValueError(f'R11 T{turn} initial boundary missing')
        ref = boundary['observation']
        observation = read_json(ref['path'], artifacts, ref)
        if (snapshot.get('turn') != turn or observation.get('turn') != turn
                or snapshot.get('active_player') != observation.get('viewer', {}).get('player')):
            raise ValueError(f'R11 T{turn} artifact turn/viewer mismatch')
        values[turn] = extract(snapshot, observation)
        inputs[turn] = run['input']
    return values, inputs


def same_value(left, right):
    return type(left) is not bool and type(right) is not bool and left == right


def host_values(directory, artifacts, turn):
    snapshot = read_json(directory / 'snap_initial.json', artifacts)
    observation = read_json(directory / 'obs_initial_p0.json', artifacts)
    if (snapshot.get('turn') != turn or observation.get('turn') != turn
            or snapshot.get('active_player') != observation.get('viewer', {}).get('player')):
        raise ValueError(f'fresh host T{turn} artifact turn/viewer mismatch')
    values = extract(snapshot, observation)
    extra_path = directory / 'cl2-values.json'
    if extra_path.exists():
        extra = read_json(extra_path, artifacts)
        for field, value in extra.items():
            if field in values and value is not None and not same_value(value, values[field]):
                raise ValueError(f'fresh host T{turn} supplemental {field} conflicts with observation')
            if field in FIELDS and value is not None:
                values[field] = value
    return values


def cell(actual, expected, field):
    if field not in actual or actual[field] is None:
        return dict(status='FAIL', reason='probe value missing', expected=expected.get(field))
    if field not in expected or expected[field] is None:
        return dict(status='NOT RECORDED', reason='reference value missing')
    return dict(status='PASS' if same_value(actual[field], expected[field]) else 'FAIL',
                expected=expected[field])


def verdict(statuses):
    return 'FAIL' if 'FAIL' in statuses else 'PARTIAL' if 'NOT RECORDED' in statuses else 'PASS'


def compare(probe_path, host128, host139, summary_path=ROOT / 'stand/evidence/r11-owner-game.json'):
    artifacts = []
    probe = read_json(probe_path, artifacts)
    historical, inputs = r11_values(summary_path, artifacts)
    fresh = {turn: host_values(Path(directory), artifacts, turn)
             for turn, directory in ((128, host128), (139, host139))}
    cycles = []
    statuses = {'r11': [], 'host': []}
    for index, cycle in enumerate(probe['cycles']):
        turn = cycle['turn']
        if turn not in RUNS:
            raise ValueError(f'unsupported probe turn: {turn}')
        actual = cycle['values']
        comparisons = {}
        for field in FIELDS:
            row = dict(actual=actual.get(field), r11=cell(actual, historical[turn], field),
                       host=cell(actual, fresh[turn], field))
            comparisons[field] = row
            for source in statuses:
                statuses[source].append(row[source]['status'])
        cycles.append(dict(cycle=index, turn=turn, comparisons=comparisons))
    if {cycle['turn'] for cycle in cycles} != set(RUNS):
        raise ValueError('probe must include T128 and T139')
    return dict(status=verdict(statuses['r11'] + statuses['host']),
                r11_status=verdict(statuses['r11']), host_status=verdict(statuses['host']),
                inputs=inputs, artifacts=artifacts, cycles=cycles,
                limits=['R11 did not record player_name, civilization_short, science or localized city_name.',
                        'A missing reference is NOT RECORDED; a missing probe value is FAIL.',
                        'This compares values only; execution, lifetime and input identity are separate gates.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--host128', type=Path, required=True)
    parser.add_argument('--host139', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = compare(args.probe, args.host128, args.host139)
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as error:
        result = dict(status='FAIL', error=str(error))
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(result['status'], result.get('error', ''))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
