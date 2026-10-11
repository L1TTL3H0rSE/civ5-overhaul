"""Run unchanged CL2/CL3 callers with private inputs and output behind the D: junction."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host import disk_gate
from host.cl2_probe.run import SAVES
from host.cl4_probe.prepare import copy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kind', choices=('cl2','cl3'), required=True)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--finish-edited-turn', action='store_true')
    args = parser.parse_args()
    if args.finish_edited_turn and args.kind!='cl3':
        parser.error('--finish-edited-turn belongs to the CL3 caller')
    logical = Path(os.path.abspath(args.out))
    if ROOT/'host/work/cl4' not in logical.parents or logical.exists():
        parser.error('output must be fresh under host/work/cl4 (a run junction is allowed)')
    out = logical.resolve()
    disk_gate.wait('cl4-'+args.kind+'-regression', out.parent/'disk-gates.jsonl')
    original = ROOT/'host/work/cl3'
    for name in [*[name for name, _ in SAVES], 'modded.db', 'localization.db']:
        copy(original/name, out.parent/name)
    if args.kind == 'cl2':
        for source in (original/'cl2-baseline').iterdir():
            if source.suffix in ('.exe','.dll'):
                copy(source, out.parent/'cl2-baseline'/source.name)
    module = 'regression' if args.kind == 'cl2' else 'run'
    argv = ['--bundle', str(args.bundle.resolve()), '--out', str(out)]
    if args.kind == 'cl2':
        argv += ['--baseline', str(out.parent/'cl2-baseline')]
    else:
        argv += ['--worker']
        if args.finish_edited_turn:
            argv += ['--finish-edited-turn']
    # Only WORK is configured; the tracked caller source and its assertions are unchanged.
    code = ('import sys; from pathlib import Path; from host.cl3_probe import '+module+' as caller; '
            'caller.WORK=Path('+repr(str(out.parent))+'); '
            'sys.argv=["CL4 regression", *'+repr(argv)+']; raise SystemExit(caller.main())')
    child = subprocess.run([sys.executable, '-c', code], cwd=ROOT)
    receipt = dict(exit=child.returncode, module='host.cl3_probe.'+module, configured_work=str(out.parent),
                   caller_source_changed=False)
    if out.exists():
        (out/'cl4-completion.json').write_text(json.dumps(receipt, indent=2)+'\n')
    return child.returncode


if __name__ == '__main__':
    raise SystemExit(main())
