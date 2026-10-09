"""Run the reference x86 LLVM19 Release recipe in a private VP tree, capped at 4 jobs.

python host/vp_state_build.py --source ../civ5-vp-v1 --toolchain ../civ5/toolchain
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def bounded_recipe(script):
    edits = {
        '    build_tasks = TaskMan()': '    build_tasks = TaskMan()\n    batch_results = []',
        '            build_tasks.spawn(command, log=cpp_log)':
        '            build_tasks.spawn(command, log=cpp_log)\n            if build_tasks.pending.qsize() >= 4:\n                batch_results.extend(build_tasks.wait())',
        'build_results = build_tasks.wait()': 'build_results = batch_results + build_tasks.wait()',
        "args += ['/OPT:REF', '/OPT:ICF']": "args += ['/OPT:REF', '/OPT:ICF', '/opt:lldltojobs=4']",
    }
    for old, new in edits.items():
        if script.count(old) != 1:
            raise ValueError('Reference build recipe changed: ' + old)
        script = script.replace(old, new)
    compile(script, '<bounded VP recipe>', 'exec')
    return script


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True, type=Path)
    p.add_argument('--toolchain', required=True, type=Path)
    p.add_argument('--out', type=Path, default=Path(__file__).resolve().parent / 'work/v1',
                   help='private recipe and build metadata directory')
    a = p.parse_args()
    source, tc = a.source.resolve(), a.toolchain.resolve()
    if source.name != 'civ5-vp-v1' or source == tc.parent / 'vp-src':
        p.error('state-fix builds only in the private civ5-vp-v1 tree')
    branch = subprocess.check_output(['git', '-C', str(source), 'branch', '--show-current'], text=True).strip()
    if branch not in ('codex/V1', 'codex/V2', 'codex/V3'):
        p.error('private source must be on codex/V1, codex/V2 or codex/V3')
    reference = tc / 'build_vp_clang_local.py'
    script = bounded_recipe(reference.read_text(encoding='utf-8'))
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    recipe = out / 'build_vp.py'
    recipe.write_text(script, encoding='utf-8')
    command = [sys.executable, str(recipe), '--config', 'release']
    metadata = dict(command=command, cwd=str(source), jobs=4, reference=str(reference),
                    reference_sha256=hashlib.sha256(reference.read_bytes()).hexdigest(),
                    bounded_recipe_sha256=hashlib.sha256(recipe.read_bytes()).hexdigest())
    (out / 'build-command.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    env = dict(os.environ, PATH=str(tc / 'llvm19/bin') + os.pathsep + os.environ['PATH'])
    return subprocess.run(command, cwd=source, env=env).returncode


if __name__ == '__main__':
    raise SystemExit(main())
