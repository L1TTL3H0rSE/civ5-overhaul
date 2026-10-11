"""Copy the qualified CL5 objects and owner inputs into CL6, retaining every source."""
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host import disk_gate
from host.cl2_probe.run_host import info


def main():
    work = ROOT/'host/work/cl6'
    os.environ['CIV5_CL6_ROOT'] = 'D:/civ5-cl6-20261011'
    disk_gate.wait('CL6 prepare copies', work/'disk-gates.jsonl')
    source = Path('D:/civ5-cl5-20261011/out/cl5-guarded')
    bundle = ROOT/'host/out/cl6'
    assert not bundle.exists()
    bundle.mkdir()
    receipt = dict(bundle=[], inputs=[], baseline=[])
    for path in source.iterdir():
        if not path.is_file():
            continue
        before = info(path)
        shutil.copy2(path, bundle/path.name)
        assert info(path) == before and info(bundle/path.name)['sha256'] == before['sha256']
        receipt['bundle'].append(before)
    old = str(ROOT.with_name('civ5-cl5'))
    def relocate(text):
        for name in ('cl5-guarded', 'cl5-qualified'):
            text = text.replace(old+'\\host\\out\\'+name, str(bundle))
        return text.replace(old+'\\host', str(ROOT/'host'))
    recipe = json.loads((bundle/'build.json').read_text())
    for row in recipe['commands']:
        row['argv'] = [relocate(arg) for arg in row['argv']]
    (bundle/'build.json').write_text(json.dumps(recipe, indent=2)+'\n')
    for path in bundle.glob('*.rsp'):
        path.write_text(relocate(path.read_text()))
    for row in json.loads(Path('D:/civ5-cl5-20261011/work/inputs.json').read_text()):
        source_input = Path(row['source'])
        before = info(source_input)
        assert before['sha256'] == row['sha256']
        for target in ('cl2', 'cl3', 'cl4', 'cl5', 'cl6'):
            copy = ROOT/'host/work'/target/source_input.name
            assert not copy.exists()
            shutil.copy2(source_input, copy)
            assert info(copy)['sha256'] == before['sha256']
        assert info(source_input) == before
        receipt['inputs'].append(before)
    baseline = ROOT/'host/work/cl3/cl2-baseline'
    baseline.mkdir()
    for path in Path('D:/civ5-cl5-20261011/cl3/cl2-baseline').iterdir():
        if path.is_file():
            before = info(path)
            shutil.copy2(path, baseline/path.name)
            assert info(path) == before and info(baseline/path.name)['sha256'] == before['sha256']
            receipt['baseline'].append(before)
    (work/'prepare.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print('PASS: copied inputs and relocated private build outputs', flush=True)


if __name__ == '__main__':
    main()
