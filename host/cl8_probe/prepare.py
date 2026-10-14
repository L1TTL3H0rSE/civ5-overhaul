"""Prepare private CL8 copies; every source is hashed before and after copying."""
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host import disk_gate
from host.cl2_probe.run_host import info

WORK = ROOT/'host/work/cl8'
BASE = Path('D:/civ5-cl7-20261012')
BUNDLE = ROOT/'host/out/cl8'


def relocate(value):
    return (value.replace(str(ROOT.with_name('civ5-cl7')/'host/out/cl7'), str(BUNDLE.resolve()))
            .replace(str(BASE/'out/cl7'), str(BUNDLE.resolve()))
            .replace(str(ROOT.with_name('civ5-cl7')/'host'), str(ROOT/'host')))


def main():
    os.environ['CIV5_CL8_ROOT'] = 'D:/civ5-cl8-20261012'
    disk_gate.wait('CL8 preparation', WORK/'disk-gates.jsonl')
    receipt = dict(status='RUNNING', copies=[])
    assert not BUNDLE.exists()
    BUNDLE.mkdir()

    def copy(source, target, expected=None):
        assert source.is_file(), str(source)
        assert not target.exists(), str(target)
        before = info(source)
        if expected:
            assert before['sha256'].startswith(expected), str(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        after, copied = info(source), info(target)
        assert before == after and all(before[k] == copied[k] for k in ('sha256', 'bytes'))
        receipt['copies'].append(dict(source_before=before, source_after=after, copy=copied))

    for source in (BASE/'out/cl7').iterdir():
        if source.is_file():
            copy(source, BUNDLE/source.name)
    recipe = json.loads((BUNDLE/'build.json').read_text())
    assert recipe['completed'] and recipe['major_civs'] == 43 and recipe['jobs'] == 2
    for row in recipe['commands']:
        row['argv'] = [relocate(arg) for arg in row['argv']]
    (BUNDLE/'build.json').write_text(json.dumps(recipe, indent=2)+'\n')
    for path in BUNDLE.glob('*.rsp'):
        path.write_text(relocate(path.read_text()))

    saves = ROOT.with_name('civ5')/'host/work/pipeline/CL0/game-session'
    sources = [(saves/'AutoSave_Post_0128 BC-0800.Civ5Save', '613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff'),
               (saves/'astra-cl0-20261010.Civ5Save', '020749c8'),
               (BASE/'cl3/modded.db', None), (BASE/'cl3/localization.db', None)]
    for source, expected in sources:
        for family in ('cl2', 'cl3', 'cl4', 'cl5', 'cl6', 'cl7', 'cl8', 'r12/inputs'):
            copy(source, ROOT/'host/work'/family/source.name, expected)
    copy(ROOT.with_name('civ5-cl6')/'host/work/cl4/ui-inventory.json', ROOT/'host/work/cl4/ui-inventory.json')
    for source in (BASE/'cl3/cl2-baseline').iterdir():
        if source.is_file():
            copy(source, ROOT/'host/work/cl3/cl2-baseline'/source.name)
    copy(Path('D:/civ5-cl6-20261011/cl6/r12-integration-tasks.json'), WORK/'r12-integration-tasks.json')
    copy(BASE/'cl6/localization-audit.json', ROOT/'host/work/cl6/localization-audit.json')
    receipt['status'] = 'PASS'
    (WORK/'prepare.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print('PASS', len(receipt['copies']), 'hash-verified copies')


if __name__ == '__main__':
    main()
