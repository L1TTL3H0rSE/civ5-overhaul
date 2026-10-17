"""Repeat the original M3 UI driver after this exact executable's recorded gates."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from c4b_profile import OUT, REPO, identity
from c5g_check import BRANCH, STORAGE, TASK, usage
from sv_gate import disk_gate
from sv_storage import write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checked_step')
    parser.add_argument('repeat_name')
    args = parser.parse_args()
    assert all(s.replace('-', '').isalnum() for s in (args.checked_step, args.repeat_name))
    assert REPO.name == 'civ5-' + TASK
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == BRANCH
    checked = OUT / (TASK + '-' + args.checked_step + '.json')
    prior = json.loads(checked.read_text())
    assert prior['status'] in ('PASS', 'PARTIAL') and prior['m2']['count'] >= 119
    root = Path(prior['runtime_root']).resolve(strict=True)
    assert root.is_relative_to(STORAGE)
    executable = identity(root / 'client/out/client.exe')
    assert executable['sha256'] == prior['executable']['sha256'] == identity(OUT / 'client.exe')['sha256']
    assert usage() + 1024**3 < 30 * 1024**3
    destination = OUT / (TASK + '-' + args.repeat_name + '.json')
    log = OUT / (TASK + '-' + args.repeat_name + '.log')
    assert not destination.exists() and not log.exists()
    command = [sys.executable, 'client/tools/c4b_check.py', args.repeat_name, '--no-build',
               '--reuse-m1', args.checked_step, '--resume', '--m3']
    env = dict(os.environ, GIT_DIR=subprocess.check_output(['git', 'rev-parse', '--absolute-git-dir'], cwd=REPO, text=True).strip(),
               CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0', CIV5_STATE_DUMP='1')
    disk_gate('C5g repeated original controls')
    started = time.time()
    with log.open('w', encoding='utf-8') as stream:
        result = subprocess.run(command, cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
    report = root / 'client/out' / ('m2-' + args.repeat_name) / 'm3-ui-run.json'
    receipt = dict(parent_gates=identity(checked), executable=executable, command=command, cwd=str(root),
                   exit=result.returncode, seconds=time.time()-started, log=identity(log), storage_bytes=usage())
    if report.exists():
        run = json.loads(report.read_text())
        receipt['m3'] = dict(report=identity(report), status=run['status'], reason=run.get('reason'),
                             decisions=run['decisions_completed'], actions=run['actions_completed'])
    write(destination, receipt)
    assert result.returncode == 0, str(log)
    print(json.dumps(receipt.get('m3', {}), indent=2))


if __name__ == '__main__':
    main()
