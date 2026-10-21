"""CL31 item 1: the lab copies of astra-cl0 T139 one after another (one native slot): state20.py --lab <case> --m4 1 with
the popup and splash contexts; summary <work>/labs-<tag>.json (per case: status, blocking popups met and their census)."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from common import WORK, cl3, configure
from state20 import LABS


def main():
    tag = sys.argv[1]; cases = sys.argv[2:] or sorted(LABS); configure()
    summary = dict(tag=tag, cases=[], started=time.time())
    for case in cases:
        name = 'lab31-%s-%s' % (tag, case); began = time.time()
        env = dict(os.environ, CIV5_CL29_POPUPS='1', CIV5_CL31_SPLASHES='1')
        with (WORK / (name + '.out')).open('wb') as log:
            code = subprocess.run([sys.executable, '-B', 'state20.py', '--name', name, '--chains', '--lab', case, '--m4', '1'],
                                  cwd=Path(__file__).parent, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
        run = cl3.read(WORK / name / 'run.json') if (WORK / name / 'run.json').is_file() else {}
        m4 = run.get('m4') or {}
        row = dict(case=case, name=name, exit=code, status=run.get('status'), error=run.get('error'), seconds=time.time() - began,
                   lab=run.get('lab'), m4_status=m4.get('status'), stop=m4.get('stop'), m4_error=m4.get('error'),
                   decisions=[{k: d.get(k) for k in ('turn', 'kind', 'blocking', 'command', 'state', 'speaker')} for d in m4.get('decisions', [])],
                   popups=[{k: p.get(k) for k in ('turn', 'blocking', 'popup_name', 'status', 'window_refusals', 'state_equal', 'reason', 'error')}
                           for p in m4.get('cl29_popups', [])],
                   queued=[{k: p.get(k) for k in ('turn', 'popup_name', 'status', 'window_refusals', 'state_equal', 'error')} for p in m4.get('cl31_queued', [])],
                   info={k: (m4.get('cl31_info') or {}).get(k) for k in ('turn', 'passed', 'total', 'state_equal', 'status', 'error')})
        summary['cases'].append(row); cl3.write(WORK / ('labs-%s.json' % tag), summary)
        print(case, row['status'], row['m4_status'], row['stop'] or row['error'] or '', row['popups'], flush=True)
    summary['finished'] = time.time(); cl3.write(WORK / ('labs-%s.json' % tag), summary)


if __name__ == '__main__': main()
