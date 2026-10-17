"""Package the completed CL14 build: binaries, PDBs, build.json and bare-name SHA256SUMS."""
from pathlib import Path
from common import ROOT,WORK,BUNDLE,cl3,configure,copy

NAMES=['civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll','civ5host64.exe',
    'civ5core64.pdb','CvGameCore_Expansion2.pdb','r1_lua.pdb','r1_sqlite.pdb','civ5host64.pdb',
    'civ5core64.lib','CvGameCore_Expansion2.lib','r1_lua.lib','r1_sqlite.lib','host-amd64.manifest']


def main():
    configure();first,build=cl3.read(WORK/'build-01.json'),cl3.read(WORK/'build-02.json')
    assert first['status']==build['status']=='PASS'
    assert {r['name'] for r in first['commands'] if r['exit']==0}>={'civ5host64-link-final','db_x64','host'}
    assert {r['name'] for r in build['commands'] if r['exit']==0}>={'civ5core64','civ5core64-link-final'}
    assert all(cl3.info(r['path'])==r for r in build['sources']),'sources changed after the build'
    # host.cpp does not include the CL14-changed core files: build-01's host objects are current.
    reused=cl3.read(WORK/'reuse-cl13.json')
    target=ROOT/'host/out/cl14';assert not target.exists();target.mkdir()
    copies=[]
    for name in NAMES:copy(BUNDLE/name,target/name,copies)
    recipe=cl3.read(BUNDLE/'build.json')
    recipe.update(completed=True,cl14_builds=[cl3.info(WORK/'build-01.json'),cl3.info(WORK/'build-02.json')],
        cl14_final_files=[r['copy'] for r in copies],cl14_reused_cl13=[r['copy'] for r in reused['copies']],
        cl14_scope='Incremental open-engine rebuild: db_x64/host/civ5host64 (build-01) and civ5core64 (build-02) over hashed '
            'retained CL10 objects; CvGameCore_Expansion2, r1_lua and r1_sqlite reused byte-for-byte from E:/civ5-bundles/cl13 '
            '(their sources are unchanged in CL14; no gamecore relink); zlib copied')
    cl3.write(target/'build.json',recipe)
    (target/'SHA256SUMS').write_text(''.join(cl3.info(target/n)['sha256']+'  '+n+'\n' for n in NAMES+['build.json']))
    binaries=[cl3.info(target/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')]
    cl3.write(WORK/'final-source-manifest.json',dict(status='PASS',sources=build['sources'],binaries=binaries,
        last_build=cl3.info(WORK/'build-02.json')))
    cl3.write(WORK/'final-package.json',dict(status='PASS',copies=copies,manifest=cl3.info(target/'build.json')))
    print('PASS final CL14 bundle',target.resolve())


if __name__=='__main__':main()
