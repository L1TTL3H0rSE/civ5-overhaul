"""RG1 runner summary: status.py --data D -> PASS/FAIL/NOT RUN, runner alive/paused, last row, durations, queue estimate."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner


def summary(data):
    ledger = runner.read(data/'ledger.json')
    rows = ledger['results']
    timed = [a for r in rows for a in r['attempts'] if a.get('seconds') is not None]
    seconds = [a['seconds'] for a in timed]
    mean = sum(seconds)/len(seconds) if seconds else None
    known = {}
    for row in rows:
        for attempt in row['attempts']:
            if attempt.get('seconds') is not None:
                known[row['name']] = attempt['seconds']
    left = [r for r in rows if r['state'] != 'done']
    estimate = sum(known.get(r['name'], mean or 0) for r in left) if mean is not None else None
    last = max(((a.get('ended_utc') or '', r['name'], a.get('status'), a.get('seconds')) for r in rows for a in r['attempts']),
               default=None)
    pid = runner.read(data/'runner.pid') if (data/'runner.pid').is_file() else None
    return dict(status=ledger['status'], reason=ledger.get('reason'), counts=ledger['counts'],
                runner_alive=runner.alive(pid), pid=pid and pid[0], paused=Path(ledger['config']['pause']).exists(), pause_file=ledger['config']['pause'],
                running=[r['name'] for r in rows if r['state'] == 'running'], queued=len(left), last=last,
                mean_seconds=mean, max_seconds=max(seconds, default=None),
                memory_wait_seconds=sum(a.get('memory_wait_seconds', 0) for r in rows for a in r['attempts']),
                remaining_estimate_seconds=estimate, updated_utc=ledger.get('updated_utc'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    s = summary(parser.parse_args().data.resolve())
    hours = lambda v: '-' if v is None else f'{v/3600:.2f} h'
    print(f"ledger {s['status']} {s['reason'] or ''}".rstrip())
    print('PASS {PASS} / FAIL {FAIL} / NOT RUN {NOT RUN}'.format(**s['counts']))
    print(f"runner {'alive pid '+str(s['pid']) if s['runner_alive'] else 'not running'}; "
          f"PAUSE {'SET' if s['paused'] else 'clear'} ({s['pause_file']})")
    print(f"running {', '.join(s['running']) or '-'}; left in queue {s['queued']}")
    if s['last']:
        print('last {1} {2} at {0} ({3:.0f} s)'.format(*s['last'][:3], s['last'][3] or 0))
    print(f"row mean {hours(s['mean_seconds'])}, max {hours(s['max_seconds'])}; runner memory waits "
          f"{hours(s['memory_wait_seconds'])}; queue estimate {hours(s['remaining_estimate_seconds'])}")


if __name__ == '__main__':
    main()
