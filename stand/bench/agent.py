"""Deterministic player_v1-only agent. No files, network, DB or host feedback input.

One JSON request per stdin line: observation content and the constant command schemas.
One JSON response: command, or null with a stuck reason. A host refusal ends the episode;
the caller must never silently retry, skip, or replace a refused command.

B5, civ5-plan.md mandate section 8f: only for mandatory blocking_type=9, visit
own units by ID and submit `promotion` with the first listed legal promotion of
the first promotion_ready unit with a non-empty list. Other rules are unchanged.
"""
import json
import sys


COMMANDS = [
    {"type": "diplomacy_choice", "unit": -1, "params": {"from_player": "integer", "choice": "integer"}},
    {"type": "league_enact", "unit": -1, "params": {"resolution": "integer", "choice": "integer"}},
    {"type": "league_repeal", "unit": -1, "params": {"resolution": "integer"}},
    {"type": "event_choice", "unit": -1, "params": {"event": "integer", "choice": "integer"}},
    {"type": "found", "unit": "own_unit_id", "params": {}},
    {"type": "move", "unit": "own_unit_id", "params": {"x": "integer", "y": "integer"}},
    {"type": "skip", "unit": "own_unit_id", "params": {}},
    {"type": "continue_mission", "unit": "own_unit_id", "params": {}},
    {"type": "research", "unit": -1, "params": {"tech": "TECH_*"}},
    {"type": "production", "unit": -1,
     "params": {"x": "integer", "y": "integer", "building": "BUILDING_*"}},
    {"type": "train", "unit": -1,
     "params": {"x": "integer", "y": "integer", "unit_type": "UNIT_*"}},
    {"type": "policy_branch", "unit": -1, "params": {"branch": "POLICY_BRANCH_*"}},
    {"type": "attack", "unit": "own_unit_id", "params": {
        "x": "integer", "y": "integer", "target_player": "visible_enemy_player", "target_unit": "visible_enemy_unit_id"}},
    {"type": "promote", "unit": "own_unit_id", "params": {"promotion": "PROMOTION_SHOCK_1|PROMOTION_DRILL_1"}},
    {"type": "end_turn", "unit": -1, "params": {}},
    {"type": "policy", "unit": -1, "params": {"policy": "POLICY_*"}},
    {"type": "project", "unit": -1, "params": {"x": "integer", "y": "integer", "project": "PROJECT_*"}},
    {"type": "process", "unit": -1, "params": {"x": "integer", "y": "integer", "process": "PROCESS_*"}},
    {"type": "promotion", "unit": "own_unit_id", "params": {"promotion": "PROMOTION_*"}},
    {"type": "ranged_attack", "unit": "own_unit_id", "params": {"x": "integer", "y": "integer", "target_player": "visible_enemy_player", "target_unit": "visible_enemy_unit_id"}},
]

# Exact player_v1 keys/types, from runtime/src/observation.rs. Nullable != absent.
RESEARCH = dict(id=int, type=(str, type(None)), progress100=(int, type(None)), cost=(int, type(None)))
CITY = dict(id=int, x=int, y=int, name=str, pop=int, damage=int, max_hp=int)
UNIT = dict(id=int, type=str, x=int, y=int, damage=int, max_hp=int)
SHAPE = dict(
    version=int, turn=int, viewer=dict(player=int, team=int, can_issue_commands=bool),
    map=dict(width=int, height=int),
    own=dict(
        units=[dict(UNIT, moves=int, experience100=int, level=int, promotion_ready=bool, promotions=[str])],
        cities=[CITY],
        economy=dict(version=int, players=[dict(
            id=int, blocking_type=int, research=RESEARCH, known_techs=[str],
            policies=dict(version=int, culture100=int, next_cost=int, free=int, owned=[str],
                          branches=[dict(id=int, type=str, opener=(str, type(None)), unlocked=bool)]),
            cities=[dict(id=int, owner=int, x=int, y=int,
                         production=dict(RESEARCH, kind=str), built_buildings=[str])])])),
    contacts=[dict(player=int, team=int, at_war=bool)],
    plots=[dict(x=int, y=int, visible=bool, owner=(int, type(None)), improvement=int, route=int,
                current=(dict(plot_type=int, terrain=int, feature=int, resource=int,
                              improvement_pillaged=bool, route_pillaged=bool), type(None)))],
    visible_units=[dict(UNIT, owner=(int, type(None)))],
    visible_cities=[dict(CITY, owner=(int, type(None)))],
)
SHAPE_V2_LEGACY = dict(SHAPE,
    choices=dict(research=[str], policy_branches=[str], policies=[str], production=[dict(
        city=int, buildings=[str], units=[str], projects=[str], processes=[str])]),
    mandatory=dict(research=bool, production=[int], policy=bool, blocking_type=int),
    terminal=dict(state=str, reason=dict(alive=bool, observer=bool, game_state=int,
                                       winner_team=int, victory=(str, type(None)))))
