"""Package the completed CL13 build: binaries, PDBs, build.json and bare-name SHA256SUMS."""
from common import ROOT,WORK,BUNDLE,cl3,configure,copy

NAMES=['civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll','civ5host64.exe',
    'civ5core64.pdb','CvGameCore_Expansion2.pdb','r1_lua.pdb','r1_sqlite.pdb','civ5host64.pdb',
    'civ5core64.lib','CvGameCore_Expansion2.lib','r1_lua.lib','r1_sqlite.lib','host-amd64.manifest']


def main():
    configure();build=cl3.read(WORK/'build-01.json');assert build['status']=='PASS'
    assert {r['name'] for r in build['commands'] if r['exit']==0}>={'CvGameCore_Expansion2-link-final',
        'civ5core64-link-final','civ5host64-link-final','r1_lua-link','r1_sqlite-link'}
    assert all(cl3.info(r['path'])==r for r in build['sources']),'sources changed after the build'
    target=ROOT/'host/out/cl14';assert not target.exists();target.mkdir()
    copies=[]
    for name in NAMES:copy(BUNDLE/name,target/name,copies)
    recipe=cl3.read(BUNDLE/'build.json')
    recipe.update(completed=True,cl13_build=cl3.info(WORK/'build-01.json'),cl13_final_files=[r['copy'] for r in copies],
        cl13_scope='Incremental open-engine rebuild: host/core, Lua, SQLite and the 43-civ CvGameCore relinked with CL12/CL13 '
            'host objects over hashed retained CL10 VP objects; no fresh full VP compilation; zlib copied')
    cl3.write(target/'build.json',recipe)
    (target/'SHA256SUMS').write_text(''.join(cl3.info(target/n)['sha256']+'  '+n+'\n' for n in NAMES+['build.json']))
    binaries=[cl3.info(target/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')]
    cl3.write(WORK/'final-source-manifest.json',dict(status='PASS',sources=build['sources'],binaries=binaries,
        last_build=cl3.info(WORK/'build-01.json')))
    cl3.write(WORK/'final-package.json',dict(status='PASS',copies=copies,manifest=cl3.info(target/'build.json')))
    print('PASS final CL13 bundle',target.resolve())


if __name__=='__main__':main()
