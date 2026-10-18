"""Package the completed CL15 build: binaries, PDBs, build.json and bare-name SHA256SUMS."""
from pathlib import Path
from common import ROOT,WORK,BUNDLE,cl3,configure,copy

NAMES=['civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll','civ5host64.exe',
    'civ5core64.pdb','CvGameCore_Expansion2.pdb','r1_lua.pdb','r1_sqlite.pdb','civ5host64.pdb',
    'civ5core64.lib','CvGameCore_Expansion2.lib','r1_lua.lib','r1_sqlite.lib','host-amd64.manifest']


def main():
    configure();first,build=cl3.read(WORK/'build-03.json'),cl3.read(WORK/'build-05.json')
    assert first['status']==build['status']=='PASS'
    assert {r['name'] for r in first['commands'] if r['exit']==0}>={'db_x64','civ5core64-link-final'}
    assert {r['name'] for r in build['commands'] if r['exit']==0}>={'civ5core64','civ5core64-link-final'}
    assert all(cl3.info(r['path'])==r for r in build['sources']),'sources changed after the build'
    # host.cpp includes none of the CL15-changed core files: CL14's civ5host64 is current (reused by hash).
    reused=cl3.read(WORK/'reuse-cl14.json')
    target=ROOT/'host/out/cl15';assert not target.exists();target.mkdir()
    copies=[]
    for name in NAMES:copy(BUNDLE/name,target/name,copies)
    recipe=cl3.read(BUNDLE/'build.json')
    recipe.update(completed=True,cl15_builds=[cl3.info(WORK/'build-03.json'),cl3.info(WORK/'build-05.json')],
        cl15_final_files=[r['copy'] for r in copies],cl15_reused_cl14=[r['copy'] for r in reused['copies']],
        cl15_scope='Incremental open-engine rebuild: db_x64 (build-03) and civ5core64 (build-05) over hashed retained CL10 '
            'objects; CvGameCore_Expansion2, r1_lua, r1_sqlite, zlib1 and civ5host64 reused byte-for-byte from '
            'E:/civ5-bundles/cl14 (their sources are unchanged in CL15; no gamecore relink)')
    cl3.write(target/'build.json',recipe)
    (target/'SHA256SUMS').write_text(''.join(cl3.info(target/n)['sha256']+'  '+n+'\n' for n in NAMES+['build.json']))
    binaries=[cl3.info(target/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')]
    cl3.write(WORK/'final-source-manifest.json',dict(status='PASS',sources=build['sources'],binaries=binaries,
        last_build=cl3.info(WORK/'build-05.json')))
    cl3.write(WORK/'final-package.json',dict(status='PASS',copies=copies,manifest=cl3.info(target/'build.json')))
    print('PASS final CL15 bundle',target.resolve())


if __name__=='__main__':main()
