"""RG1 standing regression runner: one native slot, one row per probe batch, resumable, outlives sessions.

The queue and every row run come from the probe's own regressions.py (e.g. host/cl26_probe/regressions.py): the
runner asks it once for its queue (`--only __rg1_queue__` runs nothing and writes the ordered matrix), then runs it
with `--only <row>` per row. Rows are admitted by host/memory_gate.py (4096 MB before the native start; the
1024 MB in-process check is the engine's own). The ledger (<data>/ledger.json) is rewritten after every row.

  runner.py start --data D --root R --command python host/cl26_probe/regressions.py --workers 1 ... (first start)
  runner.py start --data D        restart = continue from the ledger (config from <data>/config.json)
  runner.py run --data D          the same loop in the foreground (what `start` launches detached)

Slot protocol: while <PAUSE> exists no new row starts; the running row finishes. The path is fixed in config.json at the
first start: CIV5_REGRESS_PAUSE of that shell, else stand/regress/PAUSE next to this file. <data>/STOP ends the runner after the running row. Nothing is ever killed by the runner.

Window (decision 170 (c), CL30): while <data>/UNTIL holds an ISO UTC time, a row (a dependent pair: both) is admitted only
when its typical length fits before that time; a longer row stays queued and the next one that fits runs. When none fits
the runner waits as under PAUSE. Typical length: the row's last own duration in this ledger, else the median of its
durations in the --history files, else the mean of this ledger's finished rows (unknown -> admitted)."""
import argparse
import ctypes as c
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import statistics
import tempfile
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
from host import memory_gate
from host.cl2_probe.run_host import info

PAUSE = Path(os.environ.get('CIV5_REGRESS_PAUSE', HERE/'PAUSE'))
QUEUE_PROBE = '__rg1_queue__'
DEPENDENTS = {'cl5-canonical': ['cl5-fresh-reload']}  # cl8 ledger: fresh-reload reads canonical's target in the same batch
REPORTS = {'.json', '.jsonl', '.log', '.txt', '.md', '.csv'}
POLL = 30


def now():
    return datetime.now(timezone.utc).isoformat()


def log(*parts):
    print(now(), *parts, flush=True)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    """Atomic: a reader or a crash never sees half a ledger."""
    path = Path(path)
    tmp = path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(value, indent=1, ensure_ascii=False)+'\n', encoding='utf-8')
    os.replace(tmp, path)


def process_identity(pid):
    """(pid, creation FILETIME) of a live process, else None; the creation time guards against pid reuse."""
    kernel = c.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.restype = c.c_void_p
    handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        code, times = c.c_ulong(), [c.c_ulonglong() for _ in range(4)]
        if not kernel.GetExitCodeProcess(c.c_void_p(handle), c.byref(code)) or code.value != 259:  # STILL_ACTIVE
            return None
        kernel.GetProcessTimes(c.c_void_p(handle), *[c.byref(t) for t in times])
        return [pid, times[0].value]
    finally:
        kernel.CloseHandle(c.c_void_p(handle))


def alive(identity):
    return bool(identity) and process_identity(identity[0]) == list(identity)


def durations(paths):
    """{row: [seconds, ...]} from any ledger/summary/evidence JSON: every dict with a 'name' and numeric 'seconds',
    or a 'name' whose 'attempts' carry them."""
    found = {}
    def visit(value, name=None):
        if isinstance(value, dict):
            own = value.get('name') if isinstance(value.get('name'), str) else name
            if own and isinstance(value.get('seconds'), (int, float)) and not isinstance(value.get('attempts'), list):
                found.setdefault(own, []).append(value['seconds'])  # a runner row repeats its last attempt's seconds
            for key, child in value.items():
                visit(child, own if key == 'attempts' else None)
        elif isinstance(value, list):
            for child in value:
                visit(child, name)
    for path in paths:
        visit(read(path))
    return found


def usage(paths):
    total = 0
    for root in paths:
        for directory, folders, files in os.walk(root):
            folders[:] = [n for n in folders if not os.path.islink(os.path.join(directory, n))
                          and not Path(directory, n).is_junction()]
            total += sum(os.path.getsize(os.path.join(directory, n)) for n in files)
    return total


