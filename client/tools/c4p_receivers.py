"""Check C4p receivers against closed original-Lua/DATA execution receipts."""
import argparse
from collections import Counter
import hashlib
import json

from c4b_profile import OUT, REPO, identity
from sv_storage import write


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint')
    args = parser.parse_args()
    assert args.checkpoint.replace('-', '').isalnum()
    directory = OUT / 'core/runs' / ('checks-' + args.checkpoint) / 'client/out' / ('m2-' + args.checkpoint)
    assert read(directory / 'm2-core.json')['close_success']
    calls = read(directory / 'm2-calls.json')

    def selected(api, context):
        result = [r for r in calls if r['api'] == api and r.get('context') == context]
        assert result and all(not r.get('diagnostic') for r in result), (api, context)
        return result

    hotkey = selected('Locale.GetHotKeyDescription', 'InGame/WorldView/MiniMapPanel')
    assert all(r['args'][0]['value'] == 'KB_F10' and r['results'] == [{'type': 'string', 'value': 'F10'}] for r in hotkey)
    color = selected('Control.SetColor', 'InGame/WorldView/UnitPanel')
    assert all(r['args'][0]['value']['control'] == 'Button' and r['return_arity'] == 0 for r in color)
    palette = selected('Control.SetColorByName', 'InGame/WorldView/MPList')
    assert all(r['args'][1]['value'] == 'White' and r['return_arity'] == 0 for r in palette)

    effects = read(directory / 'm2-effects.json')
    era = [r for r in effects['c5b_unit_icons'] if 'era' in r['native_owner']]
    assert era and all(r['native_owner']['era'] == 1 and r['native_owner']['team'] == 0 and r['owner'] == 0 for r in era)
    contract = read(REPO / 'client/spec/art-registries.json')
    correction = read(REPO / 'client/spec/c4l-art-labels.json')
    expected = dict(contract['registries'], Improvements=correction['corrected_improvements'])
    art = effects['c4p_art_reload']
    assert art['flags'] == 2 and art['parameters'] == dict(member_scale=1, member_count_multiplier=1)
    assert art['reload_mods'] and not art['unitvis_exists']
    assert art['registry'] == expected, 'actual derived registry differs from C4j plus the explicit C4l correction'
    registries = {}
    for name, rows in art['registry'].items():
        data = json.dumps(rows, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
        registries[name] = dict(count=len(rows), canonical_sha256=hashlib.sha256(data).hexdigest())

    numbers = []
    with (directory / 'm2-execution.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            row = json.loads(line)
            if row['stage'] == 'C4p Locale.ToNumber':
                numbers.append(row['value'])
    quoted = [r for r in numbers if r['pattern'] == "#'%'" and r.get('source', '').endswith('/Demographics.lua')]
    assert quoted and all(r['argument_type'] == 3 and r['count'] == 1 and r['form'] == 1 for r in numbers)
    assert all(r['result'].endswith('%') for r in quoted)
    assert any(r['value'] == 96 and r['result'] == '96%' for r in quoted)
    assert any(r['value'] == 86.8 and r['result'] == '87%' for r in quoted)
    grouping = [r for r in numbers if r['pattern'] == '#,###,###,###' and r.get('source', '').endswith('/Demographics.lua')]
    assert grouping
    locale = read(directory / 'm3-locale-check.json')
    assert locale['status'] == 'PASS' and locale['passed'] == len(locale['cases'])

    sequence = [r for r in calls if r.get('context') == 'InGame/TopPanel' and 932 <= (r.get('line') or 0) <= 937]
    expected_apis = ['Control.CalculateSize'] * 2 + ['Control.ReprocessAnchoring'] * 2 + ['Control.GetSizeX', 'Control.SetSizeX'] * 2
    assert [r['api'] for r in sequence] == expected_apis and all(not r.get('diagnostic') for r in sequence)
    for index in (4, 6):
        assert sequence[index+1]['args'][1]['value'] == sequence[index]['results'][0]['value'] + 15
    asset_reads = read(directory / 'm2-assets.json')
    assets = [r for r in asset_reads if 'denmarktextures.fpk::' in r['path'].lower()]
    atlas = next(r for r in assets if r['path'].lower().endswith('::civsymbolscolor32_dlc_04.dds'))
    assert atlas['sha256'] == '1036c83e154a74ff549b483aa6a7ad1aaf9d7c9b37d49e2a53879b1643f22a90'
    mongol = [r for r in asset_reads if 'mongolgehghis_khantextures.fpk::' in r['path'].lower()]
    if 'c4p_mongol_paks' in read(directory / 'm2-profile.json'):
        portrait = next(r for r in mongol if r['path'].lower().endswith('::unitportraits45_dlc_01.dds'))
        assert portrait['sha256'] == '2deab1630b855f6c055c01a0583e5eaa343cb45d79bdfc9178dcdf30efe42a41'
    observed = read(directory / 'c4p-observed.json')
    rows = {r['manifest_id']: r for r in observed['contexts']['ledger']}
    covered = {i: rows[i]['complete'] for i in (14, 19, 20, 37, 77, 78, 118)}
    report = dict(status='PASS', covered_receiver_context_completion=covered, hotkey=hotkey, button_color=color, palette=palette,
        era_icons=era, number_call_count=len(numbers), number_patterns=dict(Counter(r['pattern'] for r in numbers)),
        quoted_percent=quoted, demographic_grouping=grouping, locale_checks=locale['passed'],
        art=dict(flags=art['flags'], parameters=art['parameters'], reload_mods=art['reload_mods'], registries=registries,
            sources=art['sources'], scope=art['scope']), denmark_assets=assets, mongol_assets=mongol, top_panel_source_sequence=sequence,
        artifacts=[identity(directory / name) for name in ('m2-calls.json', 'm2-effects.json', 'm2-execution.jsonl', 'm2-assets.json')],
        limits='Original Lua receiver execution and derived DATA checks; not native pixel parity or full context acceptance.')
    write(directory / 'c4p-receivers.json', report)
    print('PASS F10, Button color, named palette, era art, CL8 numeric patterns, source stack sequence, Denmark DATA and six ArtInfo registries')


if __name__ == '__main__':
    main()
