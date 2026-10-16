"""Supply freshly parsed WonderDefines DATA, not expected ArtInfo registry rows."""
import json
from pathlib import Path

from asset_inventory import MODS
from c4b_profile import OUT, identity
from c4i_art import prepare_art
from sv_storage import copy_file, write


def main():
    config = MODS.parent / 'UnitVisConfig.ini'
    assert not config.exists(), 'C7c absent normal unit-visualization profile no longer applies'
    prepared = prepare_art()
    receipt = json.loads((OUT / 'c4i-art-inputs.json').read_text())
    records = []
    for name in ('m2-profile.json', 'sv-profile.json'):
        path = OUT / name
        original = OUT / ('c4p-pre-art-' + name)
        assert not original.exists(), 'fresh art preparation only'
        copy_file(path, original)
        profile = json.loads(path.read_text())
        assert profile['core']['database']['sha256'] == prepared['database']['sha256']
        profile['c4p_wonder_data'] = dict(files=receipt['files'], rows=prepared['wonder_files'],
            loader=identity(Path(__file__).with_name('c4i_art.py')),
            scope='raw XML fields through own loaders; registry construction remains in client.exe')
        write(path, profile)
        records.append(dict(before=identity(original), after=identity(path)))
    write(OUT / 'c4p-art-preparation.json', dict(profiles=records, sources=receipt,
        unitvis=dict(path=str(config), exists=False),
        mode='Client must establish ReloadUnitSystem=1 from its actual active-mod registry before constructing flags2'))
    print('PASS seven hashed WonderDefines sources; absent UnitVisConfig; no expected registries supplied')


if __name__ == '__main__':
    main()
