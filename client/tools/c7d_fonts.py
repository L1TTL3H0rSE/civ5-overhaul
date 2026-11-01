"""Bind private P2 profiles to the unchanged, hash-qualified x2 font DATA.

The owner's scale-1 launcher can empty the active Fonts directory. Never repair
that directory: select the identical stored tier in our own runtime profiles.
"""
import json
import os
from pathlib import Path

from asset_inventory import Corpus, GAME
from c4b_profile import OUT, REPO, identity
from sv_storage import copy_file, write

PREFIX = 'game/Assets/DLC/UI_4K/Fonts/'


def remap(value, paths):
    if isinstance(value, dict):
        return {key: remap(item, paths) for key, item in value.items()}
    if isinstance(value, list):
        return [remap(item, paths) for item in value]
    return paths.get(value, value) if isinstance(value, str) else value


def main():
    play = os.environ.get('CIV5_PLAY_ROOT')
    assert (REPO.name in ('civ5-c7d', 'civ5-c5h', 'civ5-c5i', 'civ5-c5j', 'civ5-c5k', 'civ5-c5l', 'civ5-c5m', 'civ5-c5n', 'civ5-c5o', 'civ5-c5q', 'civ5-c5r', 'civ5-c5s', 'civ5-c5t', 'civ5-c5u', 'civ5-c5v', 'civ5-c5w', 'civ5-c5x') or play)
    assert OUT.resolve().drive.upper() in (('D:', 'E:') if play else ('E:',))
    assert remap({'entries': ['old', 'keep'], 'n': 2}, {'old': 'new'}) == {
        'entries': ['new', 'keep'], 'n': 2}
    expected = {}
    manifests = []
    for name in ('m1-main-menu-assets.json', 'm2-hud-assets.json'):
        path = REPO / 'client/spec' / name
        manifests.append(identity(path))
        for row in json.loads(path.read_text())['files']:
            if row['path'].startswith(PREFIX) and row['path'].endswith('.dds'):
                assert row['path'] not in expected or expected[row['path']] == row['sha256']
                expected[row['path']] = row['sha256']
    assert expected
    paths = {old: old.replace('/Fonts/', '/x2/') for old in expected}
    corpus = Corpus({'game': GAME})
    for old, target in paths.items():
        assert corpus.record(GAME / target.removeprefix('game/')) == expected[old], target
    corpus.check_unchanged()
    receipt = OUT / 'c7d-font-tier.json'
    assert not receipt.exists(), 'preserve prior deployment receipt'
    profiles = []
    for name in ('c3c-profile.json', 'm2-profile.json', 'sv-profile.json'):
        path = OUT / name
        before = identity(path)
        backup = OUT / ('c7d-before-font-tier-' + name)
        assert not backup.exists()
        copy_file(path, backup)
        profile = json.loads(path.read_text())
        assert profile['launcher_settings']['launcher']['scale'] == '2'
        for key in ('mounts_in_registration_order', 'root_entries'):
            profile[key] = remap(profile[key], paths)
        hashes = profile.setdefault('source_hashes', {})
        for old, target in paths.items():
            assert target not in hashes or hashes[target] == expected[old]
            hashes[target] = expected[old]
        write(path, profile)
        profiles.append(dict(before=before, backup=identity(backup), after=identity(path)))
    corpus.check_unchanged()
    write(receipt, dict(scope='Private P2 mount substitution with identical bytes; no installed DATA, pin or fixture changes.',
        manifests=manifests, profiles=profiles,
        fonts=[dict(declared=old, selected=target, sha256=expected[old]) for old, target in paths.items()]))
    print('PASS', len(paths), 'byte-identical x2 font pages; private profiles only')


if __name__ == '__main__':
    main()
