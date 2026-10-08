"""Deterministic player_v1-only agent. No files, network, DB or host feedback input.

One JSON request per stdin line: observation content and the constant command schemas.
One JSON response: command, or null with a stuck reason. A host refusal ends the episode;
the caller must never silently retry, skip, or replace a refused command.
"""
import json
import sys


class BoundaryBlocked(ValueError):
    """Valid player_v1 data cannot cross the narrower B1 input contract."""


COMMANDS = [
    {"type": "found", "unit": "own_unit_id", "params": {}},
    {"type": "move", "unit": "own_unit_id", "params": {"x": "integer", "y": "integer"}},
    {"type": "skip", "unit": "own_unit_id", "params": {}},
    {"type": "research", "unit": -1, "params": {"tech": "TECH_*"}},
    {"type": "production", "unit": -1,
     "params": {"x": "integer", "y": "integer", "building": "BUILDING_*"}},
    {"type": "policy_branch", "unit": -1, "params": {"branch": "POLICY_BRANCH_*"}},
    {"type": "end_turn", "unit": -1, "params": {}},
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
    check_shape(obs, SHAPE)
    player = obs['viewer']['player']
    economy = obs['own']['economy']
    if obs['version'] != 1 or obs['turn'] < 0 or player != 0 or economy['version'] != 1:
        raise ValueError('B1 requires player_v1 for player 0')
    if len(economy['players']) != 1 or economy['players'][0]['id'] != player:
        raise ValueError('foreign economy')
    cities = {(c['id'], c['x'], c['y']) for c in obs['own']['cities']}
    rows = economy['players'][0]['cities']
    if any(c['owner'] != player for c in rows) or cities != {(c['id'], c['x'], c['y']) for c in rows}:
        raise ValueError('foreign or mismatched city economy')
    visible = set()
    known = {player, -1, None} | {c['player'] for c in obs['contacts']}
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
    if obs['contacts'] or obs['visible_units'] or obs['visible_cities'] or any(
            p['owner'] not in (None, -1, 0) for p in obs['plots']):
        raise BoundaryBlocked('foreign identities: full player_v1 visibility allowance needs clarification')
    return (json.dumps(dict(observation=obs, allowed_commands=COMMANDS), sort_keys=True) + '\n').encode()


def mandatory(obs):
    """Reasons that prohibit end_turn; never substitute a made-up choice."""
    economy = obs['own']['economy']['players'][0]
    reasons = []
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


def decide(obs):
    validate_observation(obs)
    def command(kind, unit=-1, **params):
        return dict(command=dict(type=kind, unit=unit, params=params), reason=None)

    if not obs['viewer']['can_issue_commands']:
        return dict(command=None, reason='R-B1-03: inactive or defeated; player_v1 has no terminal status')
    units = sorted(obs['own']['units'], key=lambda u: u['id'])
    if not obs['own']['cities']:
        for unit in units:
            if unit['type'] == 'UNIT_SETTLER' and unit['moves'] > 0:
                return command('found', unit['id'])
    economy = obs['own']['economy']['players'][0]
    policy = economy['policies']
    if economy['blocking_type'] == 0:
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
    for unit in units:
        if unit['moves'] <= 0:
            continue
        candidates = [p for p in plots if adjacent(unit, p) and (p['x'], p['y']) not in occupied]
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
