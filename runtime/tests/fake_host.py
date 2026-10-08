"""Protocol-only fake. Never imports or starts the game or its DLL."""
import copy
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time

args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
out = Path(args['--out'])
fault = os.environ.get('SESSION_FAULT', 'pass')
assert args['--session'] == 'stdio' and args['--command'] == 'none'
if '--observe-players' in args:
    (out / 'received_observe_players.txt').write_text(args['--observe-players'], encoding='ascii')
state = {'version': 2, 'turn': 0, 'game_state': 0, 'active_player': 0,
    'map': {'w': 16, 'h': 16, 'land': 256, 'owned': 0, 'plots_hash': '0000000000000000'},
    'state_hash': {'map': 'fake-map', 'support': 'fake-support', 'bytes': 1},
    'volatile': {'state_hash_game': 'fake-game'}, 'excluded': [], 'players': [
    {'id': 0, 'human': True, 'alive': True, 'turn_active': True, 'units': [
        {'id': 1001, 'type': 'UNIT_SETTLER', 'x': 3, 'y': 4, 'moves': 120},
        {'id': 1002, 'type': 'UNIT_WARRIOR', 'x': 3, 'y': 4, 'moves': 120}], 'cities': []}]}
economy = {'id': 0, 'blocking_type': -1, 'known_techs': [],
           'research': {'id': -1, 'type': None, 'progress100': None, 'cost': None}, 'cities': []}
economy['policies'] = {'version': 1, 'culture100': 2500, 'next_cost': 25, 'free': 0,
    'owned': [], 'branches': [
        {'id': 0, 'type': 'POLICY_BRANCH_TRADITION', 'opener': 'POLICY_TRADITION', 'unlocked': False},
        {'id': 1, 'type': 'POLICY_BRANCH_LIBERTY', 'opener': 'POLICY_LIBERTY', 'unlocked': False}]}
if fault.startswith('combat_honor'): economy['policies']['owned'] = ['POLICY_HONOR']
state['diagnostics'] = {'economy': {'version': 1, 'players': [economy]}}
state['diagnostics']['rng'] = {'sync': {'seed': '123', 'call_count': 0, 'reset_count': 0}}
state['diagnostics']['coverage'] = {'observed': ['diagnostics.combat', 'diagnostics.city_health',
    'diagnostics.rng.sync.seed', 'diagnostics.rng.sync.call_count', 'diagnostics.rng.sync.reset_count'], 'missing': {}}
state['diagnostics']['ai'] = {'players': [{'id': 0, 'units': []}]}
state['diagnostics']['work'] = {'version': 1,
    'build': {'id': 2, 'type': 'BUILD_FARM', 'improvement_id': 3, 'improvement_type': 'IMPROVEMENT_FARM'},
    'plots': [{'index': 68, 'x': 4, 'y': 4, 'owner': 0, 'improvement_id': -1, 'improvement_type': None,
               'pillaged': False, 'yields': [2, 0, 0], 'progress': 200 if fault == 'worker_instant' else 0,
               'build_time': [{'player': 0, 'value': 0 if fault == 'worker_zero_time' else 300}]}]}
build_orders = {}
unit_sequence = 2000
phase = 'initial'
combat_enabled = fault.startswith('combat_')
state['diagnostics']['combat'] = {'version': 1,
    'promotion_types': [{'id': 10, 'type': 'PROMOTION_SHOCK_1'}, {'id': 20, 'type': 'PROMOTION_DRILL_1'}],
    'units': [], 'last_event': None, 'events': []}
state['diagnostics']['city_health'] = dict(version=1, cities=[], changes=[])
if combat_enabled:
    state['players'].append({'id': 63, 'human': False, 'alive': True, 'turn_active': False,
        'cities': [], 'units': [{'id': 1012, 'type': 'UNIT_BARBARIAN_WARRIOR', 'x': 4, 'y': 4, 'moves': 120}]})
    if fault.startswith('combat_multi_'):
        state['players'][1]['units'] += [dict(id=i,type='UNIT_BARBARIAN_ARCHER',x=6,y=4,moves=120) for i in (1013,1014)]


