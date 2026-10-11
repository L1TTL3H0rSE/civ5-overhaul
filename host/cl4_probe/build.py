"""Build the isolated native reference probe using the existing x64 build recipe."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host import memory_gate
from host.cl2_probe.run_host import info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, default=ROOT/'host/out/x64-43')
    args = parser.parse_args()
    out = args.bundle.resolve()
    if ROOT not in out.parents and (ROOT/'host/out').resolve() not in out.parents:
        parser.error('bundle must be private to this worktree')
    tc = ROOT.with_name('civ5')/'toolchain'
    sdk = tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0'
    vc = tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7'
    env = dict(os.environ, INCLUDE=f'{sdk/"Include"};{vc/"include"}')
    build = json.loads((out/'build.json').read_text())
    link = next(row for row in build['commands'] if row['name'] == 'civ5host64-link')
    recorded_out = Path(next(iter(link['response_files']))).parent
    response = (out/'civ5host64.rsp').read_text().replace(str(recorded_out/'host.obj'), str(out/'cl4_reference.obj'))
    response = response.replace(str(recorded_out/'civ5host64.exe'), str(out/'cl4_reference.exe'))
    (out/'cl4_reference.rsp').write_text(response)
    commands = [
        ('compile', [*build['compile_flags'], '/I'+str(tc/'sqlite-3071700'), ROOT/'host/cl4_probe/reference.cpp', '/Fo'+str(out/'cl4_reference.obj')]),
        ('link', [tc/'llvm19/bin/lld-link.exe', '@'+str(out/'cl4_reference.rsp'), out/'civ5host64-abort.obj']),
    ]
    report = dict(status='RUNNING', commands=[], jobs=1)
    try:
        for name, argv in commands:
            memory_gate.wait('cl4-reference-'+name, out/'memory-gates.jsonl')
            argv = list(map(str, argv))
            child = subprocess.run(argv, env=env, capture_output=True, text=True)
            (out/f'cl4-reference-{name}.log').write_text(child.stdout+child.stderr, encoding='utf-8')
            report['commands'].append(dict(argv=argv, exit=child.returncode))
            if child.returncode:
                raise RuntimeError((child.stdout+child.stderr)[-3000:])
        report.update(status='PASS', binary=info(out/'cl4_reference.exe'))
    except Exception as error:
        report.update(status='FAIL', error=str(error))
        raise
    finally:
        (out/'cl4-reference-build.json').write_text(json.dumps(report, indent=2)+'\n')
    print(report['status'])


if __name__ == '__main__':
    main()
