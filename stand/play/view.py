"""Player observation -> terminal text. No world/diagnostic/database state input."""
import re
import sqlite3
from contextlib import closing

from stand.bench import agent


def plain(value):
    # Engine text is data, never terminal escape sequences.
    return ''.join(c if c.isprintable() else ' ' for c in str(value))


class Names:
    def __init__(self, path=None):
        self.text = {}
        if path is not None:
            with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as db:
                self.text = dict(db.execute('SELECT Tag, Text FROM Language_en_US'))

    def __call__(self, symbol):
        if symbol is None:
            return 'none'
        keys = [symbol] if symbol.startswith('TXT_KEY_') else ['TXT_KEY_' + symbol]
        if symbol.startswith('TECH_'):
            keys.append('TXT_KEY_' + symbol + '_TITLE')
        if symbol.startswith('BUILDING_'):
            keys.append('TXT_KEY_' + symbol + '_DESC')
            keys.append('TXT_KEY_' + symbol.removeprefix('BUILDING_'))
        text = next((self.text[k] for k in keys if k in self.text), symbol)
        # Only presentation tags are removed; arguments/plurals remain literal.
        return plain(re.sub(r'\[(?:/?COLOR[^\]]*|ENDCOLOR|NEWLINE|ICON_[^\]]*)\]', ' ', text))


def selected_entity(obs, selection):
    kind, identity = selection
    return next((u for u in obs['own'][kind] if u['id'] == identity), None)


def select_default(obs, selection=('units', None)):
    if selected_entity(obs, selection):
        return selection
    for kind in ('units', 'cities'):
        if obs['own'][kind]:
            return kind, min(obs['own'][kind], key=lambda u: u['id'])['id']
    return 'units', None


def production_choices(obs, city):
    row = next(c for c in obs['choices']['production'] if c['city'] == city)
    return sorted(row['buildings']) + sorted(row['units']) + sorted(row['projects']) + sorted(row['processes'])


def policy_choices(obs):
    return sorted(obs['choices']['policy_branches']) + sorted(obs['choices']['policies'])


ACTIVITY = ('awake', 'hold(skip)', 'sleep/fortify', 'heal', 'sentry', 'intercept', 'mission')  # CvEnums.h ActivityTypes


def order_text(order, unit):
    """Human/model-readable unit orders; says whether the unit still needs an order this turn (probe round 2 lesson)."""
    activity = ACTIVITY[order['activity']] if 0 <= order['activity'] < len(ACTIVITY) else f"activity={order['activity']}"
    needs = order.get('needs_order', order['activity'] == 0 and not order['automated'] and order['mission'] is None and unit['moves'] > 0)
    mission = '' if order['mission'] is None else f" mission={order['mission']['type']}"
    resume = ' continue_mission=available' if order.get('can_continue_mission') else ''
    return f"{activity}{' automated' if order['automated'] else ''}{mission}{resume} needs_order={'yes' if needs else 'no'}"


