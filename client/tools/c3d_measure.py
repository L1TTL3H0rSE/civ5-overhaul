"""Repeat A4c's 45 fixed regions without registration, masks or moving boxes."""
import argparse
import hashlib
import json
from pathlib import Path

from a4_compare import compare


def definitions(a4c):
    rows = a4c['comparison']['regions'] + a4c['detail_regions'] + a4c['diagnostic_label_regions']
    return [{k: v for k, v in row.items() if k not in ('metrics', 'status')} |
            {'kind': row.get('kind', 'diagnostic')} for row in rows]


def measure(directory):
    source = Path(__file__).resolve().parents[2] / 'stand/evidence/a4c-m1-comparison.json'
    a4c = json.loads(source.read_text(encoding='utf-8'))
    frozen = definitions(a4c)
    assert len(frozen) == 45
    report = compare(directory, (3834, 2120), 'own-p2', frozen)
    report['region_definition_source'] = dict(path=str(source), sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    report['discrepancies'] = []
    for discrepancy in a4c['discrepancies']:
        rows = []
        for before in discrepancy['regions']:
            after = [row for row in report['regions'] if row['name'] == before['name'] and row['rect'] == before['rect']]
            assert len(after) == 1, (before['name'], before['rect'])
            rows.append(dict(name=before['name'], rect=before['rect'], before=before['metrics'], after=after[0]['metrics']))
        report['discrepancies'].append(dict(id=discrepancy['id'], regions=rows))
    (directory / 'comparison.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    lines = ['# C3d pixel measurements', '', 'P2: **' + report['verdict'] + '**. A4c rectangles retained; no AA rim applied.', '',
             '| Discrepancy / region | Physical x,y,w,h | Before max / RMSE / px>2 | After max / RMSE / px>2 |',
             '|---|---|---|---|']
    def values(metrics):
        return 'NOT RUN' if metrics is None else f"{metrics['max_channel_diff']} / {metrics['rgb_rmse']:.6f} / {metrics['pixels_over_2']}"
    for discrepancy in report['discrepancies']:
        for row in discrepancy['regions']:
            lines.append(f"| {discrepancy['id']} {row['name']} | {row['rect']} | {values(row['before'])} | {values(row['after'])} |")
    lines += ['', '| Label | Own minus reference x,y,w,h |', '|---|---|']
    lines += [f"| {row['name']} | {row['own_minus_reference_xywh']} |" for row in report['label_offsets']]
    (directory / 'measurements.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(report['verdict'], report['regions'][0]['metrics'])
    return report


def self_test():
    source = dict(comparison=dict(regions=[dict(name='label', rect=[1, 2, 3, 4], kind='label', metrics={})]),
                  detail_regions=[dict(name='detail', rect=[5, 6, 7, 8], metrics={})], diagnostic_label_regions=[])
    result = definitions(source)
    assert len(result) == 2 and result[0]['kind'] == 'label' and result[1]['kind'] == 'diagnostic'
    assert result[0]['rect'] == [1, 2, 3, 4] and 'metrics' not in result[0]
    assert 'metrics' in source['comparison']['regions'][0]
    print('PASS fixed-region selection')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dir', type=Path)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.dir:
        measure(args.dir)
    else:
        parser.error('--dir is required')
