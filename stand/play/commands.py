"""Human commands resolved strictly against the current player observation."""
from stand.bench import agent
from stand.play.view import selected_entity, production_choices, policy_choices

HELP = '''next / n                   select next own unit (all units, ID order)
select UNIT_ID / city ID    center on an own unit or city
move X Y / move e|w|ne|nw|se|sw   one adjacent hex; east/west and diagonals
skip / found               act with selected unit
continue_mission           execute the selected unit's saved movement order
research NUMBER|TECH_*      choose or replace research; progress is retained
production CITY_ID NUMBER|SYMBOL  choose building/unit/project/process
policy NUMBER|POLICY_*      adopt a listed policy or unlock a listed branch
attack PLAYER:UNIT_ID       melee against an adjacent visible enemy at war
ranged PLAYER:UNIT_ID       ranged attack against a visible enemy at war
promote NUMBER|PROMOTION_*  choose from the selected unit's real legal list
event_choice EVENT_ID CHOICE_ID  select a listed legal player event option
league_enact RESOLUTION_ID CHOICE_ID / league_repeal RESOLUTION_ID  propose to Congress
diplomacy_choice PLAYER_ID BUTTON_ID  answer the pending diplomatic request
end / end_turn             end turn after mandatory choices and unit orders
save                       save and close (x64; preserves the loaded layout)
reload                     save, reload it and keep playing in this client
quit / q                   clean close; x64 also retains a recovery save
help / ?                   controls; look refreshes the same observation'''