class Runner:
    def __init__(self, data):
        self.data = Path(data)
        self.config = read(self.data/'config.json')
        self.root = Path(self.config['root'])
        self.ledger_path = self.data/'ledger.json'
        self.pause = Path(self.config['pause'])
        self.history = {n: statistics.median(v) for n, v in durations(self.config.get('history', [])).items()}

    def typical(self, ledger, name):
        own = [a['seconds'] for r in ledger['results'] if r['name'] == name for a in r['attempts'] if a.get('seconds') is not None]
        if own:
            return own[-1]
        if name in self.history:
            return self.history[name]
        done = [a['seconds'] for r in ledger['results'] for a in r['attempts'] if a.get('seconds') is not None]
        return sum(done)/len(done) if done else 0

    def until(self):
        """End of the current slot window from <data>/UNTIL (ISO UTC), else None."""
        path = self.data/'UNTIL'
        if not path.is_file():
            return None
        value = datetime.fromisoformat(path.read_text(encoding='utf-8').strip())
        return (value if value.tzinfo else value.replace(tzinfo=timezone.utc)).timestamp()

    def batch(self, ledger, queued):
        """The first queued row (with its dependents) whose typical length fits before UNTIL; None when none fits."""
        until = self.until()
        for row in queued:
            names = [row['name']]+[n for n in DEPENDENTS.get(row['name'], []) if any(r['name'] == n for r in queued)]
            if until is None or time.time()+sum(self.typical(ledger, n) for n in names) <= until:
                return names
            if row['name'] not in self.skipped:
                self.skipped.add(row['name'])
                log('window: skip', names, f'typical {sum(self.typical(ledger, n) for n in names):.0f}s > '
                    f'{until-time.time():.0f}s left before UNTIL')
        return None

    def probe(self, out, names, stdout):
        deadline = datetime.now(timezone.utc)+timedelta(hours=self.config['row_hours'])
        argv = [*self.config['command'], '--out', str(out), '--deadline-utc', deadline.isoformat(), '--only', *names]
        if self.config.get('bundle'):
            argv += ['--bundle', self.config['bundle']]
        env = dict(os.environ, **self.config.get('env', {}))
        return subprocess.Popen(argv, cwd=self.root, env=env, stdout=stdout, stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))

    def batch_dir(self, label):
        return Path(self.config['batch_dir'])/f'{self.config["prefix"]}-{label}'

    # Queue -------------------------------------------------------------------------------------------------------
    def ledger(self):
        if self.ledger_path.is_file():
            return read(self.ledger_path)
        out = self.batch_dir(f'queue-{int(time.time())}')
        with (self.data/'queue.log').open('wb') as stdout:
            code = self.probe(out, [QUEUE_PROBE], stdout).wait()
        summary = read(out/'summary.json')
        assert code == 0 or summary['results'], f'queue probe exit {code}'
        excluded = set(self.config['exclude'])
        rows = [dict(name=r['name'], status='NOT RUN', state='done' if r['name'] in excluded else 'queued',
                     reason='Excluded from the runner queue' if r['name'] in excluded else 'Queued',
                     missing_inputs=r.get('missing_inputs', []), attempts=[]) for r in summary['results']]
        ledger = dict(status='RUNNING', workers=1, created_utc=now(), config=self.config, binaries=summary['binaries'],
                      queue=dict(summary=info(out/'summary.json')), results=rows)
        self.save(ledger)
        log('queue', len(rows), 'rows,', sum(r['state'] == 'queued' for r in rows), 'queued')
        return ledger

    def save(self, ledger):
        ledger['counts'] = {s: sum(r['status'] == s for r in ledger['results']) for s in ('PASS', 'FAIL', 'NOT RUN')}
        ledger['updated_utc'] = now()
        write(self.ledger_path, ledger)

    # One batch ---------------------------------------------------------------------------------------------------
    def finish(self, ledger, rows, attempt, code):
        """Record a finished (or vanished) probe batch from its own summary.json; then keep only reports."""
        out = Path(attempt['out'])
        summary = read(out/'summary.json') if (out/'summary.json').is_file() else {}
        results = {r['name']: r for r in summary.get('results', [])}
        if summary and summary.get('binaries') != ledger['binaries']:
            ledger.update(status='STOPPED', reason='Bundle binaries differ from the queue: '+str(out))
        ended = time.time()
        for row in rows:
            got = results.get(row['name'], {})
            # The probe writes 'NOT RUN / Not admitted yet' for every row before it starts; that is not a result.
            done = got.get('status') in ('PASS', 'FAIL') or got.get('status') == 'NOT RUN' and got.get('reason') != 'Not admitted yet'
            entry = dict(attempt, exit=code, ended_utc=now(), summary=info(out/'summary.json') if summary else None)
            if not done:
                entry.update(status=None, reason=f'Interrupted: probe ended without a result for this row (exit {code})')
                row['attempts'].append(entry); row.update(state='queued', reason=entry['reason']); continue
            target = Path(got['target']) if got.get('target') else None
            inner = self.inner_waits(target, attempt['started'], ended)
            entry.update(status=got['status'], reason=got.get('reason'), error=got.get('error'), target=got.get('target'),
                         seconds=got.get('seconds'), inner_memory_wait_seconds=inner,
                         core_seconds=None if got.get('seconds') is None else got['seconds']-inner,
                         receipt=info(out/(row['name']+'-receipt.json')) if (out/(row['name']+'-receipt.json')).is_file() else None,
                         reports=got.get('reports', []))
            row['attempts'].append(entry)
            row.update(state='done', status=got['status'], reason=got.get('reason'), error=got.get('error'),
                       seconds=entry['seconds'], memory_wait_seconds=attempt['memory_wait_seconds'],
                       inner_memory_wait_seconds=inner, core_seconds=entry['core_seconds'], ledger=str(out))
            self.prune(target)
        self.prune(out)
        self.save(ledger)
        log('done', ', '.join(f"{r['name']} {r['status']} {r.get('seconds') or 0:.0f}s" if r['state'] == 'done'
                              else f"{r['name']} interrupted, queued again" for r in rows))

    def inner_waits(self, target, start, end):
        """Admission waits inside the probe (its own memory gates) in the row's window, seconds."""
        logs = [Path(p) for p in self.config.get('gate_logs', [])]+([target/'memory-gates.jsonl'] if target else [])
        total = 0
        for path in logs:
            if path.is_file():
                for line in path.read_text(encoding='utf-8').splitlines():
                    row = json.loads(line)
                    if start <= row.get('time', 0) <= end:
                        total += row.get('wait_seconds', 0)
        return total

    def prune(self, path):
        """Decision 99: after the row only reports remain. Only runner-owned directories (prefix) are touched."""
        if not path or not path.is_dir():
            return
        assert path.name.startswith(self.config['prefix']+'-'), path
        with (self.data/'pruned.jsonl').open('a', encoding='utf-8') as stream:
            for file in sorted(path.rglob('*')):
                if file.is_file() and not file.is_symlink() and file.suffix.lower() not in REPORTS:
                    stream.write(json.dumps(info(file))+'\n')
                    file.unlink()

    def own_paths(self, ledger):
        paths = {self.data}
        for row in ledger['results']:
            for attempt in row['attempts']:
                paths.update(Path(p) for p in (attempt.get('out'), attempt.get('target')) if p)
        return [p for p in paths if p.exists()]

    # Loop --------------------------------------------------------------------------------------------------------
    def resume(self, ledger):
        """A batch recorded as running: wait for its live probe (never a second native process), then record it."""
        running = [r for r in ledger['results'] if r['state'] == 'running']
        for attempt in {json.dumps(r['running']) for r in running}:
            attempt = json.loads(attempt)
            rows = [r for r in running if r['running'] == attempt]
            if alive(attempt.get('process')):
                log('resume: waiting for live probe', attempt['process'][0], [r['name'] for r in rows])
                while alive(attempt['process']):
                    time.sleep(POLL)
            for row in rows:
                row.pop('running')
            self.finish(ledger, rows, attempt, None)

    def run(self):
        identity = process_identity(os.getpid())
        pid_file = self.data/'runner.pid'
        if pid_file.is_file():
            other = read(pid_file)
            assert not alive(other) or other == identity, f'runner already alive: {other}'
        write(pid_file, identity)
        ledger = self.ledger()
        ledger.update(status='RUNNING', reason=None)
        self.resume(ledger)
        paused = False
        self.skipped = set()
        while ledger['status'] == 'RUNNING':
            queued = [r for r in ledger['results'] if r['state'] == 'queued']
            if not queued:
                ledger.update(status='DONE', reason='Queue empty'); break
            if (self.data/'STOP').exists():
                ledger.update(status='STOPPED', reason='STOP file'); break
            if self.pause.exists():
                if not paused:
                    log('PAUSE', self.pause, '- no new row starts')
                    ledger.update(paused_utc=now()); self.save(ledger)
                paused = True; time.sleep(POLL); continue
            if paused:
                log('resumed'); paused = False
            used = usage(self.own_paths(ledger))/1024**3
            if used >= self.config['cap_gb']-self.config['reserve_gb']:
                ledger.update(status='STOPPED', reason=f'Own E: usage {used:.2f} GiB plus row reserve reaches the cap'); break
            names = self.batch(ledger, queued)
            if names is None:
                if not paused:
                    log('window: no queued row fits before UNTIL - waiting')
                paused = True; time.sleep(POLL); continue
            row = next(r for r in queued if r['name'] == names[0])
            rows = [r for r in ledger['results'] if r['name'] in names]
            began = time.time()
            memory_gate.wait('rg1-'+row['name'], self.data/'memory-gates.jsonl', self.config['memory_mb'])
            waited = time.time()-began
            if self.pause.exists() or (self.data/'STOP').exists():
                continue  # the slot was claimed while this row waited for memory
            ledger['sequence'] = ledger.get('sequence', 0)+1
            out = self.batch_dir(f'{ledger["sequence"]:03d}-{row["name"]}')
            attempt = dict(out=str(out), started=time.time(), started_utc=now(), memory_wait_seconds=waited,
                           log=str(self.data/'logs'/(out.name+'.log')))
            (self.data/'logs').mkdir(exist_ok=True)
            with open(attempt['log'], 'wb') as stdout:
                child = self.probe(out, names, stdout)
            attempt['process'] = process_identity(child.pid) or [child.pid, None]
            for r in rows:
                r.update(state='running', status='NOT RUN', reason='Running', running=attempt)
            self.save(ledger)
            log('start', names, 'pid', child.pid, f'memory wait {waited:.0f}s')
            code = child.wait()
            for r in rows:
                r.pop('running')
            self.finish(ledger, rows, attempt, code)
        ledger['ended_utc'] = now()
        self.save(ledger)
        log('runner', ledger['status'], ledger.get('reason'), ledger['counts'])
        pid_file.unlink()
        return 0