def render(obs, selection, names):
    agent.validate_observation(obs)
    if obs['version'] != 2:
        raise ValueError('H1 requires player_v1 version 2')
    selected = selected_entity(obs, selection)
    lines = [f"Turn {obs['turn']} | player {obs['viewer']['player']} | {obs['terminal']['state']} | "
             f"commands {'ready' if obs['viewer']['can_issue_commands'] else 'inactive'}"]
    center = (selected['x'], selected['y']) if selected else (0, 0)
    plots = {(p['x'], p['y']): p for p in obs['plots']}
    units = {(u['x'], u['y']) for u in obs['own']['units']}
    foreign = {(u['x'], u['y']) for u in obs['visible_units']}
    cities = {(c['x'], c['y']) for c in obs['own']['cities']}
    foreign_cities = {(c['x'], c['y']) for c in obs['visible_cities']}
    glyphs = {}

    def symbol(layer, value):
        if value is None:
            return '?'
        if value == -1:
            return '.'
        table = glyphs.setdefault(layer, {})
        if value not in table:
            table[value] = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'[len(table) % 62]
        return table[value]

    xs = range(max(0, center[0] - 3), min(obs['map']['width'], center[0] + 4))
    ys = reversed(range(max(0, center[1] - 3), min(obs['map']['height'], center[1] + 4)))
    lines += [f'Map around {center}; > selection, each cell = T P F R I O U C',
              '     ' + ''.join(f'{x:^10}' for x in xs)]
    for y in ys:
        cells = []
        for x in xs:
            p = plots.get((x, y))
            if p is None:
                cell = '????????'
            else:
                c = p['current']
                cell = ''.join(symbol(k, c[v]) for k, v in [('terrain', 'terrain'), ('plot', 'plot_type'),
                    ('feature', 'feature'), ('resource', 'resource')]) if c else '~~~~'
                cell += symbol('improvement', p['improvement']) + symbol('owner', p['owner'])
                cell += 'B' if (x, y) in units & foreign else 'U' if (x, y) in units else 'u' if (x, y) in foreign else '.'
                cell += 'C' if (x, y) in cities else 'c' if (x, y) in foreign_cities else '.'
            cells.append(('>' if (x, y) == center else ' ') + cell + ' ')
        lines.append(f'{y:>3} ' + (' ' if y % 2 else '') + ''.join(cells))
    lines += ['Legend: ? unknown; ~ fog/current unavailable; . none; U/u own/foreign unit; B both; C/c own/foreign city.']
    for layer, values in glyphs.items():
        labels = {p['current'][layer]: p['current']['symbols'][layer] for p in plots.values()
                  if p['current'] and 'symbols' in p['current']} if layer in ('terrain', 'feature', 'resource') else {}
        if layer == 'plot':
            labels = {0: 'mountain', 1: 'hills', 2: 'land', 3: 'ocean'}
        lines.append(layer + ': ' + ', '.join(f'{g}=ID {value}' + (f' [{plain(labels[value])}]' if labels.get(value) else '')
                                             for value, g in values.items()))
    if center in plots:
        lines.append('Selected plot (observed IDs): ' + plain(plots[center]))
    rivers = [(p['x'], p['y'], p['current']['river_edges']) for p in plots.values()
              if p['current'] and 'river_edges' in p['current'] and p['x'] in xs
              and max(0, center[1] - 3) <= p['y'] < min(obs['map']['height'], center[1] + 4)]
    if rivers:
        lines.append('Visible river edges (E/SE/SW): ' + '; '.join(
            f'({x},{y})=' + '/'.join(label for key, label in (('east', 'E'), ('southeast', 'SE'), ('southwest', 'SW')) if edges[key])
            for x, y, edges in rivers if any(edges.values())) + ' (unlisted visible edges: none; fog: unknown)')

    def progress(row):
        return f"{names(row['type'])} [{row['type'] or '-'}] " + (
            f"{row['progress100'] / 100:g}/{row['cost']}" if row['progress100'] is not None else 'idle')

    details = obs['own'].get('details')
    orders = {u['id']: u for u in details['units']} if details else {}
    city_details = {c['id']: c for c in details['cities']} if details else {}
    lines.append('Own units (moves in 1/60 points):' if details else 'Own units (moves in 1/60 points; orders unavailable in player_v1 v2):')
    for u in sorted(obs['own']['units'], key=lambda u: u['id']):
        lines.append(f" {'>' if selection == ('units', u['id']) else ' '} {u['id']} {names(u['type'])} [{u['type']}] "
                     f"({u['x']},{u['y']}) moves={u['moves']}/60 HP={u['max_hp']-u['damage']}/{u['max_hp']} "
                     f"level={u['level']} promote={'ready' if u['promotion_ready'] else 'no'} orders="
                     + (order_text(orders[u['id']], u) if details else '?'))
    economy = obs['own']['economy']['players'][0]
    lines.append('Own cities:')
    for c in sorted(obs['own']['cities'], key=lambda c: c['id']):
        row = next(e for e in economy['cities'] if e['id'] == c['id'])
        food = city_details.get(c['id'])
        growth = (f"food={food['food100']/100:g}/{food['growth_threshold']} growth turns={food['growth_turns']} "
                  + 'yields: ' + ', '.join(f"{y['type']}={y['rate100']/100:g}" for y in food['yields'])) if food else 'growth=? (not exposed)'
        lines.append(f" {'>' if selection == ('cities', c['id']) else ' '} {c['id']} {names(c['name'])} "
                     f"({c['x']},{c['y']}) pop={c['pop']} production={progress(row['production'])} {growth}")
    policies = economy['policies']
    display_economy = 'gold/income/yields/happiness unavailable in player_v1 v2.'
    if details:
        e = details['economy']
        display_economy = (f"gold={e['treasury100']/100:g} gross income={e['gross_income100']/100:g} expenses={e['expenses']} "
                           f"net={e['net_income100']/100:g} global happiness={e['happiness']} global unhappiness={e['unhappiness']} "
                           f"VP happiness ratio={e['excess_happiness']}% (unhappy below 50%)")
        if 'citizen_needs' in e:
            needs = e['citizen_needs']
            display_economy += (f"; citizen needs happiness={needs['happiness']} unhappiness={needs['unhappiness']} "
                                f"raw ratio={needs['raw_ratio_percent']}%")
    lines += [f"Economy: culture={policies['culture100']/100:g} next policy={policies['next_cost']} free={policies['free']}; " + display_economy,
              'Research: ' + progress(economy['research']),
              'Known techs: ' + ', '.join(names(t) for t in economy['known_techs']),
              'Owned policies: ' + ', '.join(names(t) for t in policies['owned']),
              'Mandatory: ' + ('; '.join(agent.mandatory(obs)) or 'none')]
    if details and 'citizen_needs' in details['economy']:
        for city in details['economy']['citizen_needs']['cities']:
            lines.append(f"City {city['city']} native unhappiness: "
                         + ', '.join(f'{key}={value}' for key, value in city.items() if key != 'city')
                         + ' (components before population cap; total uses VP rules)')

    def choices(label, values):
        lines.append(label + ': ' + ('; '.join(f'{i}={names(s)} [{s}]' for i, s in enumerate(values, 1)) or '(none)'))

    choices('research choices', sorted(obs['choices']['research']))
    for dialog in obs['choices'].get('diplomacy', []):
        lines.append(f"Mandatory diplomacy from player {dialog['from']} (state {dialog['state']}): {plain(dialog['message'])}")
        for option in dialog['options']:
            lines.append(f"  diplomacy_choice {dialog['from']} {option['id']}: {plain(option['text'])}")
    for league in obs['choices'].get('congress', []):
        lines.append(f"Congress {league['id']}: {league['remaining']} mandatory proposal(s)")
        for option in league['options']:
            command = f"league_enact {option['id']} {option['choice']}" if option['enact'] else f"league_repeal {option['id']}"
            lines.append(f"  {command}: {plain(option['description'])} / {plain(option['choice_text'])} — {plain(option['help'])}")
    for event in obs['choices'].get('events', []):
        lines.append(f"Event {event['id']} [{event['type']}]: {plain(event['description'])} — {plain(event['help'])}")
        for option in event['options']:
            lines.append(f"  event_choice {event['id']} {option['id']}: {plain(option['description'])} — {plain(option['help'])}")
    for c in obs['choices']['production']:
        choices(f"production {c['city']} choices", production_choices(obs, c['city']))
    choices('policy choices' if 'promotions' in obs['choices'] else 'policy choices (individual policies unsupported)', policy_choices(obs))
    if 'promotions' in obs['choices']:
        # Every unit with a legal list, not only the selected one: the bench model has no selection
        # and round 2 showed "(none)" to Sonnet/Opus while blocking_type=9 demanded a promotion.
        rows = [r for r in obs['choices']['promotions'] if r['promotions']]
        for row in rows:
            choices(f"promotion choices unit {row['unit']}", sorted(row['promotions']))
        if not rows:
            lines.append('promotion choices: (none)')
    lines.append('Met players: ' + (', '.join(f"{c['player']} team={c['team']} {'WAR' if c['at_war'] else 'peace'}"
        for c in obs['contacts']) or 'none'))
    lines.append('Visible foreign units: ' + ('; '.join(f"{u['owner']}:{u['id']} {names(u['type'])} "
        f"({u['x']},{u['y']}) HP={u['max_hp']-u['damage']}/{u['max_hp']}" for u in obs['visible_units']) or 'none'))
    lines.append('Visible foreign cities: ' + ('; '.join(f"{c['owner']}:{c['id']} {names(c['name'])} "
        f"({c['x']},{c['y']}) pop={c['pop']}" for c in obs['visible_cities']) or 'none'))
    if obs['terminal']['state'] != 'alive':
        lines.append('Terminal reason: ' + plain(obs['terminal']['reason']))
    return '\n'.join(lines)
