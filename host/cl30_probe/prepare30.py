"""CL30: private dev bundle and inputs from CL26's (read only): the dev-cl26 build tree and the patched VP source copy,
paths relocated to this worktree/storage; binaries then replaced by the final cl27 bundle's by hash."""
import shutil
from pathlib import Path
from common import ROOT, WORK, BUNDLE, cl3, configure, copy, disk_wait

CL26 = Path('E:/civ5-cl26-20261020')
FINAL = Path('E:/civ5-bundles/cl27')


def main():
    configure(); disk_wait('CL30 preparation', WORK/'disk-gates.jsonl')
    assert not BUNDLE.exists()
    report = dict(status='RUNNING', copies=[])
    shutil.copytree(CL26/'host-out/dev-cl26', BUNDLE)
    shutil.copytree(CL26/'work/vp-x64', WORK/'vp-x64')
    replacements = [(str(CL26/'host-out/dev-cl26'), str(BUNDLE.resolve())), (str(CL26/'work/vp-x64'), str((WORK/'vp-x64').resolve())),
                    ('C:\\Dev\\_Personal\\_Mods\\civ5-cl26\\host', str(ROOT/'host'))]
    def relocate(value):
        for old, new in replacements: value = value.replace(old, new)
        return value
    recipe = cl3.read(BUNDLE/'build.json')
    for row in recipe['commands']: row['argv'] = [relocate(a) for a in row['argv']]
    recipe['vp'] = str((WORK/'vp-x64').resolve()); recipe['cl30_base'] = cl3.info(CL26/'host-out/dev-cl26/build.json')
    cl3.write(BUNDLE/'build.json', recipe)
    for path in BUNDLE.glob('*.rsp'): path.write_text(relocate(path.read_text()))
    sums = dict(l.split()[::-1] for l in (FINAL/'SHA256SUMS').read_text().splitlines())
    for name in sorted(sums):
        if name in ('build.json', 'SHA256SUMS'): continue
        assert cl3.info(FINAL/name)['sha256'] == sums[name], name
        if (BUNDLE/name).exists() and cl3.info(BUNDLE/name)['sha256'] == sums[name]: continue
        if (BUNDLE/name).exists(): (BUNDLE/name).unlink()
        copy(FINAL/name, BUNDLE/name, report['copies'])
    for path in (CL26/'work/inputs').iterdir():
        if path.is_file(): copy(path, WORK/'inputs'/path.name, report['copies'])
    report['status'] = 'PASS'; report['final_sums'] = sums
    cl3.write(WORK/'prepare30.json', report)
    print('PASS', len(report['copies']), 'copies')


if __name__ == '__main__': main()
