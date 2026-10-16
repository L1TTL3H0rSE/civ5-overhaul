"""Mount bounded eligible Pak declarations in the private M2/SV profiles."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from asset_inventory import Corpus, GAME, parse_xml
from c4b_profile import OUT, REPO, identity
import fpk_probe
from sv_gate import disk_gate
from sv_storage import copy_file, write


def eligible(profile, row):
    return (row['available'] and row['owned'] and row['active'].get('2', False)
        and row['descriptor'].removeprefix('game/Assets/DLC/') in profile['eligible_descriptors_in_order'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mongol-tail', action='store_true', help='apply the same declared-Pak algorithm to the reached TechTree atlas')
    args = parser.parse_args()
    contract = next(r for r in json.loads((REPO / 'client/spec/c7c-tail.json').read_text())['rows'] if r['row'] == 71)
    # Reached after the era-art receiver succeeded. Descriptor/Pak identities
    # were read through Corpus; the portrait is in the sealed M2 DATA envelope.
    if args.mongol_tail:
        contract = dict(descriptor=dict(path='game/Assets/DLC/DLC_01/Mongol.Civ5Pkg', bytes=2492,
            sha256='07433c297643f3fcb79a1a169e802c144015db306a7be1ca04b2a467fb352ffd'),
            package=dict(steam_app='16865', paks=['MongolModels.fpk', 'MongolGehghis_KhanTextures.fpk']),
            packed_candidates=[dict(container='game/Resource/DX9/MongolGehghis_KhanTextures.fpk',
                container_sha256='9cdd7ed6d6a134deb715a2ab3b92905f089cb49d9304c7f04aa22d957e180811',
                entry='unitportraits45_dlc_01.dds', bytes=6588,
                sha256='2deab1630b855f6c055c01a0583e5eaa343cb45d79bdfc9178dcdf30efe42a41')])
        envelope = json.loads((REPO / 'client/spec/m2-hud-assets.json').read_text())
        def contains(value):
            if isinstance(value, dict):
                expected = contract['packed_candidates'][0]
                return (value.get('path') == expected['container'] + '::' + expected['entry']
                    and value.get('sha256') == expected['sha256']) or any(contains(v) for v in value.values())
            return isinstance(value, list) and any(contains(v) for v in value)
        assert contains(envelope), 'reached portrait absent from sealed M2 DATA envelope'
    prefix = 'c4p-mongol-paks' if args.mongol_tail else 'c4p-paks'
    corpus = Corpus(dict(game=GAME))
    records = []
    for name in ('m2-profile.json', 'sv-profile.json'):
        path = OUT / name
        profile = json.loads(path.read_text())
        original = OUT / (prefix + '-before-' + name if args.mongol_tail else 'c4p-pre-paks-' + name)
        assert not original.exists(), 'fresh profile adaptation only; preserve earlier receipt'
        copy_file(path, original)
        descriptor = contract['descriptor']
        package = next(p for p in profile['packages'] if p['descriptor'] == descriptor['path'])
        assert eligible(profile, package), 'package is not eligible in this supplied activation profile'
        raw = corpus.read(GAME / descriptor['path'].removeprefix('game/'))
        assert hashlib.sha256(raw).hexdigest() == descriptor['sha256'] and len(raw) == descriptor['bytes']
        xml = parse_xml(raw)
        assert xml.findtext('GUID').strip('{}').lower() == package['id'].lower()
        assert xml.findtext('SteamApp') == contract['package']['steam_app']
        declared = [f.text for f in xml.findall('Paks/File')]
        assert declared == contract['package']['paks']
        entries, containers = [], []
        for filename in declared:
            stem = Path(filename.replace('\\', '/')).stem
            candidates = [GAME / f'Resource/{kind}/{stem}.fpk' for kind in ('DX9', 'Common')]
            container = next((p for p in candidates if p.is_file()), None)
            assert container is not None, 'declared Pak is unavailable: ' + filename
            corpus.record(container)
            table = fpk_probe.inspect(container)['entries']
            key = corpus.key(container)
            entries.extend(key + '::' + r['name'] for r in table)
            containers.append(dict(path=key, sha256=corpus.reads[key][1], bytes=container.stat().st_size, entries=len(table)))
            for expected in contract['packed_candidates']:
                if expected['container'] != key:
                    continue
                assert expected['container_sha256'] == corpus.reads[key][1]
                hits = [r for r in table if r['name'].lower() == expected['entry'].lower()]
                assert len(hits) == 1
                payload = fpk_probe.payload(container, hits[0])
                assert len(payload) == expected['bytes'] and hashlib.sha256(payload).hexdigest() == expected['sha256']
                profile['source_hashes'][key + '::' + hits[0]['name']] = expected['sha256']
        mount = dict(name=descriptor['path'] + ':Paks', active=True, override=True, entries=entries,
            qualification='C7-MTAIL-03/04 declared-Pak algorithm; supplied eligible activation; no cold Steam entitlement claim')
        assert not any(m['name'] == mount['name'] for m in profile['mounts_in_registration_order'])
        # A unique asset has no cross-container winner to guess. Retain all old mount order.
        profile['mounts_in_registration_order'].insert(0, mount)
        profile['source_hashes'][descriptor['path']] = descriptor['sha256']
        profile['c4p_mongol_paks' if args.mongol_tail else 'c4p_denmark_paks'] = dict(package=copy.deepcopy(package), containers=containers,
            low_memory_mode='NOT SELECTED: existing supplied normal profile', rules=['C7-MTAIL-03', 'C7-MTAIL-04'])
        write(path, profile)
        records.append(dict(before=identity(original), after=identity(path), package=package, containers=containers))
    corpus.check_unchanged()
    write(OUT / (prefix + '.json'), dict(profiles=records, reads=corpus.reads,
        scope='Only the named eligible package declarations; original physical DDS dimensions retained'))
    print('PASS eligible declarations and exact atlas payload; both M2/SV profiles updated:', prefix)


if __name__ == '__main__':
    main()
