"""One-screen comparison of B1/B2 episode results; no game or provider calls."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from stand.bench.llm_agent import encoded, operating_point


def table(directories, mixed=False):
    episodes = []
    for directory in directories:
        path = Path(directory)
        result = json.loads((path / 'result.json').read_text(encoding='utf-8'))
        config = path / 'llm/config.json'
        point = operating_point(json.loads(config.read_bytes())) if 'model' in result else {'agent': 'B1'}
        episodes.append((path, result, point))
    if not mixed and len({encoded(point) for _, _, point in episodes}) > 1:
        raise ValueError('different operating points; use --mixed to display them together')
    rows = [('episode', 'model', 'operating point', 'turns', 'steps', 'invalid', 'refused', 'model/boundary/?',
             'repeat unit', 'A-B-A', 'repeat refused', 'end', 'USD', 'mean/max s', 'cities/pop/tech/units')]
    for path, r, point in episodes:
        score = r.get('final_score') or {}
        def share(key):
            value = r.get('loop_metrics', {}).get(key, {}).get('share')
            return '-' if value is None else f'{value:.1%}'
        label = 'B1' if 'agent' in point else (
            f"{point['prompt_version']}/{point['response_format_version'][:8]}/"
            f"{point['effort'] or 'omitted'}/{point['max_tokens']}/{point['cache_mode']}/K{point['history_steps']}/"
            f"{point['system_sha256'][:8]}")
        rows.append((path.name, r.get('model', 'B1'), label, str(r['turns_completed']),
            str(r.get('steps', r.get('agent_decisions', '?'))), str(r.get('invalid', 0)),
            str(r.get('refusals', r.get('refused_commands', 0))),
            '/'.join(str(r.get('refusal_classes', {}).get(k, '?')) for k in ('model', 'boundary', 'unclassified')),
            *(share(k) for k in ('identical_unit_commands', 'unit_back_and_forth', 'repeated_refused_commands')),
            r['end_reason'], r.get('total_usd', '-'),
            f"{r['mean_latency_seconds']:.3f}/{r['max_latency_seconds']:.3f}" if 'mean_latency_seconds' in r else '-',
            '/'.join(str(score.get(k, '?')) for k in ('cities', 'total_pop', 'known_techs', 'own_units'))))
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    return '\n'.join('  '.join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip() for row in rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directories', nargs='+', type=Path)
    parser.add_argument('--mixed', action='store_true', help='allow different recorded operating points in one table')
    args = parser.parse_args(argv)
    try:
        print(table(args.directories, mixed=args.mixed))
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