DETAILS = dict(version=int, player=int,
    units=[dict(id=int, activity=int, automated=bool,
                mission=(dict(type=int, data1=int, data2=int, flags=int, push_turn=int), type(None)))],
    cities=[dict(id=int, food100=int, growth_threshold=int, growth_turns=int,
                 yields=[dict(type=str, rate100=int)])],
    economy=dict(treasury100=int, gross_income100=int, expenses=int, net_income100=int,
                 happiness=int, unhappiness=int, excess_happiness=int))
PLOT_SYMBOLS = dict(terrain=str, feature=(str, type(None)), resource=(str, type(None)), improvement=(str, type(None)))
RIVER_EDGES = dict(east=bool, southeast=bool, southwest=bool)
CITY_NEEDS = dict.fromkeys(('city', 'total', 'local_happiness', 'occupation', 'empire', 'distress', 'poverty',
    'illiteracy', 'boredom', 'isolation', 'religious_unrest', 'pillaged_tiles', 'famine', 'buildings', 'specialists'), int)
CITIZEN_NEEDS = dict(happiness=int, unhappiness=int, raw_ratio_percent=int, cities=[CITY_NEEDS])


def details_shape(details):
    shape = (dict(DETAILS, economy=dict(DETAILS['economy'], citizen_needs=CITIZEN_NEEDS))
             if 'citizen_needs' in details.get('economy', {}) else DETAILS)
    if any('needs_order' in unit for unit in details['units']):
        shape = dict(shape, units=[dict(DETAILS['units'][0], needs_order=bool, can_continue_mission=bool)])
    return shape


def validate_citizen_needs(details):
    needs = details['economy'].get('citizen_needs')
    if needs is None:
        return
    if ([c['city'] for c in needs['cities']] != [c['id'] for c in details['cities']]
            or needs['happiness'] != sum(c['local_happiness'] for c in needs['cities'])
            or needs['unhappiness'] != sum(c['total'] for c in needs['cities'])
            or needs['raw_ratio_percent'] != needs['happiness'] * 100 // max(1, needs['unhappiness']) // 2
            or any(c['total'] < 0 or c['local_happiness'] < 0 for c in needs['cities'])):
        raise ValueError('citizen needs roster or native totals disagree')
SHAPE_V2 = dict(SHAPE_V2_LEGACY, own=dict(SHAPE['own'], details=DETAILS),
    plots=[dict(SHAPE['plots'][0], current=(dict(SHAPE['plots'][0]['current'][0], symbols=PLOT_SYMBOLS), type(None)))])
STORED_PROGRESS = dict(id=int, type=str, progress100=int)
ECONOMY_RETAINED = dict(SHAPE['own']['economy']['players'][0], research_bank=[STORED_PROGRESS],
    cities=[dict(SHAPE['own']['economy']['players'][0]['cities'][0], production_bank=[STORED_PROGRESS])])
SHAPE_V2_RETAINED = dict(SHAPE_V2, own=dict(SHAPE_V2['own'], economy=dict(version=int, players=[ECONOMY_RETAINED])))
ECONOMY_ACTIONS = dict(ECONOMY_RETAINED, project_counts=[dict(id=int, type=str, count=int)],
    policies=dict(ECONOMY_RETAINED['policies'], finishers=[dict(type=str, policies=[str])]))
SHAPE_V2_ACTIONS = dict(SHAPE_V2_RETAINED, own=dict(SHAPE_V2_RETAINED['own'], economy=dict(version=int, players=[ECONOMY_ACTIONS])),
    choices=dict(SHAPE_V2_RETAINED['choices'], promotions=[dict(unit=int, promotions=[str])]))
