"""Make a terrain preview scene from a saved active-team v2 observation."""
import argparse
import hashlib
import json
from pathlib import Path


def make_scene(obs, focus, wrap_x, digest):
    if obs['version'] != 2:
        raise ValueError('Use a v2 observation with visible terrain symbols')
    width, height = obs['map']['width'], obs['map']['height']
    if not (1 <= width <= 512 and 1 <= height <= 512):
        raise ValueError('Unsupported map dimensions')

    def index(x, y):
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError(f'Plot ({x}, {y}) is outside the map')
        return y * width + x

    index(*focus)
    plots = [dict(index=y * width + x, x=x, y=y, revealed=False, visible=False)
             for y in range(height) for x in range(width)]
    type_ids = {}
    for row in obs['plots']:
        plot = plots[index(row['x'], row['y'])]
        if plot['revealed']:
            raise ValueError(f'Duplicate plot at {(row["x"], row["y"])}')
        visible = row['visible']
        current = row['current']
        if type(visible) is not bool or visible != isinstance(current, dict) or (not visible and current is not None):
            raise ValueError('Inconsistent visibility and current plot data')
        plot.update(revealed=True, visible=visible, improvement=row['improvement'])
        if visible:
            plot.update(plot_type=current['plot_type'], units=[])
            for field in ('terrain', 'feature', 'resource'):
                value, symbol = current[field], current['symbols'][field]
                plot[field] = value
                if value == -1 and field != 'terrain':
                    continue
                if not isinstance(symbol, str) or not symbol.startswith(field.upper() + '_'):
                    raise ValueError(f'Missing {field} symbol for visible ID {value}')
                if type_ids.setdefault(symbol, value) != value:
                    raise ValueError(f'Inconsistent ID for {symbol}')

    player = obs['viewer']['player']
    for kind in ('cities', 'units'):
        for entity in [*obs['own'][kind], *obs['visible_' + kind]]:
            plot = plots[index(entity['x'], entity['y'])]
            if not plot['visible']:
                continue
            marker = dict(id=entity['id'], owner=entity.get('owner', player))
            if kind == 'cities':
                plot['city'] = dict(marker, name=entity['name'])
            else:
                plot['units'].append(dict(marker, type=entity['type']))

    snapshot = dict(width=width, height=height, wrap_x=wrap_x, wrap_y=False, turn=obs['turn'],
                    active_player=player, team=obs['viewer']['team'], plots=plots, type_ids=type_ids)
    return {'schema': 'play3d-preview/1', 'name': f"Turn {obs['turn']}, player {player}",
            'source': {'kind': 'active-team-observation', 'sha256': digest},
            'plots': snapshot, 'views': [dict(name='default', focus=focus, zoom=1.5),
                                        dict(name='near', focus=focus, zoom=1.5 * 1.25**3)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('observation', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--focus', type=int, nargs=2, metavar=('X', 'Y'), required=True)
    parser.add_argument('--wrap-x', action=argparse.BooleanOptionalAction, required=True,
                        help='Set map topology explicitly; the observation only records width and height')
    args = parser.parse_args()
    raw = args.observation.read_bytes()
    scene = make_scene(json.loads(raw), args.focus, args.wrap_x, hashlib.sha256(raw).hexdigest())
    with args.output.open('x', encoding='utf-8') as out:
        json.dump(scene, out, separators=(',', ':'))
        out.write('\n')


if __name__ == '__main__':
    main()