def combat_units():
    combat = state['diagnostics']['combat']
    previous = {(u['player'], u['id']): u for u in combat['units']}
    combat['units'] = []
    for player in state['players']:
        for unit in player.get('units', []):
            unit.setdefault('damage', 0)
            combat['units'].append(previous.get((player['id'], unit['id']), dict(
                player=player['id'], id=unit['id'], max_hp=100, experience100=0,
                level=1, promotion_ready=False, in_combat=False, promotions=[99])))


def fight(attacker_player, attacker_id, defender_player, defender_id, kills_attacker=False, kills_defender=False, ranged=False, attack_damage=None):
    combat = state['diagnostics']['combat']
    a_player = next(p for p in state['players'] if p['id'] == attacker_player)
    d_player = next(p for p in state['players'] if p['id'] == defender_player)
    attacker = next(u for u in a_player['units'] if u['id'] == attacker_id)
    defender = next(u for u in d_player['units'] if u['id'] == defender_id)
    ai = next(u for u in combat['units'] if (u['player'], u['id']) == (attacker_player, attacker_id))
    di = next(u for u in combat['units'] if (u['player'], u['id']) == (defender_player, defender_id))
    a_inflicts, d_inflicts = (100 if kills_defender else 30), (100 if kills_attacker else 20)
    if attack_damage is not None: a_inflicts = attack_damage
    if ranged: d_inflicts = 0
    a_before, d_before = attacker['damage'], defender['damage']
    attacker['damage'] += d_inflicts
    defender['damage'] += a_inflicts
    combat['last_event'] = dict(seq=(combat['last_event'] or {}).get('seq', 0) + 1,
        turn=state['turn'], phase='engine_callback', type='combat',
        attacker=dict(kind='unit', player=attacker_player, id=attacker_id),
        defender=dict(kind='unit', player=defender_player, id=defender_id),
        plot=dict(x=defender['x'], y=defender['y']), ranged=ranged,
        attacker_advances=not ranged, defender_retaliates=not ranged, attacker_inflicts=a_inflicts,
        defender_inflicts=d_inflicts, attacker_before_damage=a_before, defender_before_damage=d_before,
        attacker_final_damage=0 if ranged else attacker['damage'], defender_final_damage=defender['damage'])
    combat['events'].append(combat['last_event'])
    ai.update(experience100=ai['experience100'] + 500, promotion_ready=True)
    di.update(experience100=di['experience100'] + 400, promotion_ready=True)
    attacker['moves'] = 0
    if defender['damage'] >= di['max_hp']:
        if not ranged: attacker.update(x=defender['x'], y=defender['y'])
        d_player['units'].remove(defender)
    if attacker['damage'] >= ai['max_hp']:
        a_player['units'].remove(attacker)


def city_damage(city, value):
    changes = state['diagnostics']['city_health']['changes']
    changes.append(dict(seq=len(changes)+1, turn=state['turn'], player=city['player'], id=city['id'],
                        old_damage=city['damage'], new_damage=value, observed_damage=city['damage']))
    city['damage'] = value


def fight_city(city, amount):
    combat = state['diagnostics']['combat']
    attacker = next(u for u in state['players'][1]['units'] if u['id'] == 1012)
    before = attacker['damage']
    attacker['damage'] += 9
    combat['last_event'] = dict(seq=len(combat['events'])+1, turn=state['turn'], phase='engine_callback', type='combat',
        attacker=dict(kind='unit', player=63, id=1012), defender=dict(kind='city', player=0, id=city['id']),
        plot=dict(x=3, y=4), ranged=False, attacker_advances=False, defender_retaliates=True,
        attacker_inflicts=amount, defender_inflicts=9, attacker_before_damage=before,
        defender_before_damage=city['damage'], attacker_final_damage=attacker['damage'],
        defender_final_damage=city['damage']+amount)
    combat['events'].append(combat['last_event'])
    city_damage(city, city['damage']+amount)


def advance_build(unit_id):
    xy = build_orders[unit_id]
    plot = next(p for p in state['diagnostics']['work']['plots'] if (p['x'], p['y']) == xy)
    plot['progress'] += 100
    next(u for u in state['players'][0]['units'] if u['id'] == unit_id)['moves'] = 0
    if plot['progress'] >= plot['build_time'][0]['value']:
        plot.update(progress=0, improvement_id=3, improvement_type='IMPROVEMENT_FARM', yields=[3, 0, 0])
        del build_orders[unit_id]
        next(u for u in state['diagnostics']['ai']['players'][0]['units'] if u['id'] == unit_id)['mission'] = []


