"""Package the completed CL25 build: binaries, PDBs, build.json and bare-name SHA256SUMS."""
from pathlib import Path
from common import ROOT,WORK,BUNDLE,cl3,configure,copy

NAMES=['civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll','civ5host64.exe',
    'civ5core64.pdb','CvGameCore_Expansion2.pdb','r1_lua.pdb','r1_sqlite.pdb','civ5host64.pdb',
    'civ5core64.lib','CvGameCore_Expansion2.lib','r1_lua.lib','r1_sqlite.lib','host-amd64.manifest']


def main():
    import sys
    configure();build_name=sys.argv[1];build=cl3.read(WORK/(build_name+'.json'))
    assert build['status']=='PASS'
    assert {r['name'] for r in build['commands'] if r['exit']==0}>={'civ5core64','civ5core64-link-final'}
    assert all(cl3.info(r['path'])==r for r in build['sources']),'sources changed after the build'
    # CL25 changes host/core and the shared move check (actions.h/player_move.h, compiled into civ5core64); civ5core64 is
    # rebuilt; civ5host64 (the standalone host process, not rebuilt), CvGameCore_Expansion2, r1_lua, r1_sqlite and zlib1 are CL24's by hash.
    reused=cl3.read(WORK/'reuse-cl24.json')
    for row in reused['copies']:
        if not Path(row['copy']['path']).name.startswith('civ5core64'):
            assert cl3.info(row['copy']['path'])['sha256']==row['copy']['sha256'],row['copy']['path']
    target=ROOT/'host/out/cl25';assert not target.exists();target.mkdir()
    copies=[]
    for name in NAMES:copy(BUNDLE/name,target/name,copies)
    recipe=cl3.read(BUNDLE/'build.json')
    recipe.update(completed=True,cl25_builds=[cl3.info(WORK/(build_name+'.json'))],
        cl25_final_files=[r['copy'] for r in copies],cl25_reused_cl24=[r['copy'] for r in reused['copies']],
        cl25_scope='Incremental open-engine rebuild: civ5core64 ('+build_name+') over hashed retained CL10 objects; '
            'civ5host64, CvGameCore_Expansion2, r1_lua, r1_sqlite and zlib1 reused byte-for-byte from E:/civ5-bundles/cl24 '
            '(their sources are unchanged in CL25; no gamecore relink, no VP patch)')
    cl3.write(target/'build.json',recipe)
    (target/'SHA256SUMS').write_text(''.join(cl3.info(target/n)['sha256']+'  '+n+'\n' for n in NAMES+['build.json']))
    binaries=[cl3.info(target/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')]
    cl3.write(WORK/'final-source-manifest.json',dict(status='PASS',sources=build['sources'],binaries=binaries,
        last_build=cl3.info(WORK/(build_name+'.json'))))
    cl3.write(WORK/'final-package.json',dict(status='PASS',copies=copies,manifest=cl3.info(target/'build.json')))
    print('PASS final CL25 bundle',target.resolve())


if __name__=='__main__':main()
