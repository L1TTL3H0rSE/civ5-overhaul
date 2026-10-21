"""Package the completed CL30 build: binaries, PDBs, build.json and bare-name SHA256SUMS."""
from pathlib import Path
from common import ROOT,WORK,BUNDLE,cl3,configure,copy

CL27=Path('E:/civ5-bundles/cl27')

NAMES=['civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll','civ5host64.exe',
    'civ5core64.pdb','CvGameCore_Expansion2.pdb','r1_lua.pdb','r1_sqlite.pdb','civ5host64.pdb',
    'civ5core64.lib','CvGameCore_Expansion2.lib','r1_lua.lib','r1_sqlite.lib','host-amd64.manifest']


def main():
    import sys
    configure();build_name=sys.argv[1];build=cl3.read(WORK/(build_name+'.json'))
    assert build['status']=='PASS'
    assert {r['name'] for r in build['commands'] if r['exit']==0}>={'civ5core64','civ5core64-link-final'}
    assert all(cl3.info(r['path'])==r for r in build['sources']),'sources changed after the build'
    # CL30 changes host/core only (CL29's rows 70-78 providers, CL30's spy-index check and HasReachedEra, compiled into
    # civ5core64); civ5core64 is rebuilt; every other file is cl27's by hash (prepare30 started the dev bundle from it).
    sums=dict(l.split()[::-1] for l in (CL27/'SHA256SUMS').read_text().splitlines())
    reused=[cl3.info(BUNDLE/n) for n in NAMES if not n.startswith('civ5core64')]
    for row in reused:assert row['sha256']==sums[Path(row['path']).name],row['path']
    target=ROOT/'host/out/cl30';assert not target.exists();target.mkdir()
    copies=[]
    for name in NAMES:copy(BUNDLE/name,target/name,copies)
    recipe=cl3.read(BUNDLE/'build.json')
    recipe.update(completed=True,cl30_builds=[cl3.info(WORK/(build_name+'.json'))],
        cl30_final_files=[r['copy'] for r in copies],cl30_reused_cl27=reused,
        cl30_scope='Incremental open-engine rebuild: civ5core64 ('+build_name+') over hashed retained CL10 objects; '
            'civ5host64, CvGameCore_Expansion2, r1_lua, r1_sqlite and zlib1 reused byte-for-byte from E:/civ5-bundles/cl27 '
            '(their sources are unchanged in CL30; no gamecore relink, no VP patch)')
    cl3.write(target/'build.json',recipe)
    (target/'SHA256SUMS').write_text(''.join(cl3.info(target/n)['sha256']+'  '+n+'\n' for n in NAMES+['build.json']))
    binaries=[cl3.info(target/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')]
    cl3.write(WORK/'final-source-manifest.json',dict(status='PASS',sources=build['sources'],binaries=binaries,
        last_build=cl3.info(WORK/(build_name+'.json'))))
    cl3.write(WORK/'final-package.json',dict(status='PASS',copies=copies,manifest=cl3.info(target/'build.json')))
    print('PASS final CL30 bundle',target.resolve())


if __name__=='__main__':main()