def observation(data, viewer):
    """Synthetic player views only; this fixture makes no engine visibility claim."""
    econ = copy.deepcopy(economy)
    econ['id'] = viewer
    own_units, own_cities = [], []
    if viewer == 0:
        for u in data['players'][0]['units']:
            stats = next((v for v in data['diagnostics'].get('combat', {}).get('units', [])
                          if (v['player'], v['id']) == (viewer, u['id'])), {})
            names = {10: 'PROMOTION_SHOCK_1', 20: 'PROMOTION_DRILL_1'}
            own_units.append(dict(id=u['id'], type=u['type'], x=u['x'], y=u['y'], moves=u['moves'],
                damage=u.get('damage', 0), max_hp=100, experience100=stats.get('experience100', 0),
                level=stats.get('level', 1), promotion_ready=stats.get('promotion_ready', False),
                promotions=[names.get(i, f'PROMOTION_FAKE_{i}') for i in stats.get('promotions', [])]))
        own_cities = [dict(id=c['id'], x=c['x'], y=c['y'], name='Fake City', pop=1, damage=0, max_hp=258)
                      for c in data['players'][0]['cities']]
        coordinates = [(3, 4), (3, 5), (4, 4), (6, 4), (8, 4)]
    else:
        econ['cities'] = []
        econ['research'] = dict(id=-1, type=None, progress100=None, cost=None)
        own_units = [dict(id=3001, type='UNIT_SCOUT', x=8, y=8, moves=120, damage=0,
                         max_hp=100, experience100=0, level=1, promotion_ready=False, promotions=[])]
        coordinates = [(8, 8)]
    plots = [dict(x=x, y=y, visible=True, owner=viewer, improvement=-1, route=-1,
                  current=dict(plot_type=0, terrain=0, feature=-1, resource=-1,
                               improvement_pillaged=False, route_pillaged=False)) for x, y in coordinates]
    plots.append(dict(x=0, y=0, visible=False, owner=None, improvement=-1, route=-1, current=None))
    visible_units = [dict(owner=p['id'], id=u['id'], type=u['type'], x=u['x'], y=u['y'],
                          damage=u.get('damage', 0), max_hp=100)
                     for p in data['players'][1:] for u in p['units']
                     if viewer == 0 and (u['x'], u['y']) in coordinates]
    return dict(version=1, turn=data['turn'], viewer=dict(player=viewer, team=viewer, can_issue_commands=viewer == 0),
                map=dict(width=16, height=16), own=dict(units=own_units, cities=own_cities,
                economy=dict(version=1, players=[econ])),
                contacts=[dict(player=63, team=63, at_war=True)] if viewer == 0 and combat_enabled else [],
                plots=plots, visible_units=visible_units, visible_cities=[])


