"""C5s stage 3: CityBannerManager banners in one run (bounded summary; no game files).

python client/tools/c5s_banners.py RUN_OUT_DIR NAME -> client/out/c5s-banners-NAME.json
Banners = successful BuildInstanceForControl('TeamCityBanner'|'OtherCityBanner'); anchors = SetWorldPositionVal
outcomes in CityBannerManager; branches = core-trace rows at CityBannerManager 1597 / 1833, and 'after 1597'
= an UpdateRangeIcons core read (line 652) that follows a 1597 row before the next 1597 row.
"""
import collections
import json
from pathlib import Path
import sys

from c4b_profile import OUT, identity

BANNERS = ('TeamCityBanner', 'OtherCityBanner', 'SVRangeStrikeButton')


def rows(path):
    with open(path, encoding='utf-8') as stream:
        for line in stream:
            if 'CityBanner' in line:
                yield json.loads(line)


def main():
    out, name = Path(sys.argv[1]), sys.argv[2]
    built, anchors, diagnostics = collections.Counter(), collections.Counter(), collections.Counter()
    for r in rows(out / 'm2-execution.jsonl'):
        v = r.get('value') or {}
        if r.get('stage') != 'provider exit' or 'CityBannerManager' not in str(v.get('context')):
            continue
        api, args = v.get('api', ''), v.get('args') or []
        if api.endswith('BuildInstanceForControl') and len(args) > 1 and args[1].get('value') in BANNERS:
            built[(args[1]['value'], 'ok' if v.get('diagnostic') is None else 'failed')] += 1
        if api.endswith(('SetWorldPositionVal', 'SetWorldPosition', 'SetHexPosition')):
            key = 'ok' if v.get('diagnostic') is None else str(v['diagnostic'])[:160]
            anchors[(v.get('line'), key)] += 1
        if v.get('diagnostic'):
            diagnostics[(v.get('line'), api, str(v['diagnostic'])[:160])] += 1
    lines, after, armed = collections.Counter(), 0, False
    for r in rows(out / 'm2-core-calls.jsonl'):
        if r.get('stage') != 'core enter' or 'CityBannerManager' not in str(r.get('source')):
            continue
        line = r.get('line')
        lines[line] += 1
        if line == 1597:
            armed = True
        elif line == 652 and armed:
            after += 1
            armed = False
    result = dict(run=str(out), banners={f'{k[0]} {k[1]}': n for k, n in built.items()},
                  team_or_other_created=sum(n for k, n in built.items() if k[1] == 'ok' and k[0] != 'SVRangeStrikeButton'),
                  anchors=[dict(line=k[0], outcome=k[1], count=n) for k, n in anchors.most_common()],
                  diagnostics=[dict(line=k[0], api=k[1], diagnostic=k[2], count=n) for k, n in diagnostics.most_common(12)],
                  line_1597=lines.get(1597, 0), line_1833=lines.get(1833, 0), after_1597_update_range_icons=after,
                  reached_1597=lines.get(1597, 0) > 0 and after > 0, reached_1833=lines.get(1833, 0) > 0,
                  core_lines=dict(sorted((str(k), n) for k, n in lines.items())[:60]),
                  core_report=identity(out / 'm2-core.json') if (out / 'm2-core.json').exists() else None)
    target = OUT / ('c5s-banners-' + name + '.json')
    target.write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ('banners', 'team_or_other_created', 'line_1597', 'line_1833',
                                             'after_1597_update_range_icons', 'anchors')}, indent=1))


if __name__ == '__main__':
    main()
