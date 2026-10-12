"""Read the seven qualified WonderDefines DATA sources through the own loaders."""
import hashlib
import json
from pathlib import Path
import subprocess
from functools import lru_cache

from asset_inventory import Corpus, GAME, MODS, parse_xml
from c4b_profile import OUT, identity, write
import fpk_probe


@lru_cache(maxsize=1)
def prepare_art():
    raw = subprocess.check_output(['git', 'show', '0f3ae4b:client/spec/art-registries.json'])
    contract = json.loads(raw)
    profile = json.loads((OUT / 'm2-profile.json').read_text())
    database = profile['core']['database']
    assert identity(Path(database['path']))['sha256'] == contract['database']['sha256']
    corpus = Corpus(dict(game=GAME, mods=MODS))
    files, identities = [], []
    for row in contract['wonder_files']:
        key = row['path']
        if '!' in key:
            package, entry_name = key.split('!', 1)
            path = GAME / package.removeprefix('game/')
            corpus.record(path)
            entries = [e for e in fpk_probe.inspect(path)['entries'] if e['name'] == entry_name]
            assert len(entries) == 1
            data = fpk_probe.payload(path, entries[0])
        else:
            path = GAME / key.removeprefix('game/')
            data = corpus.read(path)
        assert hashlib.sha256(data).hexdigest() == row['sha256'], key
        root = parse_xml(data)
        records = []
        for element in root.iter('WonderArtInfo'):
            states = []
            for state in element.iter('WonderArtState'):
                states.append(dict(fScale=state.findtext('fScale'), Granny=state.findtext('Granny')))
            records.append(dict(Type=element.findtext('Type'), WonderArtStates=states))
        assert len(records) == row['rows'] and all(r['Type'] and r['WonderArtStates'] for r in records), (key, root.tag, len(records))
        files.append(records)
        identities.append(dict(path=key, bytes=len(data), sha256=row['sha256'], records=len(records)))
    corpus.check_unchanged()
    prepared = dict(database=database, sqlite=profile['core']['bundle_files']['r1_sqlite.dll'], wonder_files=files)
    write(OUT / 'c4i-art-inputs.json', dict(contract_revision='0f3ae4b',
        contract_sha256=hashlib.sha256(raw).hexdigest(), database=database,
        files=identities, reads=corpus.reads,
        scope='raw DATA for fresh construction with explicitly supplied graphics parameters; owner final mode remains MEASURE-C4J-ART-MODE'))
    return prepared


if __name__ == '__main__':
    prepared = prepare_art()
    print('PASS', sum(map(len, prepared['wonder_files'])), 'WonderArtInfo rows from seven hashed DATA sources')