def emit(seq, status, name, error=None):
    if 'combat' in state.get('diagnostics', {}): combat_units()
    for player in state['players']:
        player.setdefault('civ', 'CIVILIZATION_FAKE')
        player.setdefault('gold', 0)
        player['num_cities'] = len(player['cities'])
        for city in player['cities']:
            city.setdefault('name', 'Fake City')
            city.setdefault('pop', 1)
    if 'city_health' in state.get('diagnostics', {}):
        health = state['diagnostics']['city_health']
        old = {(c['player'], c['id']): c for c in health['cities']}
        health['cities'] = [old.get((p['id'], c['id']), dict(player=p['id'], id=c['id'], damage=0, max_hp=258))
                            for p in state['players'] for c in p['cities']]
    data = copy.deepcopy(state)
    if fault == 'snapshot_version':
        data['version'] = 1
    if fault == 'snapshot_turn':
        data['turn'] += 1
    if fault == 'snapshot_player':
        data['active_player'] = 1
    if fault != 'missing_snapshot':
        (out / name).write_text(json.dumps(data), encoding='utf-8')
    if '--observe-players' in args:
        for viewer in map(int, args['--observe-players'].split(',')):
            obs = observation(data, viewer)
            if args.get('--observation-version') == '2':
                econ = obs['own']['economy']['players'][0]
                obs.update(version=2, choices=dict(research=['TECH_POTTERY'], policy_branches=['POLICY_BRANCH_TRADITION'],
                    policies=['POLICY_ARISTOCRACY'], production=[dict(city=c['id'], buildings=['BUILDING_MONUMENT'],
                    units=['UNIT_WORKER'], projects=[], processes=[]) for c in obs['own']['cities']]),
                    mandatory=dict(research=bool(obs['own']['cities']) and econ['research']['id'] == -1,
                    production=[c['id'] for c in econ['cities'] if c['production']['kind'] == 'none'],
                    policy=econ['blocking_type'] in (0, 11), blocking_type=econ['blocking_type']))
                obs['terminal'] = dict(state='alive', reason=dict(alive=True, observer=False,
                    game_state=data['game_state'], winner_team=-1, victory=None))
            # Observation mutation point for tests; private debug state remains unchanged.
            (out / f'obs_{name[5:-5]}_p{viewer}.json').write_text(json.dumps(obs), encoding='utf-8')
    response = dict(version=1, id=seq, status=status, pid=os.getpid(), turn=state['turn'],
                    active_player=0, phase=phase, snapshot=name, error=error)
    if fault == 'wrong_id': response['id'] += 1
    if fault == 'wrong_pid': response['pid'] += 1
    if fault == 'wrong_version': response['version'] = 2
    if fault == 'unknown_status': response['status'] = 'done'
    if fault == 'unknown_field': response['unexpected'] = 1
    if fault == 'missing_field': del response['error']
    if fault == 'wrong_path': response['snapshot'] = '../' + name
    if fault == 'wrong_phase': response['phase'] = 'human_active'
    line = json.dumps(response)
    if fault == 'duplicate_field': line = line[:-1] + ', "id": 0}'
    if fault == 'invalid_json': line = '{bad json}'
    if fault == 'oversized': line = 'x' * 65537
    if fault == 'truncated':
        sys.stdout.write(line)
        sys.stdout.flush()
        sys.exit(0)
    print(line, flush=True)


if fault in ('hang', 'parent_death'):
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])
    (out / 'fake_pids.json').write_text(json.dumps([os.getpid(), child.pid]))
    time.sleep(120)
    sys.exit(2)
if fault == 'crash': sys.exit(7)
if fault == 'startup_error':
    print(json.dumps(dict(version=1, id=0, status='error', pid=os.getpid(), turn=-1,
                         active_player=-1, phase='unavailable', snapshot=None, error='startup failed')), flush=True)
    sys.exit(2)
if fault == 'missing_unit': state['players'][0]['units'].pop()
if fault == 'inactive': state['players'][0]['turn_active'] = False
if fault == 'legacy_no_economy': del state['diagnostics']
if fault == 'city_missing_found_unit': state['players'][0]['units'].pop(0)
if fault == 'city_found_no_moves': state['players'][0]['units'][0]['moves'] = 0
if fault == 'policy_free': economy['policies'].update(culture100=0, free=1)
if fault == 'policy_null_opener': economy['policies']['branches'][0]['opener'] = None
if fault == 'worker_existing': state['players'][0]['units'].append(
    {'id': 1999, 'type': 'UNIT_WORKER', 'x': 8, 'y': 4, 'moves': 120})
if fault == 'city_second':
    city = {'id': 8191, 'x': 6, 'y': 4}
    state['players'][0]['cities'].append(city)
    economy['cities'].append(dict(city, owner=0, built_buildings=[], production={
        'kind': 'none', 'id': -1, 'type': None, 'progress100': None, 'cost': None}))
emit(0, 'ready', 'snap_initial.json')
if fault == 'write_blocked':
    # Spoof acknowledgments without consuming stdin: the client must bound writes too.
    for seq in range(1, 10001):
        emit(seq, 'ok', f'snap_step_{seq}.json')
    time.sleep(120)
