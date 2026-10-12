"""Check actual CL6 readbacks and client adapters; expectations stay in Python."""
import argparse
import json
import struct

from c4b_profile import OUT, REPO, identity
from sv_storage import write


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def check(directory):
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
    report = dict(status='PASS', scope='CL6 client binding readbacks, blocked and unblocked transitions',
        pregame_methods=46, slots=64, combat_rows=27, date=actual['date'], seeds_timer=actual['seeds_timer'],
        options=actual['options'], engine_mods=registry['mods'], city_blocked='PASS: documented CL6 laboratory on a disposable copy',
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
