"""Compare actual observations with separately queried native getters; no fixture/pin writes."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from stand.test_stand import run
import build


def build_probe(base, out, rules=False, start_era=None):
    recipe_dir = ROOT / 'host/out/x64'
    recipe = json.loads((recipe_dir / 'build.json').read_text())
    out.mkdir(parents=True)
    source = (ROOT / 'host/host.cpp').read_text()
    if start_era:
        assert start_era == 'ERA_INDUSTRIAL'
        # A separate real new-game setup; existing map fixtures and scenario expectations stay intact.
        marker = 'pre->setEra((EraTypes)infoType(ctx, "ERA_ANCIENT"));'
        assert source.count(marker) == 1
        source = source.replace(marker, 'pre->setEra((EraTypes)infoType(ctx, "ERA_INDUSTRIAL"));')
    source = source.replace('#include "observation.h"',
        'static bool r5ReadGetters(ICvGameContext1*, lua_State*, Database::Connection*, const char*);\n#include "observation.h"')
    source = source.replace('return writePlayerObservations(ctx, g_snapshotLua, g_snapshotDb, name);',
        'return writePlayerObservations(ctx, g_snapshotLua, g_snapshotDb, name) && r5ReadGetters(ctx, g_snapshotLua, g_snapshotDb, name);')
    source = source.replace('#include "session.h"', '#include "session.h"\n#include "r5_getter_probe.h"')
    marker = '    if (go && !actions.empty()) go = runActions(ctx, engine, actions, err);'
    assert source.count(marker) == 1
    source = source.replace(marker, marker + '\n    if (go && mode == "new" && !*g.arg("session")) go = stageEnd(r5AutomateWorker(ctx, engine, err), err);')
    if rules:
        source = source.replace('#include "r5_getter_probe.h"', '#include "r5_getter_probe.h"\n#include "r5_rules_probe.h"').replace('r5AutomateWorker(ctx, engine, err)', 'r5MeasureRules(ctx, engine, err)')
    (out / 'probe.cpp').write_text(source)
    for p in base.glob('*.dll'):
        shutil.copyfile(p, out / p.name)
    env = dict(os.environ, INCLUDE=build.SDK + '/Include;' + build.VC + '/include')
    cmd = next(c['argv'] for c in recipe['commands'] if c['name'] == 'host')
    cmd = [str(out / 'probe.cpp') if a.endswith('host.cpp') else '/Fo' + str(out / 'host.obj') if a.startswith('/Fo') else a for a in cmd]
    with (out / 'compile.log').open('wb') as log:
        subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    rsp = (recipe_dir / 'civ5host64.rsp').read_text().replace(str(recipe_dir / 'host.obj'), str(out / 'host.obj')).replace(str(recipe_dir / 'civ5host64.exe'), str(out / 'civ5host64.exe'))
    (out / 'probe.rsp').write_text(rsp)
    link = [next(c['argv'][0] for c in recipe['commands'] if c['name'] == 'civ5host64-link-final'), '@' + str(out / 'probe.rsp'), str(recipe_dir / 'civ5host64-abort.obj')]
    with (out / 'link.log').open('wb') as log:
        subprocess.run(link, stdout=log, stderr=subprocess.STDOUT, check=True)
    (out / 'build.json').write_text(json.dumps(dict(compile=cmd, link=link, base=str(base), start_era=start_era), indent=2) + '\n')


def compare(directory):
    samples, count = {}, 0
    for path in sorted(directory.glob('getters_*.json')):
        checkpoint = path.stem.removeprefix('getters_')
        obs = json.loads((directory / f'obs_{checkpoint}_p0.json').read_text())
        details = obs['own']['details']
        for row in json.loads(path.read_text()):
            parts = row['path'].split('/')
            group = parts.pop(0)
            if group == 'plots':
                xy = tuple(map(int, parts.pop(0).split(',')))
                value = next(p['current']['symbols'] for p in obs['plots'] if (p['x'], p['y']) == xy)
            elif group in ('cities', 'units'):
                identity = int(parts.pop(0))
                value = next(r for r in details[group] if r['id'] == identity)
            else:
                value = details[group]
            field = group + '/' + '/'.join(parts)
            while parts:
                key = parts.pop(0)
                if key == 'yields':
                    symbol = parts.pop(0)
                    value = next(y['rate100'] for y in value[key] if y['type'] == symbol)
                else:
                    value = value[key]
            assert type(value) is type(row['value']) and value == row['value'], (path, row, value)
            count += 1
            if field not in samples or value not in (None, False, 0):
                samples[field] = dict(checkpoint=checkpoint, **row)
    assert count and not run.check_observation_run(str(directory), [0, 1])
    return dict(status='PASS', comparisons=count, samples=samples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--rules', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    build_probe(args.base.resolve(), out / 'bin', args.rules)
    reports = []
    for name, save in ([('rules', None)] if args.rules else [('worker', None), ('austria', ROOT / 'host/work/r5/AutoSave_Initial_0000 BC-4000.Civ5Save')]):
        directory = out / name
        directory.mkdir()
        for source, target in [('modded.db', 'gameplay.db'), ('localization.db', 'localization.db')]:
            run.sqlite_copy(str(ROOT / 'host/work' / source), str(directory / target))
        cmd = [str(out / 'bin/civ5host64.exe'), '--dll', str(out / 'bin/CvGameCore_Expansion2.dll'),
            '--out', str(directory), '--db', str(directory / 'gameplay.db'), '--text', str(directory / 'localization.db'),
            '--mode', 'load' if save else 'new', '--command', 'none', '--observe-players', '0,1', '--observation-version', '2']
        if save:
            shutil.copyfile(save, directory / 'input.Civ5Save')
            cmd += ['--save', str(directory / 'input.Civ5Save')]
        else:
            exp = run.read_experiment(ROOT / 'stand/scenarios/tiny_map_worker_farm.json')
            if args.rules:
                exp = run.read_experiment(ROOT / 'stand/scenarios/tiny_map_city_five_turns.json')
                exp['actions'] = [a for a in exp['actions'] if a['seq'] <= 13]
            (directory / 'actions.txt').write_text(run.action_text(exp['actions']), encoding='ascii')
            shutil.copyfile(ROOT / 'host/fixtures/tiny_map.lua', directory / 'map.lua')
            cmd += ['--map', str(directory / 'map.lua'), '--actions', str(directory / 'actions.txt'), '--intro-greeting', 'close']
        with (directory / 'host.log').open('wb') as log:
            result = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, CIV5_R1_JOURNAL_SUMMARY='1'))
        assert result.returncode == 0, directory
        reports.append(dict(name=name, command=cmd, **compare(directory)))
        (out / 'checks.json').write_text(json.dumps(reports, indent=2) + '\n')
        print(name, reports[-1]['comparisons'], 'native getter comparisons PASS', flush=True)


if __name__ == '__main__':
    main()
