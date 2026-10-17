"""Freeze an explicitly incomplete package when the 8192 MiB gamecore link cannot be admitted.

This never substitutes a mismatched PDB or calls the retained gamecore a CL12 rebuild.
The binary set can still receive honest final-package regression receipts.
"""
import argparse
from common import ROOT,WORK,BUNDLE,CL11,cl3,configure,copy


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--build',required=True)
    args=parser.parse_args();configure();build=cl3.read(WORK/(args.build+'.json'))
    assert build['status']=='PASS'
    assert all(cl3.info(r['path'])==r for r in build['sources']), 'sources changed after the host/core build'
    gamecore=cl3.info(BUNDLE/'CvGameCore_Expansion2.dll')
    assert gamecore['sha256']==cl3.info(CL11/'CvGameCore_Expansion2.dll')['sha256']
    target=ROOT/'host/out/cl12';assert not target.exists();target.mkdir()
    names=['civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll','civ5host64.exe',
        'civ5core64.pdb','r1_lua.pdb','r1_sqlite.pdb','civ5host64.pdb',
        'civ5core64.lib','r1_lua.lib','r1_sqlite.lib','host-amd64.manifest']
    copies=[]
    for name in names:copy(BUNDLE/name,target/name,copies)
    limits=['43-civ gamecore rebuild NOT RUN: 8192 MiB free-commit admission unavailable',
        'Accepted CL11 gamecore retained byte-for-byte; its matching PDB is unavailable, so no gamecore PDB/import library is substituted',
        'Nested String formatter source and library-only vectors are implemented/tested; updated gamecore delivery remains NOT RUN',
        'No Civ5CL12ResumeRead export in the retained gamecore; frame-only standalone continuation is measured separately',
        'Source manifest freezes reviewed source identities; it does not claim these sources were all linked into the retained CL11 gamecore']
    package=dict(task='CL12',status='PARTIAL',completed=False,major_civs=43,jobs=2,native_slots=1,
        sources=build['sources'],host_core_build=cl3.info(WORK/(args.build+'.json')),
        retained_gamecore=cl3.info(CL11/'CvGameCore_Expansion2.dll'),files=[r['copy'] for r in copies],limits=limits)
    cl3.write(target/'build.json',package)
    (target/'SHA256SUMS').write_text(''.join(cl3.info(target/n)['sha256']+'  '+n+'\n' for n in names+['build.json']))
    binaries=[cl3.info(target/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')]
    cl3.write(WORK/'final-source-manifest.json',dict(status='PASS',sources=build['sources'],binaries=binaries,
        package_status='PARTIAL',limits=limits,last_build=cl3.info(WORK/(args.build+'.json'))))
    cl3.write(WORK/'final-package.json',dict(status='PARTIAL',copies=copies,manifest=cl3.info(target/'build.json'),limits=limits))
    print('PARTIAL package frozen; retained CL11 gamecore and missing matching gamecore PDB are explicit',flush=True)


if __name__=='__main__':main()
