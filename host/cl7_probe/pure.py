"""Run only inspected nondestructive Python checks; record excluded tests by name."""
import ast
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
SAFE=['host.cl3_probe.test_run','host.cl5_probe.test_run','host.test_core_events','host.test_r12_probe',
      'host.cl4_probe.test_run.BridgeEvidenceTests.test_notification_lookup_identity_and_text_are_independent_checks',
      'host.cl6_probe.test_admission','host.cl6_probe.test_regressions','host.cl7_probe.test_regressions',
      'host.cl6_probe.test_contract','host.cl3_probe.test_timeout','host.cl3_probe.test_callback_timeout']


def main():
    out=ROOT/'host/work/cl7';command=[sys.executable,'-m','unittest',*SAFE]
    start=time.perf_counter();child=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
    output=child.stdout+child.stderr;(out/'pure-tests.log').write_text(output,encoding='utf-8')
    matched=re.search(r'Ran (\d+) tests? in',output);assert matched
    excluded=[]
    for directory in ('host','stand'):
        for path in (ROOT/directory).rglob('test_*.py'):
            if 'work' in path.parts or 'out' in path.parts:continue
            text=path.read_text(encoding='utf-8-sig')
            if not re.search(r'TemporaryDirectory|rmtree|\.terminate\(|\.kill\(|taskkill|Remove-Item',text):continue
            module='.'.join(path.relative_to(ROOT).with_suffix('').parts)
            for node in ast.parse(text).body:
                if not isinstance(node,ast.ClassDef):continue
                for method in node.body:
                    if isinstance(method,ast.FunctionDef) and method.name.startswith('test_'):
                        name=module+'.'+node.name+'.'+method.name
                        if name not in SAFE:excluded.append(dict(name=name,status='NOT RUN',reason='Unchanged module contains a cleanup/termination lifecycle; only separately inspected pure methods are selected.'))
    result=dict(status='PASS' if child.returncode==0 else 'FAIL',command=command,exit=child.returncode,tests=int(matched[1]),seconds=time.perf_counter()-start,
        excluded=excluded,native_execution=False,cleanup_or_termination=False)
    (out/'pure-tests.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['status'],result['tests'],'tests;',len(excluded),'named NOT RUN',flush=True)
    return child.returncode


if __name__=='__main__':raise SystemExit(main())
