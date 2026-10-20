"""RG1 evidence: report.py --data D --tag T [--task T] -> stand/evidence/<T>-regressions.json.

Same shape as the regressions section of cl26-regressions-techpanel.json (counts, ledgers{info,counts,binaries},
rows{name,status,reason,ledger}); rows add the runner's seconds / memory waits / core seconds."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner


def evidence(data, tag, task):
    ledger = runner.read(data/'ledger.json')
    config = ledger['config']
    name = data.name
    git = lambda *a: subprocess.run(['git', *a], cwd=config['root'], capture_output=True, text=True).stdout.strip()
    bundle = Path(config['bundle']) if config.get('bundle') else None
    sums = bundle/'SHA256SUMS' if bundle else None
    rows = [dict(name=r['name'], status=r['status'], reason=r.get('reason'), ledger=name,
                 **{k: r[k] for k in ('seconds', 'memory_wait_seconds', 'inner_memory_wait_seconds', 'core_seconds', 'error')
                    if r.get(k) is not None}, attempts=len(r['attempts'])) for r in ledger['results']]
    return dict(task=task, generated_utc=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                branch=git('rev-parse', '--abbrev-ref', 'HEAD'), launch_head=git('rev-parse', '--short', 'HEAD'),
                bundle=dict(path=str(bundle) if bundle else None,
                            sha256sums=sums.read_text().splitlines() if sums and sums.is_file() else None),
                regressions=dict(counts=ledger['counts'], runner=dict(status=ledger['status'], reason=ledger.get('reason')),
                                 ledgers={name: dict(info=runner.info(data/'ledger.json'), counts=ledger['counts'],
                                                     binaries=ledger['binaries'])}, rows=rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--tag', required=True)
    parser.add_argument('--task', default='RG1')
    parser.add_argument('--out', type=Path, help='default stand/evidence/<tag>-regressions.json in this repo')
    args = parser.parse_args()
    out = args.out or runner.REPO/'stand/evidence'/(args.tag+'-regressions.json')
    runner.write(out, evidence(args.data.resolve(), args.tag, args.task))
    print(out)


if __name__ == '__main__':
    main()
