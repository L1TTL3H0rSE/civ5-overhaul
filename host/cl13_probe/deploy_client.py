"""Replace only private runtime binaries, preserving prior identities in a receipt."""
import argparse
import shutil
from common import WORK,BUNDLE,cl3,configure,disk_wait
from client import RUNTIME


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--name',required=True)
    args=parser.parse_args();configure();out=RUNTIME/'client/out';copies=[]
    names=('civ5core64.dll','civ5core64.lib','CvGameCore_Expansion2.dll','r1_lua.dll','r1_lua.lib',
        'r1_sqlite.dll','zlib1.dll','host-amd64.manifest')
    for name in names:
        source=BUNDLE/name;target=out/'core'/name;before=cl3.info(source)
        disk_wait('CL13 client deploy '+name,WORK/'disk-gates.jsonl')
        previous=cl3.info(target);shutil.copy2(source,target)
        assert cl3.info(source)==before and cl3.info(target)['sha256']==before['sha256']
        copies.append(dict(source=before,previous=previous,copy=cl3.info(target)))
    # The executable imports Lua before it opens the core's module directory.
    shutil.copy2(BUNDLE/'r1_lua.dll',out/'r1_lua.dll')
    for name in ('m2-profile.json','sv-profile.json'):
        path=out/name;profile=cl3.read(path)
        profile['core']['bundle_files']={n:cl3.info(out/'core'/n) for n in names}
        disk_wait('CL13 client profile '+name,WORK/'disk-gates.jsonl');cl3.write(path,profile)
    cl3.write(WORK/(args.name+'-deployment.json'),dict(status='PASS',copies=copies,
        loaded_lua=cl3.info(out/'r1_lua.dll'),client=cl3.info(out/'client.exe')))


if __name__=='__main__':main()
