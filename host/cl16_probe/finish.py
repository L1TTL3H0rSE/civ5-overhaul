"""Package the completed CL16 build: binaries, PDBs, build.json and bare-name SHA256SUMS."""
from pathlib import Path
from common import ROOT,WORK,BUNDLE,cl3,configure,copy

NAMES=['civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll','civ5host64.exe',
    'civ5core64.pdb','CvGameCore_Expansion2.pdb','r1_lua.pdb','r1_sqlite.pdb','civ5host64.pdb',
    'civ5core64.lib','CvGameCore_Expansion2.lib','r1_lua.lib','r1_sqlite.lib','host-amd64.manifest']


def main():
    configure();build=cl3.read(WORK/'build-04.json')
    assert build['status']=='PASS'
    assert {r['name'] for r in build['commands'] if r['exit']==0}>={'civ5core64','civ5core64-link-final'}
    assert all(cl3.info(r['path'])==r for r in build['sources']),'sources changed after the build'
    # host.cpp includes none of the CL16-changed core files: CL15's civ5host64 is current (reused by hash).
    reused=cl3.read(WORK/'reuse-cl15.json')
    target=ROOT/'host/out/cl16';assert not target.exists();target.mkdir()
    copies=[]
    for name in NAMES:copy(BUNDLE/name,target/name,copies)
    recipe=cl3.read(BUNDLE/'build.json')
    recipe.update(completed=True,cl16_builds=[cl3.info(WORK/'build-04.json')],
        cl16_final_files=[r['copy'] for r in copies],cl16_reused_cl15=[r['copy'] for r in reused['copies']],
        cl16_scope='Incremental open-engine rebuild: civ5core64 (build-04) over hashed retained CL10 objects (db_x64 recompiled '
            'in build-01, unchanged source); CvGameCore_Expansion2, r1_lua, r1_sqlite, zlib1 and civ5host64 reused byte-for-byte from '
            'E:/civ5-bundles/cl15 (their sources are unchanged in CL16; no gamecore relink)')
    cl3.write(target/'build.json',recipe)
    (target/'SHA256SUMS').write_text(''.join(cl3.info(target/n)['sha256']+'  '+n+'\n' for n in NAMES+['build.json']))
    binaries=[cl3.info(target/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')]
    cl3.write(WORK/'final-source-manifest.json',dict(status='PASS',sources=build['sources'],binaries=binaries,
        last_build=cl3.info(WORK/'build-04.json')))
    cl3.write(WORK/'final-package.json',dict(status='PASS',copies=copies,manifest=cl3.info(target/'build.json')))
    print('PASS final CL16 bundle',target.resolve())


if __name__=='__main__':main()
