"""C4t acceptance from closed owner-run receipts, with installed DATA read only by Corpus."""
import argparse
import json
import math
from pathlib import Path
import struct

from asset_inventory import Corpus, MODS, parse_xml
from c4b_profile import REPO, identity


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint')
    parser.add_argument('--texturebar', action='store_true')
    args = parser.parse_args()
    path = REPO / 'stand/evidence/c4t-m2.json'
    evidence = read(path)
    checkpoint = next(c for c in evidence['checkpoints'] if c['step'] == args.checkpoint)
    directory = Path(checkpoint['runtime_root']) / 'client/out' / ('m2-' + args.checkpoint)
    observed = read(directory / 'c4t-observed.json')
    assert observed['addins']['executed'] == 21 and observed['addins']['completed'] == 19
    excluded = [r for r in observed['addins']['ledger'] if 'IGE_Loader' in str(r)]
    assert len(excluded) == 1 and excluded[0]['executed'] == 0
    chunks = read(directory / 'm2-lua.json')
    assert not any('Ingame Editor (v 39)' in r.get('path', '') for r in chunks)
    mounts = read(directory / 'm2-mounts.json')
    selected = mounts['profile']
    assert len(selected['mods']) == 8
    assert not any(m['id'] == '170c8ed1-b516-4fe2-b571-befeac39d220' for m in selected['mods'])
    for key in ('include_file_list', 'ordered_mounts', 'root_entries', 'selections'):
        assert 'mods/Ingame Editor (v 39)/' not in json.dumps(mounts[key]), key
    active_calls = [r for r in read(directory / 'm2-calls.json') if r['api'] == 'Modding.GetActivatedMods']
    assert active_calls and all(len(r['results'][0]['value']) == 8 and not r['diagnostic'] for r in active_calls)
    corpus = Corpus(dict(mods=MODS))
    root = MODS / 'Ingame Editor (v 39)'
    descriptor = parse_xml(corpus.read(root / 'Ingame Editor (v 39).modinfo'))
    actions = descriptor.findall('./Actions/OnModActivated/*')
    assert len(actions) == 8 and all(a.tag == 'UpdateDatabase' for a in actions)
    for action in actions:
        data = parse_xml(corpus.read(root / action.text))
        assert all(table.tag.startswith('Language_') for table in data)
    entries = descriptor.findall('./EntryPoints/EntryPoint')
    assert len(entries) == 1 and entries[0].attrib == dict(type='InGameUIAddin', file='IGE_Loader.lua')
    corpus.check_unchanged()
    rows = {r['manifest_id']: r for r in observed['contexts']['ledger']}
    receipt = dict(ige_excluded=True, active_mods=8, addins_executed=21, addins_completed=19,
        excluded_manifest=excluded[0], exclusion_policy=selected['client_mod_exclusions'],
        activated_mod_queries=len(active_calls), installed_ige_data_reads=corpus.reads,
        rows={str(i): {k:rows[i][k] for k in ('instance','complete','chunk_completed','diagnostic_details','xml_sha256','lua_sha256')}
              for i in (19,103)}, frames=[])
    for frame in range(1,4):
        controls = read(directory / f'm2-controls-frame-{frame}.json')
        assert not any('IGE' in (r.get('text') or '') for r in controls)
        bars = [r for r in controls if r['context'] == 'InGame/TopPanel' and r['type'] == 'Bar']
        assert len(bars) == 10 and all(r['draw_status'] == 'DRAWN' for r in bars)
        build = [r for r in controls if r['id'] == 'BuildMeter' and r['type'] == 'TextureBar']
        assert len(build) == 3
        if args.texturebar:
            assert rows[19]['complete'] and rows[103]['complete'] and observed['contexts']['complete'] >= 117
            for row in build:
                assert row['draw_status'] == 'DRAWN' and not row['draw_error']
                state = row['texturebar']
                assert state['direction'] == 'Down' and state['logical_extent'] == [64,256]
                assert state['p'] == 0 and state['percent_assigned'] and state['next_percent_assigned']
                assert state['setter_history'][-1]['piece'] == 'secondary'
                assert state['texture_header']['paired'] and state['uploaded_mip_levels'] == 1
                assert len(state['resource_sha256']) == len(state['index_sha256']) == 64
                primary = state['pieces'][-1]
                assert primary['piece'] == 'primary' and primary['source'] == [0,0,64,0] and primary['degenerate']
                if state['q'] > 0:
                    product = struct.unpack('<f',struct.pack('<f',state['q']*64))[0]
                    height = math.floor(product + .5)
                    second = state['pieces'][0]
                    assert second['piece'] == 'secondary' and second['source'] == [0,0,64,height]
                    assert second['destination'] == row['rect'][:2] + [64,height]
                    assert state['order'] == ['secondary','primary','children']
        receipt['frames'].append(dict(number=frame, controls=identity(directory / f'm2-controls-frame-{frame}.json'),
            build_meters=build, top_panel_bars=bars))
    evidence.setdefault('acceptance', {})[args.checkpoint] = receipt
    data = json.dumps(evidence, indent=2) + '\n'
    assert len(data.encode()) <= 1 << 20
    path.write_text(data, encoding='utf-8')
    print('PASS IGE selection/activation/VFS/addin exclusion; rows 19/103 recorded; TextureBar',args.texturebar)


if __name__ == '__main__':
    main()
