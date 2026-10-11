"""Measure R11 v2 identity refusals; never rewrite a save header or identity."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from host.r12_probe import WORK, cl3
from host import memory_gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out, bundle = args.out.resolve(), args.bundle.resolve()
    cl3.require(WORK.resolve() in out.parents and not out.exists(), 'new private R12 directory required')
    out.mkdir(parents=True)
    mods = out/'mods.json'
    cl3.write(mods, cl3.registry(cl3.WORK/cl3.SAVE))
    os.environ.update(cl3.ENVIRONMENT)
    report = dict(status='RUNNING', cases=[])
    for name in ('r11-t149-seed-c.c5rt', 'r11-t139-j.c5rt'):
        save = cl3.WORK/name
        row = dict(input=cl3.info(save))
        core = cl3.Core(bundle, out)
        try:
            core.open(out/(name+'-core'), save, mods)
            row['core'] = dict(status='LOADED')
        except ValueError as error:
            row['core'] = dict(status='REFUSED', reason=str(error))
        finally:
            core.close()
        directory = out/(name+'-host')
        cl3.copy_databases(directory)
        command = [bundle/'civ5host64.exe', '--mode','load','--out',directory,'--game',bundle,
                   '--dll',bundle/'CvGameCore_Expansion2.dll','--db',directory/'gameplay.db',
                   '--text',directory/'localization.db','--save',save,'--mods',mods,
                   '--turns','0','--command','none','--diagnostics','full']
        memory_gate.disk_wait('r12-v2-host-load',out/'disk-gates.jsonl')
        memory_gate.wait('r12-v2-host-load',out/'memory-gates.jsonl')
        with (directory/'process.log').open('wb') as log:
            child = subprocess.run(list(map(str,command)),cwd=directory,stdout=log,stderr=subprocess.STDOUT)
        result = json.loads((directory/'result.json').read_text()) if (directory/'result.json').exists() else None
        row['host'] = dict(exit=child.returncode, result=result, log=cl3.info(directory/'process.log'))
        row['input_unchanged'] = cl3.info(save)==row['input']
        report['cases'].append(row)
        cl3.write(out/'identity.json', report)
    report['status'] = 'MEASURED'
    cl3.write(out/'identity.json', report)


if __name__ == '__main__':
    main()
