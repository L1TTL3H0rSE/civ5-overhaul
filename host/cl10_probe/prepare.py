"""Copy the read-only CL9 bundle, source and inputs onto CL10's E: storage."""
import json
from pathlib import Path
import shutil
import subprocess
from common import ROOT, STORAGE, WORK, BUNDLE, BASE, cl3, configure, disk_wait
from host.check_v3_patches import X64, STATE, NAME, R10, R10_X64, R11, R12, R12_X64, CL9_X64


def main():
    configure(); disk_wait('CL10 preparation', WORK/'disk-gates.jsonl')
    assert not BUNDLE.exists()
    BUNDLE.mkdir()
    report=dict(status='RUNNING',copies=[])
    cl3.write(WORK/'prepare.json',report)
    def copy(source,target):
        assert not target.exists(), target
        before=cl3.info(source);target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,target);actual=cl3.info(target)
        assert before==cl3.info(source) and actual['sha256']==before['sha256']
        report['copies'].append(dict(source=before,copy=actual))
    for source in BASE.iterdir():
        if source.is_file():copy(source,BUNDLE/source.name)
    recipe=cl3.read(BUNDLE/'build.json')
    vp=WORK/'vp-x64'
    source=ROOT.with_name('civ5')/'vp-src'
    disk_wait('CL10 private VP source copy',WORK/'disk-gates.jsonl')
    # Copy tracked source only, without a .git directory or installed binaries.
    names=subprocess.check_output(['git','-C',str(source),'ls-files','-z']).decode().split('\0')
    for name in filter(None,names):
        path=source/name
        if path.is_file():
            target=vp/name; target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
    subprocess.run(['git','init','-q',str(vp)],check=True)
    report['patches']=[]
    for name in X64+STATE+NAME+R10+R10_X64+R11+R12+R12_X64+CL9_X64:
        patch=ROOT/'host'/name
        subprocess.run(['git','-C',str(vp),'apply','--check',str(patch)],check=True)
        subprocess.run(['git','-C',str(vp),'apply',str(patch)],check=True)
        report['patches'].append(cl3.info(patch))
    replacements=[(recipe['vp'],str(vp)),(str(BASE),str(BUNDLE.resolve())),
                  ('C:\\Dev\\_Personal\\_Mods\\civ5-cl9\\host\\out\\cl9',str(BUNDLE.resolve())),
                  ('C:\\Dev\\_Personal\\_Mods\\civ5-cl9\\host',str(ROOT/'host'))]
    def relocate(value):
        for old,new in replacements:value=value.replace(old,new)
        return value
    for row in recipe['commands']:row['argv']=[relocate(a) for a in row['argv']]
    recipe['vp']=str(vp)
    recipe['cl10_base']=cl3.info(BASE/'build.json')
    cl3.write(BUNDLE/'build.json',recipe)
    for path in BUNDLE.glob('*.rsp'):path.write_text(relocate(path.read_text()))
    for family in ('cl3','cl4','cl5','cl6','cl7','cl8','cl9','r12','astra'):
        link=ROOT/'host/work'/family;target=STORAGE/'historical'/family
        assert not link.exists();target.mkdir(parents=True)
        subprocess.run(['powershell','-NoProfile','-Command',
            f"New-Item -ItemType Junction -Path '{link}' -Target '{target}' | Out-Null"],check=True)
    for family in ('cl3','cl4','r12/inputs'):
        old=Path('D:/civ5-cl8-20261012')/('cl4' if family=='cl4' else 'cl3')
        for name in (cl3.SAVE,'astra-cl0-20261010.Civ5Save','modded.db','localization.db'):
            copy(old/name,ROOT/'host/work'/family/name)
    for relative in ('cl4/ui-inventory.json','cl6/localization-audit.json','cl7/localization.db','cl8/r12-integration-tasks.json'):
        copy(Path('D:/civ5-cl8-20261012')/relative,ROOT/'host/work'/relative)
    snapshot=cl3.read(BASE/'cl9-snapshot.json')
    for key in ('gameplay','localization','dictionary'):
        source=Path(snapshot[key]['path']);assert cl3.info(source)['sha256']==snapshot[key]['sha256']
        copy(source,WORK/'inputs'/source.name)
    copy(ROOT/'host/work/cl3'/cl3.SAVE,WORK/'inputs'/cl3.SAVE)
    report['status']='PASS';cl3.write(WORK/'prepare.json',report)
    print('PASS',len(report['copies']),'hashed copies;',len(report['patches']),'ordered patches')


if __name__=='__main__':main()
