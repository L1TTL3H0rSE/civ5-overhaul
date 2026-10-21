"""Prepare only private copies; keep CL10/CL11 and historical inputs read-only."""
import shutil
import subprocess
from pathlib import Path
from common import ROOT, WORK, BUNDLE, BASE, CL11, cl3, configure, copy, disk_wait
from host.check_v3_patches import X64, STATE, NAME, R10, R10_X64, R11, R12, R12_X64, CL9_X64


def main():
    configure(); disk_wait('CL13 preparation', WORK/'disk-gates.jsonl')
    assert not BUNDLE.exists()
    BUNDLE.mkdir()
    report = dict(status='RUNNING', copies=[], patches=[])
    cl3.write(WORK/'prepare.json', report)
    for source in BASE.iterdir():
        if source.is_file(): copy(source, BUNDLE/source.name, report['copies'])
    recipe = cl3.read(BUNDLE/'build.json')
    vp = (WORK/'vp-x64').resolve()
    source = ROOT.with_name('civ5')/'vp-src'
    disk_wait('CL13 private VP source copy', WORK/'disk-gates.jsonl')
    names = subprocess.check_output(['git','-C',str(source),'ls-files','-z']).decode().split('\0')
    report['source_copy'] = []
    for name in filter(None, names):
        path = source/name
        if path.is_file() and path.suffix.lower() not in ('.exe','.dll'):
            copy(path, vp/name, report['source_copy'])
    subprocess.run(['git','init','-q',str(vp)], check=True)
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
    recipe['cl13_base'] = cl3.info(BASE/'build.json')
    recipe['cl13_reused_objects'] = [cl3.info(p) for p in BUNDLE.glob('*.obj')]
    cl3.write(BUNDLE/'build.json', recipe)
    for path in BUNDLE.glob('*.rsp'): path.write_text(relocate(path.read_text()))
    for path in (Path('E:/civ5-cl10-20261016/host-work/inputs')).iterdir():
        if path.is_file(): copy(path, WORK/'inputs'/path.name, report['copies'])
    report['cl11_dlls'] = [cl3.info(p) for p in CL11.glob('*.dll')]
    report['status'] = 'PASS'
    cl3.write(WORK/'prepare.json', report)
    print('PASS',len(report['copies']),'input/object copies;',len(report['patches']),'patches')


if __name__ == '__main__': main()
