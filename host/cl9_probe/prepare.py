"""Copy frozen CL8 inputs through E: junctions and relocate private build outputs."""
import json
from pathlib import Path
import shutil
from common import ROOT, WORK, BUNDLE, BASE, cl3, configure, memory_gate


def main():
    configure()
    memory_gate.disk_wait('CL9 preparation', WORK/'disk-gates.jsonl')
    assert not BUNDLE.exists()
    BUNDLE.mkdir(parents=True)
    receipt = dict(status='RUNNING', copies=[])

    def copy(source, target):
        before = cl3.info(source)
        assert not target.exists()
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        after, copied = cl3.info(source), cl3.info(target)
        assert before == after and before['sha256'] == copied['sha256']
        receipt['copies'].append(dict(source_before=before, source_after=after, copy=copied))

    def relocate(value):
        for old in (str(BASE/'out/cl8'), str(ROOT.with_name('civ5-cl8')/'host/out/cl8')):
            value = value.replace(old, str(BUNDLE))
        return value.replace(str(ROOT.with_name('civ5-cl8')/'host'), str(ROOT/'host'))

    for path in (BASE/'out/cl8').iterdir():
        if path.is_file():
            copy(path, BUNDLE/path.name)
    recipe = cl3.read(BUNDLE/'build.json')
    assert recipe['completed'] and recipe['major_civs'] == 43 and recipe['jobs'] == 2
    for row in recipe['commands']:
        row['argv'] = [relocate(arg) for arg in row['argv']]
    cl3.write(BUNDLE/'build.json', recipe)
    for path in BUNDLE.glob('*.rsp'):
        path.write_text(relocate(path.read_text()))
    for name in (cl3.SAVE, 'astra-cl0-20261010.Civ5Save', 'modded.db', 'localization.db'):
        copy(BASE/'cl3'/name, WORK/'inputs'/name)
    receipt['status'] = 'PASS'
    cl3.write(WORK/'prepare.json', receipt)
    print('PASS', len(receipt['copies']), 'verified copies')


if __name__ == '__main__':
    main()
