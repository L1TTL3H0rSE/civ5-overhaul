"""Verify C4e source identities and initialize this client's current options from DATA."""
import hashlib
import json

from asset_inventory import Corpus, GAME, MODS
from c3c_profile import ini, options_from_ini
from c4b_profile import OUT, REPO, write, identity


def main():
    corpus = Corpus({'game': GAME, 'mods': MODS, 'user': MODS.parent})
    index = json.loads((REPO / 'client/spec/c4e-source-index.json').read_text())
    checked = []
    for row in index['files']:
        root, relative = row['path'].split('/', 1)
        if root not in ('game', 'mods'):
            continue
        data = corpus.read(corpus.roots[root] / relative)
        assert len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['sha256'], row['path']
        checked.append(row['id'])
    user = ini(corpus, MODS.parent / 'UserSettings.ini')
    graphics = ini(corpus, MODS.parent / 'GraphicsSettingsDX11.ini')
    current = options_from_ini(user, graphics)
    for name in ('ResourceOn', 'ShowTradeOn', 'GridOn', 'YieldOn', 'HideTouchHelp'):
        value = user['GameSettings'][name]
        assert value in ('0', '1'), name
        current['Get' + name] = bool(int(value))
    # Persisted resolution indices have a separate native mode-list boundary.
    resume = json.loads((OUT / 'sv-profile.json').read_text())['sv_resume_choices']
    for filename in ('m2-profile.json', 'sv-profile.json'):
        profile = json.loads((OUT / filename).read_text())
        state = profile['provider_state']
        current['GetResolution'] = state['committed_options']['GetResolution']
        state['current_options'] = current
        profile['sv_resume_choices'] = resume
        profile['provenance']['c4f_current_options'] = 'own client initialized from whitelisted persisted DATA; native loaded values NOT VERIFIED; cache retained separately'
        profile['c4f_source_check'] = dict(index=identity(REPO / 'client/spec/c4e-source-index.json'), checked_ids=checked)
        write(OUT / filename, profile)
    corpus.check_unchanged()
    write(OUT / 'c4f-source-check.json', dict(checked_ids=checked, reads=corpus.reads))
    camera = json.loads((OUT / 'sv-camera.json').read_text())
    camera.update(name='C6c-declared-C6b-camera-v1', label='declared test camera',
                  phaseU=0, overlay='normal', grid=False, target=dict(format='RGBA8 UNORM', samples=1))
    write(OUT / 'sv-c4f-camera.json', camera)
    print(f'C4e source identities verified: {len(checked)}; current options: {len(current)}')


if __name__ == '__main__':
    main()
