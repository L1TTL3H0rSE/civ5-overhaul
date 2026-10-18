"""Print an installed UI source (profile key, e.g. 'mods/(3a) .../NotificationPanel.lua') through the hashed Corpus loader.

Usage: c5j_source.py KEY [REGEX]  -> numbered lines (only matches when REGEX is given); hash checked against the profile.
       c5j_source.py '*' REGEX  -> KEY:line: matches over every frozen .lua/.xml source (C5k listener census).
"""
import json
import re
import sys

from asset_inventory import GAME, MODS, Corpus
from c4b_profile import OUT, identity


def main():
    key, pattern = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
    hashes = json.loads((OUT / 'm2-profile.json').read_text())['source_hashes']
    keys = [k for k in hashes if k.lower().endswith(('.lua', '.xml'))] if key == '*' else [key]
    assert key != '*' or pattern, 'census needs a REGEX'
    corpus = Corpus({'game': GAME, 'mods': MODS})
    for key in keys:
        root, rest = key.split('/', 1)
        path = (GAME if root == 'game' else MODS) / rest
        data = corpus.read(path)
        assert corpus.record(path) == hashes[key], 'source differs from the frozen profile: ' + key
        for number, line in enumerate(data.decode('utf-8', 'replace').splitlines(), 1):
            if pattern is None or re.search(pattern, line):
                print(f'{key}:{number}: {line}' if len(keys) > 1 else f'{number}: {line}')
    corpus.check_unchanged()


if __name__ == '__main__':
    main()
