"""C5o H08: private scale-1 M2 profile for FHD comparison with A5 (C4-TEXT-07).

At launcher scale 1 the owner's UI_4K/Fonts holds no TwCenMT page, so the 1x pages are the
UITextures.fpk ones. From the deployed P2 profile (x2 remap by c7d_fonts) this drops every
UI_4K font-page entry and sets scale '1'; the fpk entries are already mounted. No bytes are
copied or rescaled; the P2 profiles are untouched.
"""
import json

from c4b_profile import OUT, identity
from sv_storage import write

SOURCE, TARGET = 'm2-profile.json', 'm2-profile-scale1.json'


def scale1(profile):
    assert profile['launcher_settings']['launcher']['scale'] == '2'
    page = lambda e: isinstance(e, str) and e.startswith('game/Assets/DLC/UI_4K/') and e.lower().endswith('.dds')
    dropped = []
    for mount in profile['mounts_in_registration_order']:
        dropped += [e for e in mount['entries'] if page(e)]
        mount['entries'] = [e for e in mount['entries'] if not page(e)]
    dropped += [e for e in profile['root_entries'] if page(e)]
    profile['root_entries'] = [e for e in profile['root_entries'] if not page(e)]
    profile['launcher_settings']['launcher']['scale'] = '1'
    return dropped


def main():
    probe = {'launcher_settings': {'launcher': {'scale': '2'}}, 'root_entries': ['a.dds', 'game/Assets/DLC/UI_4K/x2/F.dds'],
             'mounts_in_registration_order': [{'entries': ['game/Assets/DLC/UI_4K/x2/F.dds', 'game/Assets/DLC/UI_4K/Fonts/O.lua']}]}
    assert scale1(probe) == ['game/Assets/DLC/UI_4K/x2/F.dds'] * 2 and probe['root_entries'] == ['a.dds']
    assert probe['mounts_in_registration_order'][0]['entries'] == ['game/Assets/DLC/UI_4K/Fonts/O.lua']
    before = identity(OUT / SOURCE)
    profile = json.loads((OUT / SOURCE).read_text())
    dropped = scale1(profile)
    fpk = [e for e in profile['root_entries'] if isinstance(e, str) and e.startswith('game/Resource/DX9/UITextures.fpk::twcenmt')]
    assert dropped and len(fpk) == 60, (len(dropped), len(fpk))
    write(OUT / TARGET, profile)
    assert identity(OUT / SOURCE) == before
    write(OUT / 'c5o-scale1-profile.json', dict(source=before, target=identity(OUT / TARGET), dropped_ui4k_pages=sorted(set(dropped)),
          fpk_font_pages=len(fpk), rule='C4-TEXT-07: scale 1 -> tier 1 -> UITextures.fpk pages; metrics unchanged'))
    print('PASS scale-1 profile:', len(set(dropped)), 'UI_4K page entries dropped,', len(fpk), 'fpk font pages mounted')


if __name__ == '__main__':
    main()
