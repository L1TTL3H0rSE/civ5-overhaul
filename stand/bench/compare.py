"""One-screen comparison of B1/B2 episode results; no game or provider calls."""
import argparse
import json
from pathlib import Path


def table(directories):
    rows = [('episode', 'model', 'effort', 'turns', 'steps', 'invalid', 'refused', 'model/boundary/?',
             'repeat unit', 'A-B-A', 'repeat refused', 'end', 'USD', 'mean/max s', 'cities/pop/tech/units')]
    for directory in directories:
        path = Path(directory)
        r = json.loads((path / 'result.json').read_text(encoding='utf-8'))
        score = r.get('final_score') or {}
        def share(key):
            value = r.get('loop_metrics', {}).get(key, {}).get('share')
            return '-' if value is None else f'{value:.1%}'
        rows.append((path.name, r.get('model', 'B1'), r.get('effort') or 'default', str(r['turns_completed']),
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
    args = parser.parse_args(argv)
    print(table(args.directories))


if __name__ == '__main__':
    main()
