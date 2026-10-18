"""Package the completed CL17 build: binaries, PDBs, build.json and bare-name SHA256SUMS."""
from pathlib import Path
from common import ROOT,WORK,BUNDLE,cl3,configure,copy

NAMES=['civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll','civ5host64.exe',
    'civ5core64.pdb','CvGameCore_Expansion2.pdb','r1_lua.pdb','r1_sqlite.pdb','civ5host64.pdb',
    'civ5core64.lib','CvGameCore_Expansion2.lib','r1_lua.lib','r1_sqlite.lib','host-amd64.manifest']


def main():
    configure();build=cl3.read(WORK/'final-build-01.json')
    assert build['status']=='PASS'
    assert {r['name'] for r in build['commands'] if r['exit']==0}>={'host','civ5core64','civ5host64-link-final','civ5core64-link-final'}
    assert all(cl3.info(r['path'])==r for r in build['sources']),'sources changed after the build'
    # host.cpp includes core/lua_bridge_adapters.h (changed in CL17): civ5host64 is rebuilt; the rest is CL16's by hash.
    reused=cl3.read(WORK/'reuse-cl16.json')
    target=ROOT/'host/out/cl17';assert not target.exists();target.mkdir()
    copies=[]
    for name in NAMES:copy(BUNDLE/name,target/name,copies)
    recipe=cl3.read(BUNDLE/'build.json')
    recipe.update(completed=True,cl17_builds=[cl3.info(WORK/'final-build-01.json')],
        cl17_final_files=[r['copy'] for r in copies],cl17_reused_cl16=[r['copy'] for r in reused['copies']],
        cl17_scope='Incremental open-engine rebuild: civ5core64 and civ5host64 (final-build-01) over hashed retained CL10 objects '
            '(db_x64 recompiled in build-02, unchanged source); CvGameCore_Expansion2, r1_lua, r1_sqlite and zlib1 reused byte-for-byte from '
            'E:/civ5-bundles/cl16 (their sources are unchanged in CL17; no gamecore relink)')
    cl3.write(target/'build.json',recipe)
    (target/'SHA256SUMS').write_text(''.join(cl3.info(target/n)['sha256']+'  '+n+'\n' for n in NAMES+['build.json']))
    binaries=[cl3.info(target/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')]
    cl3.write(WORK/'final-source-manifest.json',dict(status='PASS',sources=build['sources'],binaries=binaries,
        last_build=cl3.info(WORK/'build-04.json')))
    cl3.write(WORK/'final-package.json',dict(status='PASS',copies=copies,manifest=cl3.info(target/'build.json')))
    print('PASS final CL17 bundle',target.resolve())


if __name__=='__main__':main()
