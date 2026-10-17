"""Serialize the baseline and CL12 gamecore links, then package final files only."""
import os
import shutil
import subprocess
import sys
import time
from common import ROOT,WORK,BUNDLE,cl3,configure,copy,disk_wait,memory_gate


def main():
    configure();receipt=WORK/'baseline-links.json'
    while not receipt.exists():
        memory_gate.check_deadline('await baseline gamecore link')
        print('WAIT baseline gamecore link; final linker is not launched concurrently',flush=True)
        time.sleep(60)
    baseline=cl3.read(receipt)
    assert any(r['name']=='CvGameCore_Expansion2-link-final' and r['exit']==0 for r in baseline['commands'])
    runtime_copies=[]
    for stem in ('r1_lua','r1_sqlite'):
        for suffix in ('.dll','.pdb','.lib'):
            source=ROOT/'host/out/build-cl12'/(stem+suffix);target=BUNDLE/(stem+suffix)
            before=cl3.info(source);disk_wait('CL12 rebuilt runtime '+target.name,WORK/'disk-gates.jsonl')
            shutil.copy2(source,target)
            assert cl3.info(source)==before and cl3.info(target)['sha256']==before['sha256']
            runtime_copies.append(dict(source=before,copy=cl3.info(target)))
    cl3.write(WORK/'final-runtime-copies.json',runtime_copies)
    # The baseline receipt may fail its source-freeze check: its already-built objects
    # are isolated, while CL12 source development continued during the memory wait.
    command=[sys.executable,'-B',str(ROOT/'host/cl12_probe/build.py'),'--name','final-build-01','--jobs','2',
        'host','civ5core64','cl4_native','r1_closed_data','civ5host64-link-final','civ5core64-link-final',
        'CvGameCore_Expansion2-link-final']
    subprocess.run(command,cwd=ROOT,check=True)
    build=cl3.read(WORK/'final-build-01.json');assert build['status']=='PASS'
    target=ROOT/'host/out/cl12';assert not target.exists();target.mkdir()
    names=['civ5core64.dll','CvGameCore_Expansion2.dll','r1_lua.dll','r1_sqlite.dll','zlib1.dll','civ5host64.exe',
        'civ5core64.pdb','CvGameCore_Expansion2.pdb','r1_lua.pdb','r1_sqlite.pdb','civ5host64.pdb',
        'civ5core64.lib','CvGameCore_Expansion2.lib','r1_lua.lib','r1_sqlite.lib','host-amd64.manifest']
    copies=[]
    for name in names:copy(BUNDLE/name,target/name,copies)
    recipe=cl3.read(BUNDLE/'build.json')
    recipe['cl12_final_build']=cl3.info(WORK/'final-build-01.json')
    recipe['cl12_baseline_links']=cl3.info(receipt)
    recipe['cl12_final_files']=[r['copy'] for r in copies]
    recipe['cl12_scope']='Incremental open-engine rebuild using hashed retained CL10 VP objects; no fresh full VP compilation'
    cl3.write(target/'build.json',recipe)
    (target/'SHA256SUMS').write_text(''.join(cl3.info(target/n)['sha256']+'  '+n+'\n' for n in names+['build.json']))
    binaries=[cl3.info(target/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')]
    assert all(cl3.info(r['path'])==r for r in build['sources'])
    cl3.write(WORK/'final-source-manifest.json',dict(status='PASS',sources=build['sources'],binaries=binaries,
        last_build=cl3.info(WORK/'final-build-01.json')))
    cl3.write(WORK/'final-package.json',dict(status='PASS',copies=copies,manifest=cl3.info(target/'build.json')))
    print('PASS final CL12 bundle',target.resolve(),flush=True)


if __name__=='__main__':main()
