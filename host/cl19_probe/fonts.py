"""Apply C7d's hash-qualified x2 font selection to CL14 private runtime profiles."""
import sys
from common import ROOT,WORK,cl3,configure,copy,disk_wait
from client import RUNTIME


def main():
    configure();sys.path.insert(0,str(RUNTIME/'client/tools'))
    from asset_inventory import Corpus,GAME
    from c7d_fonts import remap,PREFIX
    expected={};manifests=[]
    for name in ('m1-main-menu-assets.json','m2-hud-assets.json'):
        path=ROOT/'client/spec'/name;manifests.append(cl3.info(path))
        for row in cl3.read(path)['files']:
            if row['path'].startswith(PREFIX) and row['path'].endswith('.dds'):
                assert expected.get(row['path'],row['sha256'])==row['sha256']
                expected[row['path']]=row['sha256']
    assert expected
    paths={old:old.replace('/Fonts/','/x2/') for old in expected}
    corpus=Corpus({'game':GAME});fonts=[]
    for old,target in paths.items():
        source=GAME/target.removeprefix('game/')
        assert corpus.record(source)==expected[old],target
        fonts.append(dict(declared=old,selected=target,source=cl3.info(source)))
    corpus.check_unchanged();copies=[];profiles=[]
    for name in ('c3c-profile.json','m2-profile.json','sv-profile.json'):
        path=RUNTIME/'client/out'/name;before=cl3.info(path)
        copy(path,WORK/('before-font-tier-'+name),copies)
        profile=cl3.read(path)
        assert profile['launcher_settings']['launcher']['scale']=='2'
        for key in ('mounts_in_registration_order','root_entries'):profile[key]=remap(profile[key],paths)
        hashes=profile.setdefault('source_hashes',{})
        for old,target in paths.items():
            assert hashes.get(target,expected[old])==expected[old]
            hashes[target]=expected[old]
        disk_wait('CL14 private font profile',WORK/'disk-gates.jsonl');cl3.write(path,profile)
        profiles.append(dict(before=before,after=cl3.info(path)))
    corpus.check_unchanged()
    cl3.write(WORK/'font-tier.json',dict(status='PASS',manifests=manifests,fonts=fonts,profiles=profiles,
        backups=copies,unchanged_helper=cl3.info(ROOT/'client/tools/c7d_fonts.py'),
        scope='Existing C7d selection of identical x2 DATA; private CL14 profiles only. No installed files, pins, fixtures or client source changed.'))
    print('PASS',len(fonts),'hash-identical x2 font pages; native M1/M3 verification remains separate')


if __name__=='__main__':main()
