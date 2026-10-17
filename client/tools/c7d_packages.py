"""Read private-save DLC display metadata with the existing DATA loader."""
import json
from asset_inventory import Corpus, GAME, MODS, parse_xml
from c4b_profile import OUT, REPO, identity
from sv_storage import write


def augment(profile):
    corpus = Corpus({'game': GAME, 'mods': MODS})
    language = profile['provider_state']['active_language']
    rows = {}
    for package in profile['packages']:
        source = GAME / package['descriptor'].removeprefix('game/')
        document = parse_xml(corpus.read(source))
        titles = [e.text for e in document.findall('Name/Value') if e.get('language') == language]
        if len(titles) != 1 or not titles[0] or document.findtext('Version') is None:
            continue  # Missing DATA remains unavailable, never a fabricated title/version.
        guid = document.findtext('GUID').strip('{}').lower()
        assert guid == package['id'].lower()
        rows[guid] = dict(Version=int(document.findtext('Version')), Title=titles[0],
            DescriptionKey='TXT_KEY_' + guid.replace('-', '').upper() + '_DESCRIPTION',
            source=dict(path=package['descriptor'], sha256=identity(source)['sha256']))
    corpus.check_unchanged()
    profile['private_saves']['packages'] = rows


if __name__ == '__main__':
    assert REPO.name == 'civ5-c7d'
    for name in ('m2-profile.json', 'sv-profile.json'):
        path = OUT / name
        profile = json.loads(path.read_text())
        augment(profile)
        write(path, profile)
    print('PASS private DLC display metadata from Corpus descriptor reads')