EVENT_TEXT = dict(id=int, type=str, description_key=(str, type(None)), description=(str, type(None)), help_key=(str, type(None)), help=(str, type(None)))
EVENT = dict(EVENT_TEXT, options=[EVENT_TEXT])
SHAPE_V2_EVENTS = dict(SHAPE_V2_ACTIONS, choices=dict(SHAPE_V2_ACTIONS['choices'], events=[EVENT]))
LEAGUE_OPTION = dict(id=int, choice=int, enact=bool, type=str, description=str, choice_text=str, help=str)
SHAPE_V2_CONGRESS = dict(SHAPE_V2_EVENTS, choices=dict(SHAPE_V2_EVENTS['choices'], congress=[dict(id=int, remaining=int, can_propose=bool, options=[LEAGUE_OPTION])]))
DIALOG = dict(**{'from':int}, state=int, message=str, options=[dict(id=int,text_key=str,text=str)])
SHAPE_V2_DIPLOMACY = dict(SHAPE_V2_CONGRESS, choices=dict(SHAPE_V2_CONGRESS['choices'], diplomacy=[DIALOG]))


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate key: {key}')
        result[key] = value
    return result


def check_shape(value, shape, path='observation'):
    if isinstance(shape, tuple):
        if value is None and type(None) in shape:
            return
        shape = shape[0]
    if isinstance(shape, dict):
        if not isinstance(value, dict) or value.keys() != shape.keys():
            raise ValueError(f'{path}: keys differ from player_v1 allowlist')
        for key in shape:
            check_shape(value[key], shape[key], f'{path}.{key}')
    elif isinstance(shape, list):
        if not isinstance(value, list):
            raise ValueError(f'{path}: expected array')
        for entry in value:
            check_shape(entry, shape[0], path + '[]')
    elif type(value) is not shape:
        raise ValueError(f'{path}: wrong type')


def validate_observation(obs):
    retained = any('research_bank' in p for p in obs.get('own', {}).get('economy', {}).get('players', []))
    shape = (SHAPE_V2_DIPLOMACY if 'diplomacy' in obs.get('choices', {}) else SHAPE_V2_CONGRESS if 'congress' in obs.get('choices', {}) else SHAPE_V2_EVENTS if 'events' in obs.get('choices', {}) else SHAPE_V2_ACTIONS if 'promotions' in obs.get('choices', {}) else SHAPE_V2_RETAINED if retained else SHAPE_V2 if 'details' in obs.get('own', {}) else SHAPE_V2_LEGACY) if obs.get('version') == 2 else SHAPE
    if obs.get('version') == 2 and any('river_edges' in (p.get('current') or {}) for p in obs.get('plots', [])):
        shape = dict(shape, plots=[dict(shape['plots'][0], current=(dict(shape['plots'][0]['current'][0], river_edges=RIVER_EDGES), type(None)))])
    if obs.get('version') == 2 and 'details' in obs.get('own', {}):
        shape = dict(shape, own=dict(shape['own'], details=details_shape(obs['own']['details'])))
    check_shape(obs, shape)
    if 'details' in obs.get('own', {}):
        validate_citizen_needs(obs['own']['details'])
        for order in obs['own']['details']['units']:
            if order.get('can_continue_mission') and order['mission'] is None:
                raise ValueError('native mission readiness requires a saved mission')
    player = obs['viewer']['player']
    economy = obs['own']['economy']
    if obs['version'] not in (1, 2) or obs['turn'] < 0 or player != 0 or economy['version'] != 1:
        raise ValueError('B1 requires player_v1 for player 0')
    if len(economy['players']) != 1 or economy['players'][0]['id'] != player:
        raise ValueError('foreign economy')
    cities = {(c['id'], c['x'], c['y']) for c in obs['own']['cities']}
    rows = economy['players'][0]['cities']
    if any(c['owner'] != player for c in rows) or cities != {(c['id'], c['x'], c['y']) for c in rows}:
        raise ValueError('foreign or mismatched city economy')
    if obs['version'] == 2:
        ids = {c['id'] for c in obs['own']['cities']}
        choices = obs['choices']['production']
        if (len(choices) != len(ids) or {c['city'] for c in choices} != ids
                or not set(obs['mandatory']['production']) <= ids):
            raise ValueError('foreign or missing city choices')
        if obs['terminal']['state'] not in ('alive', 'defeated', 'victory', 'observer'):
            raise ValueError('unknown terminal state')
        if 'details' in obs['own']:
            details = obs['own']['details']
            if details['version'] != 1 or details['player'] != player:
                raise ValueError('foreign display economy')
            for kind in ('units', 'cities'):
                if (len(details[kind]) != len(obs['own'][kind])
                        or {e['id'] for e in details[kind]} != {e['id'] for e in obs['own'][kind]}):
                    raise ValueError('foreign or missing display entity')
        if 'promotions' in obs['choices']:
            rows = obs['choices']['promotions']
            if len(rows) != len(obs['own']['units']) or {r['unit'] for r in rows} != {u['id'] for u in obs['own']['units']}:
                raise ValueError('foreign or missing promotion unit')
        for rows in [obs['choices'].get('events', [])] + [e['options'] for e in obs['choices'].get('events', [])]:
            if len({r['id'] for r in rows}) != len(rows) or any(r['id'] < 0 or not r['type'] for r in rows):
                raise ValueError('invalid/duplicate event identity')
        leagues = obs['choices'].get('congress', [])
        if len(leagues) > 1 or any(l['id'] < 0 or l['remaining'] < 0 or not l['can_propose'] and l['options'] for l in leagues):
            raise ValueError('invalid league or proposal budget')
        for league in leagues:
            keys = [(o['enact'], o['id'], o['choice']) for o in league['options']]
            if len(keys) != len(set(keys)) or any(o['id'] < 0 or o['choice'] < -1 or not o['type'].startswith('RESOLUTION_') or not o['enact'] and o['choice'] != -1 for o in league['options']):
                raise ValueError('invalid/duplicate league options')
    visible = set()
    known = {player, -1, None} | {c['player'] for c in obs['contacts']}
    dialogs = obs.get('choices',{}).get('diplomacy',[])
    if len(dialogs)>1 or any(d['from'] not in known-{player,-1,None} or d['state'] not in (0,4,12,13,28,30,41) or not d['message'] or [o['id'] for o in d['options']] not in ([[0,1]] if d['state']==41 else [[1,2,3,4]] if d['state']==30 else [[1,2]] if d['state']==28 else [[1],[1,2]] if d['state']==13 else [[0],[0,1,2]] if d['state']==4 else [[0]]) or any(not o['text_key'].startswith('TXT_KEY_') or not o['text'] for o in d['options']) for d in dialogs):
        raise ValueError('invalid mandatory diplomacy dialog')
    for plot in obs['plots']:
        if plot['visible'] != (plot['current'] is not None) or plot['owner'] not in known:
            raise ValueError('hidden current plot data or unknown owner')
        if plot['visible']:
            visible.add((plot['x'], plot['y']))
    for entity in obs['visible_units'] + obs['visible_cities']:
        if (entity['x'], entity['y']) not in visible or entity['owner'] not in known - {player, -1}:
            raise ValueError('hidden foreign entity')


