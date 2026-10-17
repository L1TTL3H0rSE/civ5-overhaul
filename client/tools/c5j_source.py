"""Print an installed UI source (profile key, e.g. 'mods/(3a) .../NotificationPanel.lua') through the hashed Corpus loader.

Usage: c5j_source.py KEY [REGEX]  -> numbered lines (only matches when REGEX is given); hash checked against the profile.
"""
import json
import re
import sys

from asset_inventory import GAME, MODS, Corpus
from c4b_profile import OUT, identity


def main():
    key, pattern = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
    expected = json.loads((OUT / 'm2-profile.json').read_text())['source_hashes'][key]
    root, rest = key.split('/', 1)
    corpus = Corpus({'game': GAME, 'mods': MODS})
    path = (GAME if root == 'game' else MODS) / rest
    data = corpus.read(path)
    assert corpus.record(path) == expected, 'source differs from the frozen profile: ' + key
    corpus.check_unchanged()
    for number, line in enumerate(data.decode('utf-8', 'replace').splitlines(), 1):
        if pattern is None or re.search(pattern, line):
            print(f'{number}: {line}')


if __name__ == '__main__':
    main()