for request in sys.stdin:
    with (out / 'received.jsonl').open('a') as journal:
        journal.write(json.dumps(request.strip()) + '\n')
    tokens = request.split()
    seq = int(tokens[1])
    if tokens[2] == 'close':
        result = dict(status='pass', stages={'teardown': 'pass'}, error=None)
        if fault == 'bad_result': result['status'] = 'fail'
        if fault != 'missing_result':
            (out / 'result.json').write_text(json.dumps(result))
        emit(seq, 'closed', 'snap_final.json')
        if fault == 'extra_response': emit(seq, 'closed', 'snap_final.json')
        sys.exit(7 if fault == 'exit_nonzero' else 0)
    _, _, turn, request_phase, player, unit, kind, x, y, checkpoint = tokens
    assert int(turn) == state['turn'] and int(player) == state['active_player']
    # The driver must wait for this response before supplying another request.
    if os.name == 'nt':
        import msvcrt
        available = ctypes.c_ulong()
        kernel = ctypes.windll.kernel32
        kernel.PeekNamedPipe.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong,
                                        ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong), ctypes.c_void_p]
        assert kernel.PeekNamedPipe(msvcrt.get_osfhandle(sys.stdin.fileno()), None, 0, None,
                                    ctypes.byref(available), None)
        assert available.value == 0, 'driver pipelined commands before acknowledgment'
    if fault == 'rejected':
        emit(seq, 'rejected', f'snap_step_{seq}.json', 'not applicable')
        continue
    if fault == 'step_timeout': time.sleep(120)
    phase = request_phase
    units = state['players'][0]['units']
    if kind == 'move':
        target = next(u for u in units if u['id'] == int(unit))
        if fault != 'no_move': target.update(x=int(x), y=int(y))
        if fault != 'no_spend': target['moves'] -= 60
    elif kind == 'attack':
        defender_player, defender_id = map(int, checkpoint.split(':'))
        fight(int(player), int(unit), defender_player, defender_id,
              kills_attacker=fault == 'combat_attacker_dies', kills_defender=fault in (
                  'combat_defender_dies', 'combat_honor_kill', 'combat_honor_complete', 'combat_bonus_no_policy'))
        if fault.startswith('combat_honor') or fault == 'combat_bonus_no_policy':
            economy['research']['progress100'] += 300
            if fault == 'combat_honor_complete':
                economy['known_techs'].append(economy['research']['type'])
                economy['research'] = dict(id=-1, type=None, progress100=None, cost=None)
    elif kind == 'promote':
        combat = state['diagnostics']['combat']
        target = next(u for u in units if u['id'] == int(unit))
        details = next(u for u in combat['units'] if (u['player'], u['id']) == (int(player), int(unit)))
        promotion = next(p['id'] for p in combat['promotion_types'] if p['type'] == checkpoint)
        assert details['promotion_ready'] and promotion not in details['promotions']
        details['promotions'].append(promotion)
        details.update(level=details['level'] + 1, promotion_ready=False)
        target['damage'] = max(0, target['damage'] - 10)
    elif kind == 'skip':
        next(u for u in units if u['id'] == int(unit))['moves'] = 0
    elif kind == 'found':
        target = next(u for u in units if u['id'] == int(unit))
        xy = (target['x'], target['y'])
        if fault != 'city_settler_survives': units.remove(target)
        if fault != 'city_no_found':
            city = {'id': max([8191] + [c['id'] for c in state['players'][0]['cities']]) + 1, 'x': xy[0], 'y': xy[1]}
            if fault == 'city_wrong_tile': city['x'] += 1
            state['players'][0]['cities'].append(city)
            economy['cities'].append(dict(city, owner=0, built_buildings=[], production={
                'kind': 'none', 'id': -1, 'type': None, 'progress100': None, 'cost': None}))
            if fault == 'city_two_founded':
                state['players'][0]['cities'].append({'id': 8193, 'x': 5, 'y': 4})
            if fault == 'city_missing_units': del state['players'][0]['units']
            if fault == 'city_found_identity': economy['cities'][0]['owner'] = 1
    elif kind == 'research':
        economy['research'] = {'id': 0 if checkpoint == 'TECH_POTTERY' else 1,
                               'type': checkpoint, 'progress100': 0, 'cost': 30}
        if fault == 'combat_honor_complete': economy['research']['progress100'] = 2700
        elif fault.startswith('combat_honor'): economy['research']['progress100'] = 100
        if fault == 'city_wrong_research': economy['research']['type'] = 'TECH_MINING'
        if fault == 'city_research_missing_progress': del economy['research']['progress100']
        if fault == 'city_research_null_progress': economy['research']['progress100'] = None
        if fault == 'city_research_negative_progress': economy['research']['progress100'] = -1
        if fault == 'city_research_missing_cost': del economy['research']['cost']
        if fault == 'city_research_missing_known': del economy['known_techs']
        if fault == 'city_research_immediate': economy['known_techs'].append(checkpoint)
        if fault == 'city_selector_absent': state['players'][0]['cities'] = []
        if fault == 'city_selector_ambiguous': state['players'][0]['cities'].append({'id': 8193, 'x': 3, 'y': 4})
        if fault == 'city_duplicate_id': state['players'][0]['cities'].append({'id': 8192, 'x': 5, 'y': 4})
        if fault == 'city_selector_owner': economy['cities'][0]['owner'] = 1
        if fault == 'city_selector_coords': economy['cities'][0]['x'] = 4
        if fault == 'city_selector_identity': economy['cities'][0]['id'] = 8193
        if fault == 'city_selector_duplicate': economy['cities'].append(copy.deepcopy(economy['cities'][0]))
        if fault == 'city_building_already_built': economy['cities'][0]['built_buildings'].append('BUILDING_MONUMENT')
    elif kind == 'policy_branch':
        policies = economy['policies']
        branch = next(b for b in policies['branches'] if b['type'] == checkpoint)
        assert not branch['unlocked']
        assert policies['free'] > 0 or policies['culture100'] >= policies['next_cost'] * 100
        branch['unlocked'] = True
        if branch['opener'] is not None: policies['owned'].append(branch['opener'])
        if policies['free'] > 0: policies['free'] -= 1
        else: policies['culture100'] -= policies['next_cost'] * 100
    elif kind == 'production':
        city = next(c for c in economy['cities'] if c['id'] == int(unit))
        assert (city['x'], city['y']) == (int(x), int(y)), 'client must resolve exact city identity'
        city['production'] = {'kind': 'building', 'id': 1, 'type': checkpoint, 'progress100': 0, 'cost': 40}
        if fault == 'city_wrong_building': city['production']['type'] = 'BUILDING_SHRINE'
        if fault == 'city_wrong_kind': city['production']['kind'] = 'unit'
        if fault == 'city_building_missing_progress': del city['production']['progress100']
        if fault == 'city_building_null_progress': city['production']['progress100'] = None
        if fault == 'city_building_missing_cost': del city['production']['cost']
        if fault == 'city_building_missing_built': del city['built_buildings']
        if fault == 'city_building_immediate': city['built_buildings'].append(checkpoint)
        if fault == 'city_production_identity': state['players'][0]['cities'][0]['id'] = 8193
    elif kind == 'train':
        city = next(c for c in economy['cities'] if c['id'] == int(unit))
        assert (city['x'], city['y']) == (int(x), int(y)), 'client must resolve exact training city'
        assert city['production']['kind'] == 'none'
        city['production'] = {'kind': 'unit', 'id': 1, 'type': checkpoint, 'progress100': 0, 'cost': 16}
    elif kind == 'build':
        assert checkpoint == 'BUILD_FARM'
        target = next(u for u in units if u['id'] == int(unit))
        assert (target['x'], target['y']) == (int(x), int(y)) and target['moves'] > 0
        state['diagnostics']['ai']['players'][0]['units'].append(dict(id=int(unit),
            mission=dict(type=33, data1=2, data2=-1, flags=0, push_turn=state['turn'])))
        build_orders[int(unit)] = (int(x), int(y))
        advance_build(int(unit))
    elif kind == 'end_turn':
        if fault != 'no_turn': state['turn'] += 1
        if fault == 'double_turn': state['turn'] += 1
        economy['policies']['culture100'] += 100
        if fault != 'no_restore':
            for u in units: u['moves'] = 120
        if fault == 'combat_end_death' and state['diagnostics']['combat']['last_event']:
            fight(63, 1012, 0, 1002, kills_defender=True)
        if fault.startswith('combat_multi_') and state['diagnostics']['combat']['last_event']:
            warrior = next(u for u in units if u['id'] == 1002)
            warrior['damage'] = max(0, warrior['damage'] - 5)  # actual engine-side pre-combat healing
            fight(63, 1013, 0, 1002, ranged=True, attack_damage=15)
            fight(63, 1014, 0, 1002, ranged=True, attack_damage=100 if fault == 'combat_multi_ranged_death' else 12)
            if fault != 'combat_multi_ranged_death':
                fight(63, 1012, 0, 1002, kills_defender=fault == 'combat_multi_death')
        if fault.startswith('combat_city'):
            city = state['diagnostics']['city_health']['cities'][0]
            if state['turn'] in (1, 3):
                if city['damage']: city_damage(city, max(0, city['damage']-5))
                fight_city(city, 17)
                fight_city(city, 21)
            city_damage(city, max(0, city['damage']-9))
            city['max_hp'] += 8  # A growing city's maximum HP is not a constant identity field.
        if economy['research']['type'] is not None:
            if fault != 'city_no_research_progress': economy['research']['progress100'] += 600
            if fault == 'city_research_changed': economy['research']['type'] = 'TECH_MINING'
            if fault == 'city_research_id_changed': economy['research']['id'] += 1
            if fault == 'city_progress_missing_on_turn': del economy['research']['progress100']
            if fault == 'city_regression': economy['research']['progress100'] = -1
        for city in economy['cities']:
            if city['production']['type'] is not None:
                if fault != 'city_no_building_progress': city['production']['progress100'] += 800
                if fault == 'city_building_changed': city['production']['type'] = 'BUILDING_SHRINE'
                if fault == 'city_building_id_changed': city['production']['id'] += 1
                if fault == 'city_lost_city': state['players'][0]['cities'] = []
                if fault == 'city_owner_changed': city['owner'] = 1
                if city['production']['kind'] == 'unit' and city['production']['progress100'] >= 1600:
                    unit_sequence = max([unit_sequence] + [u['id'] for u in units]) + 1
                    new_id = unit_sequence
                    units.append({'id': new_id, 'type': city['production']['type'], 'x': 5, 'y': 4, 'moves': 120})
                    city['production'] = {'kind': 'none', 'id': -1, 'type': None, 'progress100': None, 'cost': None}
        if fault in ('settler_cities', 'combat_settler_cities'):
            if economy['research']['type'] is not None and economy['research']['progress100'] >= economy['research']['cost'] * 100:
                economy['known_techs'].append(economy['research']['type'])
                economy['research'] = {'id': -1, 'type': None, 'progress100': None, 'cost': None}
            for city in economy['cities']:
                if city['production']['kind'] == 'building' and city['production']['progress100'] >= city['production']['cost'] * 100:
                    city['built_buildings'].append(city['production']['type'])
                    city['production'] = {'kind': 'none', 'id': -1, 'type': None, 'progress100': None, 'cost': None}
        for unit_id in list(build_orders):
            mission = next(u for u in state['diagnostics']['ai']['players'][0]['units'] if u['id'] == unit_id)['mission']
            if fault == 'worker_restore' and state['turn'] == mission['push_turn'] + 1:
                continue
            advance_build(unit_id)
        if fault in ('city_complete', 'city_lost_completion') and state['turn'] == 2:
            economy['known_techs'].append('TECH_POTTERY')
            economy['research'] = {'id': -1, 'type': None, 'progress100': None, 'cost': None}
            for city in economy['cities']:
                city['built_buildings'].append('BUILDING_MONUMENT')
                city['production'] = {'kind': 'none', 'id': -1, 'type': None, 'progress100': None, 'cost': None}
        if fault == 'city_lost_completion' and state['turn'] == 3:
            economy['known_techs'].clear()
        if fault == 'followup_complete':
            if state['turn'] in (2, 4):
                economy['known_techs'].append(economy['research']['type'])
                economy['research'] = {'id': -1, 'type': None, 'progress100': None, 'cost': None}
            if state['turn'] == 5:
                for city in economy['cities']:
                    city['built_buildings'].append('BUILDING_MONUMENT')
                    city['production'] = {'kind': 'none', 'id': -1, 'type': None, 'progress100': None, 'cost': None}
    if kind == 'checkpoint' and checkpoint == 'after_choices':
        if fault == 'city_checkpoint_research_change': economy['research']['type'] = 'TECH_MINING'
        if fault == 'city_checkpoint_progress': economy['research']['progress100'] += 1
        if fault == 'city_checkpoint_building_change': economy['cities'][0]['production']['type'] = 'BUILDING_SHRINE'
    if fault == 'city_missing_economy' and kind == 'found': del state['diagnostics']['economy']
    if fault == 'unit_disappeared' and kind == 'move': units.pop()
    emit(seq, 'ok', f'snap_step_{seq}.json')
sys.exit(2)
