"""Evaluate all C2 behavior vectors in client.exe, with expectations kept in Python."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import copy
import hashlib


def stimulus_input(vector):
    value = copy.deepcopy(vector['input'])
    # C2-STYLE-13 retains explicitly source-qualified Expansion1 fixtures.
    value['fixture_styles'] = [path for path in vector.get('assets', [])
                               if path.rsplit('/', 1)[-1].startswith('Styles') and path.endswith('.xml')]
    value['c2f_protocol'] = any(rule.startswith(prefix) and int(rule.rsplit('-', 1)[1]) >= minimum
        for rule in vector.get('rules', []) for prefix, minimum in
        [('C2-OPTIONS-menu-', 15), ('C2-GAME-menu-', 15), ('C2-MOD-menu-', 22), ('C2-ENV-', 19)])
    value['c2d_protocol'] = vector['id'].startswith(('C2-AUDIO-menu.', 'C2-TOOLTIP.')) or any(
        rule.startswith(prefix) and int(rule.rsplit('-', 1)[1]) >= minimum
        for rule in vector.get('rules', []) for prefix, minimum in [('C2-ENV-', 11), ('C2-LOCALE-', 8), ('C2-INSTANCE-', 12), ('C2-LOAD-', 20)])
    new_families = ('C2-DB.', 'C2-PREGAME-menu.', 'C2-OPTIONS-menu.', 'C2-GAMECORE-exposure.')
    value['c3c_protocol'] = vector['id'].startswith(new_families) or any(
        rule.startswith(prefix) and int(rule.rsplit('-', 1)[1]) >= minimum
        for rule in vector.get('rules', []) for prefix, minimum in
        [('C2-TEXT-', 17), ('C2-EDIT-', 18), ('C2-EVENT-', 7)])
    # The ENV vector explicitly requests supplied core providers. These small,
    # nonempty test records exercise the unchanged include, not gamecore semantics.
    if any(op['call'] == 'execute EUI_utilities branch with core providers supplied'
           for op in value.get('operations', [])):
        value['core_fixture'] = dict(label='isolated C2-ENV test backend; never used by --m1',
            player=0, civilization=0, color=0, max_player=0, acquire_plot_distance=3,
            origin_plot=dict(x=0, y=0, city_purchase_id=0),
            yields=[dict(ID=0, Type='YIELD_GOLD', IconString='[ICON_GOLD]', Description='fixture gold')],
            units=[dict(ID=0, Type='UNIT_FIXTURE', Class='UNITCLASS_SCIENTIST')],
            civilization_row=dict(ID=0, Type='CIVILIZATION_FIXTURE', DefaultPlayerColor=0),
            minor_row=dict(ID=1, Type='CIVILIZATION_MINOR'),
            player_color=dict(PrimaryColor=0, SecondaryColor=1),
            colors=[dict(Red=1, Green=1, Blue=1, Alpha=1), dict(Red=0, Green=0, Blue=0, Alpha=1)],
            tradeable_items={'TRADE_ITEM_MAPS': 1, 'TRADE_ITEM_RESOURCES': 2})
    return value


def differences(actual, expected, path='actual'):
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return [f'{path}: expected object, got {actual!r}']
        return [error for key, value in expected.items() for error in
                ([f'{path}.{key}: absent'] if key not in actual else differences(actual[key], value, f'{path}.{key}'))]
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            return [f'{path}: expected {expected!r}, got {actual!r}']
        return [error for index, value in enumerate(expected)
                for error in differences(actual[index], value, f'{path}[{index}]')]
    if type(expected) in (int, float) and type(actual) in (int, float):
        return [] if math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9) else [f'{path}: {actual!r} != {expected!r}']
    return [] if type(actual) is type(expected) and actual == expected else [f'{path}: {actual!r} != {expected!r}']


def arguments(argv=None):
    here = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client', '--exe', dest='client', type=Path, default=here / 'out/client.exe')
    parser.add_argument('--install', default=r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V")
    parser.add_argument('--mods', default=r"C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS")
    parser.add_argument('--profile', type=Path, default=here / 'out/c3c-profile.json')
    parser.add_argument('--family', help='diagnostic subset; omitted runs all 707')
    return parser.parse_args(argv)


def main():
    here = Path(__file__).resolve().parents[1]
    args = arguments()
    out = here / 'out/vectors'
    out.mkdir(parents=True, exist_ok=True)
    summary = {'families': {}, 'vectors': [], 'expected_total': 707 if not args.family else None}
    from c3c_profile import Corpus, destination, snapshot
    mods = Path(args.mods).resolve()
    corpus = Corpus({'game': Path(args.install).resolve(), 'mods': mods, 'user': mods.parent})
    snapshots = {}
    for path in sorted((here / 'spec/contract-vectors').glob('C2-*.json')):
        if args.family and path.stem != args.family:
            continue
        doc = json.loads(path.read_text(encoding='utf-8'))
        # The executable cannot echo an expected result: it never receives one.
        stimulus = {'family': doc['family'], 'vectors': [dict(id=v['id'], input=stimulus_input(v)) for v in doc['vectors']]}
        for row in stimulus['vectors']:
            for field, target in [('sqlite_snapshot', 'database'), ('history_snapshot', 'history')]:
                if field not in row['input']:
                    continue
                declared = row['input'][field]
                key = declared['file']
                if key not in snapshots:
                    root, relative = key.split(':', 1)
                    frozen = destination(here / 'out/data' / f"{Path(relative).stem}-{declared['sha256'][:12]}.db")
                    if frozen.is_file():
                        digest = hashlib.sha256(frozen.read_bytes()).hexdigest()
                        if digest != declared['sha256']:
                            raise ValueError('frozen vector DATA copy changed: ' + key)
                        snapshots[key] = dict(file=str(frozen), sha256=digest, source=key,
                            role='frozen DATA snapshot; current owner/live FrontEnd NOT VERIFIED')
                    else:
                        snapshots[key] = snapshot(corpus, corpus.roots[root] / relative)
                if snapshots[key]['sha256'] != declared['sha256']:
                    raise ValueError('vector DATA snapshot drift: ' + key)
                row['input']['prepared_' + target] = snapshots[key]
        input_path = out / path.name
        input_path.write_text(json.dumps(stimulus, ensure_ascii=False), encoding='utf-8')
        command = [str(args.client.resolve()), '--vectors', str(input_path), '--install', args.install, '--mods', args.mods,
                   '--profile', str(args.profile.resolve())]
        result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=here.parent)
        (out / f'{path.stem}.stderr.log').write_text(result.stderr, encoding='utf-8')
        (out / f'{path.stem}.result.json').write_text(result.stdout, encoding='utf-8')
        try:
            received = json.loads(result.stdout) if result.returncode == 0 else {}
            rows = received.get('results', [])
            actual = {row['id']: row for row in rows}
            if len(actual) != len(rows) or set(actual) != {v['id'] for v in doc['vectors']}:
                actual = {}
        except (ValueError, KeyError, TypeError):
            actual = {}
        counts = {'PASS': 0, 'FAIL': 0}
        for vector in doc['vectors']:
            response = actual.get(vector['id'], {'error': f'client did not return result; exit={result.returncode}'})
            errors = [response['error']] if 'error' in response else differences(response.get('actual'), vector['expected'])
            status = 'FAIL' if errors else 'PASS'
            counts[status] += 1
            summary['vectors'].append(dict(id=vector['id'], status=status, errors=errors))
            print(status, vector['id'], '; '.join(errors))
        summary['families'][path.stem] = counts
    summary['PASS'] = sum(x['PASS'] for x in summary['families'].values())
    summary['FAIL'] = sum(x['FAIL'] for x in summary['families'].values())
    (out / 'summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'vectors'}, indent=2))
    corpus.check_unchanged()
    return int(summary['FAIL'] != 0 or (not args.family and (len(summary['vectors']) != 707 or len(summary['families']) != 27)))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
