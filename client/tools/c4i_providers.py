"""Check actual CL6 readbacks and client adapters; expectations stay in Python."""
import argparse
import json
from pathlib import Path
import sqlite3
import struct

from c4b_profile import OUT, REPO, identity
from sv_storage import write


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def check(directory):
    core = read(directory / 'm2-core.json')
    assert core['load_success'] and core['close_success']
    assert len([row for row in core['loaded_modules'] if row['name'].lower() == 'r1_lua.dll']) == 1
    supplied = read(directory / 'm2-cl6-providers.json')
    actual = read(directory / 'm2-cl6-provider-check.json')
    pg = supplied['pregame']
    assert len(supplied['pregame_methods']) == 46
    assert len(actual['pregame_lua']) == len(pg['slots']) == 64
    for lua, row in zip(actual['pregame_lua'], pg['slots']):
        assert lua == dict(slot=row['player'], civ=row['civilization'], claim=row['claim'],
                           status=row['status'], nickname=row['nickname'])
    assert actual['invalid_slots'][:2] == [False, False]
    assert actual['options'] == dict(zero_count=1, zero_value=0, missing_count=0)
    assert actual['seeds_timer'] == [pg['sync_seed'], pg['map_seed'], pg['end_turn_timer_length']]
    assert actual['date'] == {128: '800 BC', 129: '775 BC'}[read(directory / 'm2-core.json')['state']['turn']]
    combat = supplied['combat_json']
    assert combat['available'] and supplied['combat_lua'] == combat['rows']
    assert len(combat['rows']) == len(actual['mode6_legend']) == 27
    contract = read(REPO / 'client/spec/c4e-overlay-legend.json')
    f32 = lambda value: struct.unpack('<f', struct.pack('<f', value))[0]
    for row, legend in zip(combat['rows'], actual['mode6_legend']):
        rgb = contract['palette_rgb_bytes'][row['ProviderIndex'] % 20]
        assert legend == dict(Name=row['Description'], Color={name: f32(f32(value) * f32(contract['palette_reciprocal']))
                             for name, value in zip(('R', 'G', 'B'), rgb)})
    for key, counter in (('before', 0), ('popup_two', 2), ('popup_zero', 0), ('after', 0)):
        assert actual[key]['popup_semaphore'] == counter and actual[key]['popup_up'] == bool(counter)
    assert [row['result'] for row in actual['city_requests']] == [1, 1, 1]
    assert [row['native']['city_screen_up'] for row in actual['city_requests']] == [True, True, False]
    start = actual['timer_before']['semaphore']
    assert actual['timer_popup_two']['semaphore'] == start + 2
    assert actual['timer_popup_zero']['semaphore'] == actual['timer_after']['semaphore'] == start
    assert [row['timer']['semaphore'] for row in actual['city_requests']] == [start + 1, start + 1, start]
    callbacks = [row for row in actual['callbacks'] if row['name'] in ('CL6.CityScreenChanged', 'ui.updateCityScreen')]
    assert [row['name'] for row in callbacks] == ['CL6.CityScreenChanged', 'ui.updateCityScreen',
                                               'ui.updateCityScreen', 'CL6.CityScreenChanged', 'ui.updateCityScreen']
    assert [callbacks[index]['payload'][0]['value'] for index in (0, 3)] == [True, False]
    blocked = actual['blocked_request']
    assert blocked['result'] == 2 and blocked['native']['city_screen_blocked']
    assert blocked['native']['city_screen_up'] is False and actual['blocked_callbacks'] == []
    assert blocked['timer']['semaphore'] == start
    assert actual['after']['city_screen_blocked'] is False
    assert supplied['art_diagnostics']['native_registry_available'] is False
    registry = supplied['engine_mod_registry']
    assert registry['ui_registry_available'] is False and registry['entry_points'] is None and registry['include_winners'] is None
    if 'players' in actual:
        profile = read(directory / 'm2-profile.json')['localization']
        database = Path(profile['file'])
        assert identity(database)['sha256'] == profile['sha256']
        with sqlite3.connect(database.as_uri() + '?mode=ro&immutable=1', uri=True) as db:
            try:
                names = dict(db.execute("SELECT Tag,Text FROM Language_en_US WHERE Tag IN ('TXT_KEY_MULTIPLAYER_DEFAULT_PLAYER_NAME','TXT_KEY_AI_NICKNAME')"))
            except sqlite3.OperationalError:
                names = dict(db.execute("SELECT Tag,Text FROM LocalizedText WHERE Language='en_US' AND Tag IN ('TXT_KEY_MULTIPLAYER_DEFAULT_PLAYER_NAME','TXT_KEY_AI_NICKNAME')"))
        assert names['TXT_KEY_MULTIPLAYER_DEFAULT_PLAYER_NAME'] == 'Player {1_Num}'
        expected = [dict(playerID=row['player'], playerName=row['nickname'] or
            (names['TXT_KEY_MULTIPLAYER_DEFAULT_PLAYER_NAME'].replace('{1_Num}', str(row['player'] + 1))
             if row['status'] == 3 else names['TXT_KEY_AI_NICKNAME']))
            for row in pg['slots'][:63] if row['claim'] in (1, 2)]
        assert actual['players'] == expected
        assert actual['context_slots'] == [0, 1, 2, 0, 1, 2, 3, 4, pg['slots'][0]['civilization'], pg['slots'][0]['claim']]
    report = dict(status='PASS', scope='CL6 client binding readbacks, blocked and unblocked transitions',
        executable=read(directory / 'm1.json')['executable'], core=identity(directory / 'm2-core.json'),
        pregame_methods=46, slots=64, combat_rows=27, date=actual['date'], seeds_timer=actual['seeds_timer'],
        pregame_state={k: v for k, v in pg.items() if k != 'slots'}, selected_pregame_slot=pg['slots'][0],
        combat_infos=combat['rows'], isolated_mode6_legend=actual['mode6_legend'],
        hud_before=actual['before'], hud_after=actual['after'],
        city_screen_transitions=[dict(up=r['up'], result=r['result'], city_screen_up=r['native']['city_screen_up'],
            semaphore=r['timer']['semaphore']) for r in actual['city_requests']],
        city_screen_blocked_result=blocked['result'],
        options=actual['options'], engine_mods=registry['mods'], city_blocked='PASS: documented CL6 laboratory on a disposable copy',
        matchmaking_players=actual.get('players', 'NOT RUN'), context_slots=actual.get('context_slots', 'NOT RUN'),
        timer={k:v for k,v in actual.items() if k.startswith('timer_')},
        artifacts=[identity(directory / name) for name in ('m2-cl6-providers.json', 'm2-cl6-provider-check.json')])
    write(directory / 'cl6-binding-check.json', report)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint')
    args = parser.parse_args()
    assert args.checkpoint.replace('-', '').isalnum()
    check(OUT / ('m2-' + args.checkpoint))