def parse(line, obs, selection):
    words = line.strip().split()
    if not words:
        return 'look', None
    op, *args = words
    op = {'n': 'next', 'q': 'quit', '?': 'help', 'end': 'end_turn'}.get(op.lower(), op.lower())
    dialogs=obs.get('choices',{}).get('diplomacy',[])
    if dialogs and op not in ('diplomacy_choice','help','look'):
        raise ValueError('answer the pending diplomacy choice before continuing or saving')
    if op=='diplomacy_choice' and len(args)==2:
        speaker,button=map(int,args)
        if not any(d['from']==speaker and any(o['id']==button for o in d['options']) for d in dialogs):
            raise ValueError('diplomacy choice outside current legal options')
        return 'action',dict(command=dict(type='diplomacy_choice',unit=-1,params=dict(from_player=speaker,choice=button)),reason=None)
    if op == 'ranged': op = 'ranged_attack'
    if op in ('next', 'quit', 'save', 'reload', 'help', 'look'):
        if args:
            raise ValueError(f'{op} takes no arguments')
        return op, None
    if op in ('select', 'city') and len(args) == 1:
        kind = 'units' if op == 'select' else 'cities'
        target = (kind, int(args[0]))
        if selected_entity(obs, target) is None:
            raise ValueError('select an observed own identity')
        return 'select', target
    if not obs['viewer']['can_issue_commands'] or obs['terminal']['state'] != 'alive':
        raise ValueError('player is inactive or terminal; save/quit remain available')

    def command(kind, unit=-1, **params):
        return 'action', dict(command=dict(type=kind, unit=unit, params=params), reason=None)

    def choice(token, values):
        if token.isdecimal():
            index = int(token) - 1
            if index < 0 or index >= len(values):
                raise ValueError('choice number is outside the displayed list')
            return values[index]
        if token not in values:
            raise ValueError('symbol is not in the current legal choices')
        return token

    economy = obs['own']['economy']['players'][0]
    if op in ('league_enact', 'league_repeal') and len(args) == (2 if op == 'league_enact' else 1):
        resolution = int(args[0]); option = int(args[1]) if len(args) == 2 else -1
        if not any(o['enact'] == (op == 'league_enact') and o['id'] == resolution and o['choice'] == option for league in obs['choices'].get('congress', []) for o in league['options']):
            raise ValueError('league proposal outside current legal options')
        return command(op, **(dict(resolution=resolution, choice=option) if op == 'league_enact' else dict(resolution=resolution)))
    if op == 'event_choice' and len(args) == 2:
        event, option = map(int, args)
        if not any(e['id'] == event and any(o['id'] == option for o in e['options']) for e in obs['choices'].get('events', [])):
            raise ValueError('event choice outside current legal options')
        return command('event_choice', event=event, choice=option)
    if op == 'research' and len(args) == 1:
        symbol = choice(args[0], sorted(obs['choices']['research']))
        if economy['research']['id'] != -1 and 'research_bank' not in economy:
            raise ValueError('R-H1-03: runtime cannot replace unfinished research; wait for completion')
        return command('research', tech=symbol)
    if op == 'production' and len(args) == 2:
        city = selected_entity(obs, ('cities', int(args[0])))
        if city is None:
            raise ValueError('production requires an observed own city ID')
        symbol = choice(args[1], production_choices(obs, city['id']))
        row = next(c for c in economy['cities'] if c['id'] == city['id'])
        if row['production']['kind'] != 'none' and 'production_bank' not in row:
            raise ValueError('R-H1-03: runtime cannot replace unfinished production; wait for completion')
        if symbol.startswith('BUILDING_'):
            return command('production', x=city['x'], y=city['y'], building=symbol)
        if symbol.startswith('UNIT_'):
            return command('train', x=city['x'], y=city['y'], unit_type=symbol)
        if 'promotions' in obs['choices']:
            for kind in ('project', 'process'):
                if symbol.startswith(kind.upper() + '_'):
                    return command(kind, x=city['x'], y=city['y'], **{kind: symbol})
        raise ValueError('R-H1-04: listed projects/processes have no runtime action')
    if op == 'policy' and len(args) == 1:
        symbol = choice(args[0], policy_choices(obs))
        if not symbol.startswith('POLICY_BRANCH_'):
            if 'promotions' in obs['choices']:
                return command('policy', policy=symbol)
            raise ValueError('R-H1-04: individual policies have no runtime action')
        return command('policy_branch', branch=symbol)
    if op == 'end_turn' and not args:
        reasons = agent.mandatory(obs)
        if reasons:
            raise ValueError('mandatory: ' + '; '.join(reasons))
        return command('end_turn')
    if op not in ('move', 'skip', 'found', 'continue_mission', 'attack', 'ranged_attack', 'promote'):
        raise ValueError('unknown command/arguments; type help')
    unit = selected_entity(obs, selection) if selection[0] == 'units' else None
    if unit is None:
        raise ValueError('select an own unit first')
    if op == 'continue_mission' and not args:
        order = next(r for r in obs['own']['details']['units'] if r['id']==unit['id'])
        if not order.get('can_continue_mission'):
            raise ValueError('selected unit has no executable saved movement order')
        return command(op, unit['id'])
    if op in ('move', 'found', 'attack', 'ranged_attack') and unit['moves'] <= 0:
        raise ValueError('selected unit has no movement')
    if op in ('skip', 'found') and not args:
        if op == 'found' and unit['type'] != 'UNIT_SETTLER':
            raise ValueError('found requires a Settler')
        return command(op, unit['id'])
    if op == 'move':
        odd = unit['y'] % 2
        directions = dict(e=(1, 0), w=(-1, 0), ne=(odd, 1), nw=(odd-1, 1),
                          se=(odd, -1), sw=(odd-1, -1))
        if len(args) == 1 and args[0].lower() in directions:
            dx, dy = directions[args[0].lower()]
            x, y = unit['x'] + dx, unit['y'] + dy
        elif len(args) == 2:
            x, y = map(int, args)
        else:
            raise ValueError('move X Y or move e|w|ne|nw|se|sw')
        if not (0 <= x < obs['map']['width'] and 0 <= y < obs['map']['height']):
            raise ValueError('target is outside the map (wrapping is unsupported)')
        if not agent.adjacent(unit, dict(x=x, y=y)):
            raise ValueError('runtime supports only one adjacent hex')
        # Old v2 recordings predate the R5 host's destination preflight.
        if 'details' not in obs['own'] and any((u['x'], u['y']) == (x, y) for u in obs['own']['units'] + obs['visible_units'] + obs['visible_cities']):
            raise ValueError('R-H1-05: occupied destinations can terminate the host; choose a free tile or explicit attack')
        return command('move', unit['id'], x=x, y=y)
    if op in ('attack', 'ranged_attack') and len(args) == 1:
        player, identity = map(int, args[0].split(':'))
        target = next((u for u in obs['visible_units'] if (u['owner'], u['id']) == (player, identity)), None)
        if target is None or not any(c['player'] == player and c['at_war'] for c in obs['contacts']):
            raise ValueError('attack requires an identified visible enemy at war')
        if op == 'attack' and not agent.adjacent(unit, target):
            raise ValueError('melee target must be adjacent')
        return command(op, unit['id'], x=target['x'], y=target['y'], target_player=player, target_unit=identity)
    if op == 'promote' and len(args) == 1:
        if 'promotions' in obs['choices']:
            options = next(row['promotions'] for row in obs['choices']['promotions'] if row['unit'] == unit['id'])
            token = {'shock': 'PROMOTION_SHOCK_1', 'drill': 'PROMOTION_DRILL_1'}.get(args[0], args[0])
            return command('promotion', unit['id'], promotion=choice(token, sorted(options)))
        symbol = {'shock': 'PROMOTION_SHOCK_1', 'drill': 'PROMOTION_DRILL_1'}.get(args[0], args[0])
        if symbol not in ('PROMOTION_SHOCK_1', 'PROMOTION_DRILL_1') or not unit['promotion_ready'] or symbol in unit['promotions']:
            raise ValueError('promotion is not supported, not ready, or already owned')
        return command('promote', unit['id'], promotion=symbol)
    raise ValueError('wrong arguments; type help')