def start(data):
    """Detached like tools/pipeline/launch_claude.py: Win32_Process.Create (outside this session's job) via pythonw."""
    pid_file = data/'runner.pid'
    before = pid_file.stat().st_mtime if pid_file.exists() else 0
    pyw = Path(sys.executable).with_name('pythonw.exe')
    cmd = f'"{pyw}" "{Path(__file__).resolve()}" run --data "{data}" --log'
    ps = ("$si=New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ShowWindow=[uint16]0}; "
          f"(Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{{CommandLine='{cmd}'; "
          f"CurrentDirectory='{data}'; ProcessStartupInformation=$si}}).ReturnValue")
    rc = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True).stdout.strip()
    assert rc == '0', f'Win32_Process.Create returned {rc!r}'
    for _ in range(60):
        if pid_file.exists() and pid_file.stat().st_mtime > before:
            return print('runner', read(pid_file)[0], data)
        time.sleep(1)
    raise SystemExit(f'no new runner.pid after 60 s; see {data/"runner.log"}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=['start', 'run'])
    parser.add_argument('--data', type=Path, required=True, help='ledger, logs, pid (E:, e.g. stand/regress/out/<tag>)')
    parser.add_argument('--root', type=Path, help='worktree the probe runs in (its cwd)')
    parser.add_argument('--command', nargs=argparse.REMAINDER,
                        help='last: probe argv; the runner appends --out --deadline-utc --only [--bundle]')
    parser.add_argument('--bundle')
    parser.add_argument('--batch-dir', type=Path, help='where per-row probe batches go (default <root>/host/work/cl8)')
    parser.add_argument('--prefix', default='rg1', help='name prefix of runner-owned batch/target directories')
    parser.add_argument('--exclude', nargs='*', default=['cl2'])
    parser.add_argument('--env', nargs='*', default=[], help='KEY=VALUE for the probe')
    parser.add_argument('--gate-logs', nargs='*', default=[], help="probe memory-gate logs for inner wait accounting")
    parser.add_argument('--memory-mb', type=int, default=4096)
    parser.add_argument('--cap-gb', type=float, default=40)
    parser.add_argument('--reserve-gb', type=float, default=2)
    parser.add_argument('--row-hours', type=float, default=8, help='admission deadline handed to each probe batch')
    parser.add_argument('--history', nargs='*', default=[], help='earlier ledgers/evidence with row durations (UNTIL window)')
    parser.add_argument('--log', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    data = args.data.resolve()
    data.mkdir(parents=True, exist_ok=True)
    if not (data/'config.json').is_file():
        assert args.root and args.command, 'first start needs --root and --command'
        write(data/'config.json', dict(root=str(args.root.resolve()), command=args.command, bundle=args.bundle,
            batch_dir=str((args.batch_dir or args.root/'host/work/cl8').resolve()), prefix=args.prefix,
            exclude=args.exclude, env=dict(e.split('=', 1) for e in args.env), gate_logs=args.gate_logs,
            pause=str(PAUSE), memory_mb=args.memory_mb, cap_gb=args.cap_gb, reserve_gb=args.reserve_gb, row_hours=args.row_hours,
            history=[str(Path(p).resolve()) for p in args.history]))
    elif args.root or args.command:
        print('config.json exists: continuing with it; --root/--command ignored', file=sys.stderr)
    if args.action == 'start':
        return start(data)
    if args.log:
        sys.stdout = sys.stderr = open(data/'runner.log', 'a', encoding='utf-8', buffering=1)
    try:
        return Runner(data).run()
    except BaseException as error:
        log('runner error', repr(error))
        raise


if __name__ == '__main__':
    raise SystemExit(main())
