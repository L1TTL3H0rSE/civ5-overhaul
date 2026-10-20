"""Start the CL25 dev bundle from CL24's binaries by hash (gamecore, Lua, SQLite, core, host exe)."""
from pathlib import Path
from common import WORK,BUNDLE,cl3,configure,copy

CL13=Path('E:/civ5-bundles/cl24')
NAMES=('CvGameCore_Expansion2.dll','CvGameCore_Expansion2.pdb','CvGameCore_Expansion2.lib',
    'r1_lua.dll','r1_lua.pdb','r1_lua.lib','r1_sqlite.dll','r1_sqlite.pdb','r1_sqlite.lib',
    'civ5core64.dll','civ5core64.pdb','civ5core64.lib','civ5host64.exe','civ5host64.pdb','zlib1.dll','host-amd64.manifest')


def main():
    configure();sums=dict(l.split()[::-1] for l in (CL13/'SHA256SUMS').read_text().splitlines())
    receipts=[]
    for name in NAMES:
        assert cl3.info(CL13/name)['sha256']==sums[name],name
        replaced=cl3.info(BUNDLE/name);(BUNDLE/name).unlink()
        copy(CL13/name,BUNDLE/name,receipts);receipts[-1]['replaced_cl10_copy']=replaced
    cl3.write(WORK/'reuse-cl24.json',dict(status='PASS',source=str(CL13),copies=receipts))
    print('PASS reused',len(receipts),'CL24 files by hash')


if __name__=='__main__':main()