def request_bytes(obs):
    """Called before spawning the agent, never with a snapshot or an audit."""
    validate_observation(obs)
    return (json.dumps(dict(observation=obs, allowed_commands=COMMANDS), sort_keys=True) + '\n').encode()


def mandatory(obs):
    """Reasons that prohibit end_turn; never substitute a made-up choice."""
    economy = obs['own']['economy']['players'][0]
    reasons = []
    if obs['version'] == 2:
        required = obs['mandatory']
        if required['research']: reasons.append('research required')
        if required['production']: reasons.append('production required')
        if required['policy']: reasons.append('policy required')
        if required['blocking_type'] != -1:
            reasons.append(f"end_turn blocking_type={required['blocking_type']}")
        return reasons
    if obs['own']['cities'] and economy['research']['id'] == -1:
        reasons.append('R-B1-02: research choices absent from player_v1')
    if any(c['production']['kind'] == 'none' for c in economy['cities']):
        reasons.append('R-B1-02: production choices absent from player_v1')
    if economy['blocking_type'] != -1:
        reasons.append(f"end_turn blocking_type={economy['blocking_type']}")
    return reasons


def adjacent(a, b):
    # CvGameCoreUtils::plotDistance, non-wrapping tiny_map odd-r coordinates.
    dx = (b['x'] - b['y'] // 2) - (a['x'] - a['y'] // 2)
    dy = b['y'] - a['y']
    return (abs(dx) + abs(dy) + abs(dx + dy)) == 2


def decide(obs, *, legal_moves=None):
    validate_observation(obs)
    def command(kind, unit=-1, **params):
        return dict(command=dict(type=kind, unit=unit, params=params), reason=None)

    if obs['version'] == 2 and obs['terminal']['state'] != 'alive':
        return dict(command=None, reason='terminal: ' + obs['terminal']['state'])
    dialogs = obs.get('choices', {}).get('diplomacy', [])
    if dialogs:
        return command('diplomacy_choice', from_player=dialogs[0]['from'], choice=min(o['id'] for o in dialogs[0]['options']))
    if not obs['viewer']['can_issue_commands']:
        return dict(command=None, reason='R-B1-03: inactive or defeated; player_v1 has no terminal status')
    units = sorted(obs['own']['units'], key=lambda u: u['id'])
    if not obs['own']['cities']:
        for unit in units:
            if unit['type'] == 'UNIT_SETTLER' and unit['moves'] > 0:
                return command('found', unit['id'])
    economy = obs['own']['economy']['players'][0]
    policy = economy['policies']
    if obs['version'] == 2:
        choices, required = obs['choices'], obs['mandatory']
        if required['research'] and choices['research']:
            return command('research', tech=min(choices['research']))
        for city_id in sorted(required['production']):
            city = next(c for c in obs['own']['cities'] if c['id'] == city_id)
            options = next(c for c in choices['production'] if c['city'] == city_id)
            if options['buildings']:
                return command('production', x=city['x'], y=city['y'], building=min(options['buildings']))
            if options['units']:
                return command('train', x=city['x'], y=city['y'], unit_type=min(options['units']))
        if required['policy'] and choices['policy_branches']:
            return command('policy_branch', branch=min(choices['policy_branches']))
        if required['blocking_type'] == 26:
            for event in choices.get('events', []):
                if event['options']:
                    return command('event_choice', event=event['id'], choice=event['options'][0]['id'])
        if required['blocking_type'] == 9:
            for unit in units:
                options = next((r['promotions'] for r in choices.get('promotions', []) if r['unit'] == unit['id']), [])
                if unit['promotion_ready'] and options:
                    return command('promotion', unit['id'], promotion=options[0])
    if obs['version'] == 1 and economy['blocking_type'] == 0:
        branches = [b['type'] for b in policy['branches'] if not b['unlocked'] and b['opener']
                    and b['opener'] not in policy['owned']]
        if branches and (policy['free'] > 0 or policy['culture100'] // 100 >= policy['next_cost']):
            return command('policy_branch', branch=min(branches))
        return dict(command=None, reason='R-B1-02: no observed affordable policy branch')
    reasons = mandatory(obs)
    # Unit-order blockers can be addressed by move/skip below; other choices must be explicit.
    if reasons and (len(reasons) > 1 or economy['blocking_type'] not in (3, 8)):
        return dict(command=None, reason='; '.join(reasons))
    plots = [p for p in obs['plots'] if p['visible'] and p['current']['plot_type'] in (1, 2)]
    occupied = {(u['x'], u['y']) for u in units + obs['visible_units']} | {
        (c['x'], c['y']) for c in obs['visible_cities']}
    revealed = {(p['x'], p['y']) for p in obs['plots']}
    orders = {u['id']: u for u in obs['own'].get('details', {}).get('units', [])}
    for unit in units:
        order = orders.get(unit['id'], {})
        if order.get('can_continue_mission'):
            return command('continue_mission', unit['id'])
        if order.get('needs_order') is False:
            continue
        if unit['moves'] <= 0:
            continue
        candidates = [p for p in plots if adjacent(unit, p) and (p['x'], p['y']) not in occupied]
        if legal_moves is not None:
            candidates = [p for p in candidates if (unit['id'], p['x'], p['y']) in legal_moves]
        if candidates:
            # Prefer the edge of revealed territory, then stable coordinates. No route prediction.
            def rank(p):
                neighbours = [dict(x=x, y=y) for x in range(p['x'] - 1, p['x'] + 2)
                              for y in range(p['y'] - 1, p['y'] + 2)
                              if 0 <= x < obs['map']['width'] and 0 <= y < obs['map']['height']]
                frontier = sum(adjacent(p, n) and (n['x'], n['y']) not in revealed for n in neighbours)
                return (-frontier, p['y'], p['x'])
            target = min(candidates, key=rank)
            return command('move', unit['id'], x=target['x'], y=target['y'])
        return command('skip', unit['id'])
    if reasons:
        return dict(command=None, reason='; '.join(reasons))
    return command('end_turn')


def main():
    for line in sys.stdin:
        try:
            request = json.loads(line, object_pairs_hook=unique_object)
            if set(request) != {'observation', 'allowed_commands'} or request['allowed_commands'] != COMMANDS:
                raise ValueError('agent accepts only observation and fixed command schemas')
            response = decide(request['observation'])
        except (ValueError, TypeError, KeyError) as error:
            response = dict(command=None, reason=str(error))
        print(json.dumps(response, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
