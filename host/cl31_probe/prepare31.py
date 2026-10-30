"""CL31: private dev bundle and inputs from CL30's (read only): the dev-cl30 build tree, the patched VP source copy and the
inputs, paths relocated to this worktree/storage; binaries checked against the final cl30 bundle by hash (replaced if not equal)."""
import shutil
from pathlib import Path
from common import ROOT, WORK, BUNDLE, cl3, configure, copy, disk_wait

CL30 = Path('E:/civ5-cl30-20261021')
FINAL = Path('E:/civ5-bundles/cl30')


def main():
    configure(); disk_wait('CL31 preparation', WORK/'disk-gates.jsonl')
    assert not BUNDLE.exists()
    report = dict(status='RUNNING', copies=[])
    shutil.copytree(CL30/'host-out/dev-cl30', BUNDLE)
    shutil.copytree(CL30/'work/vp-x64', WORK/'vp-x64')
    replacements = [(str(CL30/'host-out/dev-cl30'), str(BUNDLE.resolve())), (str(CL30/'work/vp-x64'), str((WORK/'vp-x64').resolve())),
                    ('C:\Dev\_Personal\_Mods\civ5-cl30\host', str(ROOT/'host'))]
    def relocate(value):
        for old, new in replacements: value = value.replace(old, new)
        return value
    recipe = cl3.read(BUNDLE/'build.json')
    for row in recipe['commands']: row['argv'] = [relocate(a) for a in row['argv']]
    recipe['vp'] = str((WORK/'vp-x64').resolve()); recipe['cl31_base'] = cl3.info(CL30/'host-out/dev-cl30/build.json')
    cl3.write(BUNDLE/'build.json', recipe)
    for path in BUNDLE.glob('*.rsp'): path.write_text(relocate(path.read_text()))
    sums = dict(l.split()[::-1] for l in (FINAL/'SHA256SUMS').read_text().splitlines())
    report['replaced'] = []
    for name in sorted(sums):
        if name in ('build.json', 'SHA256SUMS'): continue
        assert cl3.info(FINAL/name)['sha256'] == sums[name], name
        if (BUNDLE/name).exists() and cl3.info(BUNDLE/name)['sha256'] == sums[name]: continue
        if (BUNDLE/name).exists(): (BUNDLE/name).unlink()
        copy(FINAL/name, BUNDLE/name, report['copies']); report['replaced'].append(name)
    for path in (CL30/'work/inputs').iterdir():
        if path.is_file(): copy(path, WORK/'inputs'/path.name, report['copies'])
    report['status'] = 'PASS'; report['final_sums'] = sums
    cl3.write(WORK/'prepare31.json', report)
    print('PASS', len(report['copies']), 'copies; replaced', report['replaced'])


if __name__ == '__main__': main()
