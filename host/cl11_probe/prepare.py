"""Make hashed CL11 copies and relocate the existing x64 recipe; never compile."""
from pathlib import Path
import shutil
import subprocess
from common import ROOT, STORAGE, WORK, BUNDLE, BASE, cl3, configure, copy, disk_wait
from host.check_v3_patches import X64, STATE, NAME, R10, R10_X64, R11, R12, R12_X64, CL9_X64


def main():
    configure(); disk_wait('CL11 preparation', WORK/'disk-gates.jsonl')
    assert not BUNDLE.exists()
    BUNDLE.mkdir()
    report = dict(status='RUNNING', copies=[])
    cl3.write(WORK/'prepare.json', report)
    for source in BASE.iterdir():
        if source.is_file(): copy(source, BUNDLE/source.name, report['copies'])
    recipe = cl3.read(BUNDLE/'build.json')
    vp = (WORK/'vp-x64').resolve()
    source = ROOT.with_name('civ5')/'vp-src'
    disk_wait('CL11 private VP source copy', WORK/'disk-gates.jsonl')
    names = subprocess.check_output(['git','-C',str(source),'ls-files','-z']).decode().split('\0')
    for name in filter(None, names):
        path = source/name
        if path.is_file():
            target = vp/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
    subprocess.run(['git','init','-q',str(vp)], check=True)
    report['patches'] = []
    for name in X64+STATE+NAME+R10+R10_X64+R11+R12+R12_X64+CL9_X64:
        patch = ROOT/'host'/name
        subprocess.run(['git','-C',str(vp),'apply','--check',str(patch)], check=True)
        subprocess.run(['git','-C',str(vp),'apply',str(patch)], check=True)
        report['patches'].append(cl3.info(patch))
    replacements = [(recipe['vp'],str(vp)), (str(BASE),str(BUNDLE.resolve())),
                    ('C:\\Dev\\_Personal\\_Mods\\civ5-cl10\\host',str(ROOT/'host'))]
    def relocate(value):
        for old,new in replacements: value = value.replace(old,new)
        return value
    for row in recipe['commands']: row['argv'] = [relocate(a) for a in row['argv']]
    recipe['vp'] = str(vp)
    recipe['cl11_base'] = cl3.info(BASE/'build.json')
    cl3.write(BUNDLE/'build.json', recipe)
    for path in BUNDLE.glob('*.rsp'): path.write_text(relocate(path.read_text()))
    previous = Path('E:/civ5-cl10-20261016')
    for family in ('cl3','cl4','cl5','cl6','cl7','cl8','cl9','cl10','r12','astra'):
        link = ROOT/'host/work'/family
        target = STORAGE/'historical'/family
        assert not link.exists()
        target.mkdir(parents=True)
        subprocess.run(['powershell','-NoProfile','-Command',
            f"New-Item -ItemType Junction -Path '{link}' -Target '{target}' | Out-Null"], check=True)
    for family in ('cl3','cl4','r12/inputs'):
        for name in (cl3.SAVE,'astra-cl0-20261010.Civ5Save','modded.db','localization.db'):
            copy(previous/'historical'/family/name,ROOT/'host/work'/family/name,report['copies'])
    for relative in ('cl4/ui-inventory.json','cl6/localization-audit.json','cl7/localization.db','cl8/r12-integration-tasks.json',
                     'r12/snapshot-04/modded.db','r12/snapshot-04/localization.db','r12/snapshot-04/dictionary-en_US.json',
                     'r12/tutorial-02/UserSettings.ini'):
        copy(previous/'historical'/relative,ROOT/'host/work'/relative,report['copies'])
    for path in (previous/'host-work/inputs').iterdir():
        if path.is_file(): copy(path,WORK/'inputs'/path.name,report['copies'])
    report['status'] = 'PASS'
    cl3.write(WORK/'prepare.json', report)
    print('PASS',len(report['copies']),'hashed copies;',len(report['patches']),'ordered patches')


if __name__ == '__main__': main()
