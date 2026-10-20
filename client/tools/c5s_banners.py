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


FRANCE = ('Your friendship with The Netherlands is an example to us all, and I want to be a part of it. '
          'I hope that others will see the benefit of such cooperation.')
# Venice's offer text carries the offered items; pass it as a file (observation 'diplomacy' message of the loaded state).
VENICE = Path(sys.argv[2]).read_text(encoding='utf-8') if len(sys.argv) > 2 and sys.argv[1] == 'profile' else None


def resume_profile():
    # The static T129 resume needs the recorded T128 answers (CL3/C5d: France state 12 Back -> 9 0, Venice state 4
    # Refuse -> 16 0); the CL11 runtime profiles carry none. A separate profile; m2-profile.json stays unchanged.
    profile = json.loads((OUT / 'm2-profile.json').read_text(encoding='utf-8'))
    profile['sv_resume_choices'] = [
        dict(diplomacy=dict(**{'from': 9}, state=12, message=FRANCE), choice=dict(type='diplomacy_choice', x=9, y=0), provenance='C5d/CL3 France Back'),
        dict(diplomacy=dict(**{'from': 16}, state=4, **({'message': VENICE} if VENICE else {})), choice=dict(type='diplomacy_choice', x=16, y=0), provenance='C5d/CL14 Venice Refuse')]
    (OUT / 'm2-profile-resume.json').write_text(json.dumps(profile), encoding='utf-8')
    print('wrote', OUT / 'm2-profile-resume.json')


def main():
    if sys.argv[1] == 'profile':
        return resume_profile()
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
    lines, after, previous = collections.Counter(), 0, None
    for r in rows(out / 'm2-core-calls.jsonl'):
        if r.get('stage') != 'core enter' or 'CityBannerManager' not in str(r.get('source')):
            continue
        line = r.get('line')
        lines[line] += 1
        after += line == 652 and previous == 1597  # the next core read after 1597 is UpdateRangeIcons (1601)
        previous = line
    drawn = collections.Counter()
    if (out / 'm2-draw-ownership.json').exists():
        for c in json.loads((out / 'm2-draw-ownership.json').read_text(encoding='utf-8')):
            if 'CityBannerManager' in str(c.get('context')):
                drawn[(c.get('id'), c.get('draw_status'))] += 1
    effects = json.loads((out / 'm2-effects.json').read_text(encoding='utf-8')) if (out / 'm2-effects.json').exists() else {}
    heights = collections.Counter((c.get('line'), c.get('status')) for c in (effects.get('c6k_height_calls') or {}).values()
                                  if 'CityBannerManager' in str(c.get('source')))
    result = dict(run=str(out), banners={f'{k[0]} {k[1]}': n for k, n in built.items()},
                  team_or_other_created=sum(n for k, n in built.items() if k[1] == 'ok' and k[0] != 'SVRangeStrikeButton'),
                  anchors=[dict(line=k[0], outcome=k[1], count=n) for k, n in anchors.most_common()],
                  diagnostics=[dict(line=k[0], api=k[1], diagnostic=k[2], count=n) for k, n in diagnostics.most_common(12)],
                  line_1597=lines.get(1597, 0), line_1833=lines.get(1833, 0), after_1597_update_range_icons=after,
                  reached_1597=lines.get(1597, 0) > 0 and after > 0, reached_1833=lines.get(1833, 0) > 0,
                  drawn=[dict(id=k[0], status=k[1], count=n) for k, n in drawn.most_common(20)],
                  heights=[dict(line=k[0], status=k[1], calls=n) for k, n in heights.most_common()],
                  height_binding={k: (effects.get('c6k_height_binding') or {}).get(k) for k in ('status', 'reason', 'visible_plots')},
                  camera={k: (effects.get('c5s_camera') or {}).get(k) for k in ('fixture', 'semantic_sha256', 'viewport', 'measured_viewport')},
                  camera_failure=effects.get('c5s_camera_failure'),
                  core_lines=dict(sorted((str(k), n) for k, n in lines.items())[:60]),
                  core_report=identity(out / 'm2-core.json') if (out / 'm2-core.json').exists() else None)
    target = OUT / ('c5s-banners-' + name + '.json')
    target.write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ('banners', 'team_or_other_created', 'line_1597', 'line_1833',
                                             'after_1597_update_range_icons', 'anchors', 'drawn', 'heights', 'camera', 'camera_failure')}, indent=1))


if __name__ == '__main__':
    main()
