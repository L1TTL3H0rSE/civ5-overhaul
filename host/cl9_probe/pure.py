"""Inspected historical checks; unsafe cleanup/termination tests are named NOT RUN."""
import argparse
import ast
import re
import subprocess
import sys
import time
from common import ROOT,WORK,cl3

SAFE=('host.cl3_probe.test_run','host.cl3_probe.test_timeout','host.cl3_probe.test_callback_timeout',
      'host.cl5_probe.test_run','host.cl6_probe.test_admission','host.cl6_probe.test_regressions',
      'host.cl6_probe.test_contract','host.cl7_probe.test_regressions','host.cl8_probe.test_regressions',
      'host.cl8_probe.test_ledger')
UNSAFE=r'TemporaryDirectory|rmtree|\.terminate\(|\.kill\(|taskkill|Remove-Item'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',default='pure-checks-final')
    args=parser.parse_args()
    receipt=WORK/(args.name+'.json');assert not receipt.exists()
    for module in SAFE:
        assert not re.search(UNSAFE,(ROOT/(module.replace('.','/')+'.py')).read_text()),module
    excluded=[]
    for base in ('host','stand'):
        for path in (ROOT/base).rglob('test_*.py'):
            if 'work' in path.parts or 'out' in path.parts:continue
            source=path.read_text(encoding='utf-8-sig')
            if not re.search(UNSAFE,source):continue
            module='.'.join(path.relative_to(ROOT).with_suffix('').parts)
            for node in ast.parse(source).body:
                if not isinstance(node,ast.ClassDef):continue
                for method in node.body:
                    if isinstance(method,ast.FunctionDef) and method.name.startswith('test_'):
                        excluded.append(dict(name=module+'.'+node.name+'.'+method.name,status='NOT RUN',
                            reason='Inherited module has a cleanup or termination lifecycle; not executed or patched.'))
    command=[sys.executable,'-B','-m','unittest',*SAFE];began=time.perf_counter()
    child=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
    text=child.stdout+child.stderr;log=WORK/(args.name+'.log');log.write_text(text,encoding='utf-8')
    count=re.search(r'Ran (\d+) tests?',text)
    result=dict(status='PASS' if child.returncode==0 else 'FAIL',exit=child.returncode,command=command,
        tests=int(count[1]) if count else None,seconds=time.perf_counter()-began,log=cl3.info(log),
        native_execution=False,excluded=excluded)
    cl3.write(receipt,result);print(result['status'],result['tests'],'tests;',len(excluded),'NOT RUN')
    return child.returncode


if __name__=='__main__':raise SystemExit(main())
