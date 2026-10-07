"""Test stand for the headless host (host/CONTRACT.md). One command, one verdict per run, read from result.json.

    python stand/run.py --scenario init|load|new [--repeat N] [--timeout S] [--save F] [--map F] [--turns N]
                        [--command move|none] [--inject X] [--db-source F] [--text-source F] [--dll F] [--host F]

Each repetition gets stand/runs/<UTC yyyymmdd-HHMMSS>-<scenario>-<n>/ with private copies of the inputs,
manifest.json (what went in), host.log (stdout+stderr), result.json (the host's), verdict.json (the runner's).
Exit code: 0 every run PASS (and, with --repeat, every snap_*.json identical); 1 otherwise; 2 refused to run."""
import argparse
import ast
import ctypes
import datetime
import glob
import hashlib
import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import time
from contextlib import closing

import snapdiff

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(os.environ.get('USERPROFILE', ''), 'Documents', 'My Games', "Sid Meier's Civilization 5")
DEFAULTS = {
    'host': os.path.join(ROOT, 'host', 'out', 'civ5host.exe'),
    'db_source': os.path.join(ROOT, 'host', 'work', 'modded.db'),
    'text_source': os.path.join(ROOT, 'host', 'work', 'localization.db'),
    'dll': os.path.join(DOCS, 'MODS', '(1) Community Patch', 'CvGameCore_Expansion2.dll'),
    'game': r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V",       # the host's own default
    'runs_dir': os.path.join(HERE, 'runs'),
}
STAGES = ('init', 'create', 'load', 'validate', 'command', 'turn', 'snapshot', 'teardown')
MAX_RUN_DIR = 180       # the host (ANSI file APIs) silently fails to write result.json past MAX_PATH; leave room for crashlogs\...


class Refused(Exception):
    """The stand will not start a run (bad or unsafe input); nothing was executed."""


def required_stages(scenario, turns=0, command=None):
    if scenario == 'init':
        return ['init', 'teardown']
    command = command or ('move' if turns > 0 else 'none')         # the host's default (CONTRACT.md)
    return (['init', 'load' if scenario == 'load' else 'create', 'validate'] + (['command'] if command != 'none' else [])
            + (['turn'] if turns > 0 else []) + ['snapshot', 'teardown'])


def judge(result, exit_code, timed_out, scenario, turns=0, command=None, inject=None, run_dir=None):
    """(verdict, reasons). result is the parsed result.json or None. Verdicts: PASS FAIL CRASH TIMEOUT USAGE INCONSISTENT."""
    if exit_code == 3 and not timed_out:
        return ('USAGE', []) if result is None else ('INCONSISTENT', ['exit 3 (usage) after result.json was written'])
    stages = (result or {}).get('stages') or {}
    status = (result or {}).get('status')
    running = [s for s in STAGES if stages.get(s) == 'running']
    where = f' in stage {running[0]}' if running else ''
    if timed_out:
        verdict, why = 'TIMEOUT', [f'killed after timeout{where}']
    elif exit_code not in (0, 2, 4):
        verdict, why = 'CRASH', [f'died{where}'] if where else []
    elif result is None or status == 'running':
        return 'INCONSISTENT', [f'exit {exit_code} but result.json ' + ('is missing' if result is None else 'still says running')]
    else:
        verdict, why = ('PASS' if exit_code == 0 else 'FAIL'), []
    if result is None:
        return verdict, why + ['no result.json']
    bad = []
    if result.get('mode') != scenario:
        bad.append(f'mode {result.get("mode")!r} != scenario {scenario!r}')
    if result.get('injected') != inject:
        bad.append(f'injected {result.get("injected")!r} but the runner asked for {inject!r}')
    if verdict == 'PASS':
        need = required_stages(scenario, turns, command)
        if status != 'pass':
            bad.append(f'exit 0 but status {status!r}')
        bad += [f'required stage {s} is {stages.get(s, "absent")}' for s in need if stages.get(s) != 'pass']
        bad += [f'stage {s} is {v}, expected skipped' for s, v in stages.items() if s not in need and v != 'skipped']
        if inject:
            bad.append(f'injected fault {inject!r} but the run passed')
        if 'snapshot' in need:
            snaps = result.get('snapshots') or []
            want = ['snap_initial.json'] + (['snap_after_command.json'] if 'command' in need else []) + ['snap_final.json']
            bad += [f'required snapshot {s} not listed' for s in want if s not in snaps]
            bad += [f'{s} listed but not written' for s in snaps if run_dir and not os.path.isfile(os.path.join(run_dir, s))]
    elif verdict == 'FAIL':
        if status != 'fail':
            bad.append(f'exit {exit_code} but status {status!r}')
        if 'fail' not in stages.values():
            bad.append('status fail but no stage failed')
        if not result.get('error'):
            bad.append('status fail but error is null')
    return ('INCONSISTENT', bad + why) if bad else (verdict, why)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def file_info(path):
    if not os.path.isfile(path):
        return {'path': path, 'missing': True}
    st = os.stat(path)
    return {'path': path, 'sha256': sha256(path), 'size': st.st_size,
            'mtime_utc': datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).isoformat()}


def check_db(src):
    if not os.path.isfile(src):
        raise Refused(f'database {src} does not exist')
    for side in ('-wal', '-journal'):
        if os.path.exists(src + side):
            raise Refused(f'{src}{side} exists: the database is open or was not closed cleanly; copy it again with the game closed')


def sqlite_copy(src, dst):
    """Consistent copy through SQLite's backup API; refuses a source that may be open or mid-transaction."""
    check_db(src)
    try:
        with closing(sqlite3.connect(pathlib.Path(src).resolve().as_uri() + '?mode=ro', uri=True)) as a, closing(sqlite3.connect(dst)) as b:
            a.backup(b)
    except sqlite3.DatabaseError as e:
        raise Refused(f'{src}: {e}')


def git_state():
    def git(*args):
        r = subprocess.run(['git', '-C', ROOT, *args], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    status = git('status', '--porcelain')
    return {'head': git('rev-parse', 'HEAD'), 'dirty': None if status is None else bool(status)}


def build_defines():
    """DEFINES from host/build.py, read without running it."""
    for node in ast.parse(pathlib.Path(ROOT, 'host', 'build.py').read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'DEFINES' for t in node.targets):
            return ast.literal_eval(node.value)


def is_fake(host):
    return os.path.basename(host) == 'fake_host.py'


def make_run_dir(base, name):
    path, k = os.path.join(base, name), 1
    if len(path) + 3 > MAX_RUN_DIR:
        raise Refused(f'run directory path is {len(path)} characters; the host needs it under {MAX_RUN_DIR} (use a shorter --runs-dir)')
    while True:
        try:
            os.makedirs(path)
            return path
        except FileExistsError:                         # same second, same scenario: <name>.2, <name>.3, ...
            k += 1
            path = os.path.join(base, f'{name}.{k}')


def kill_tree(proc):
    """Kills the process tree this runner started, by PID - never by name."""
    subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def run_once(a, n, stamp, git, defines):
    run_dir = make_run_dir(a.runs_dir, f'{stamp}-{a.scenario}-{n}')
    db, text = os.path.join(run_dir, 'gameplay.db'), os.path.join(run_dir, 'localization.db')
    sqlite_copy(a.db_source, db)
    sqlite_copy(a.text_source, text)
    host = os.path.abspath(a.host)
    cmd = ([sys.executable, host] if host.endswith('.py') else [host]) + \
          ['--mode', a.scenario, '--out', run_dir, '--dll', a.dll, '--db', db, '--text', text]
    inputs = {'dll': file_info(a.dll), 'db': {'source': file_info(a.db_source), 'copy': file_info(db)},
              'text': {'source': file_info(a.text_source), 'copy': file_info(text)}}
    inputs['game'] = {n: file_info(os.path.join(a.game, n)) for n in         # the game's own libraries the host loads (read-only, for the record)
                      ('CvGameDatabaseWin32Final Release.dll', 'CvLocalizationWin32Final Release.dll', 'lua51_Win32.dll', 'zlib1.dll', os.path.join('Locale', 'icudt44l.dat'))}
    cmd += ['--game', a.game]
    for key in ('save', 'map'):
        src = getattr(a, key)
        if src is None:
            continue
        src = os.path.abspath(src)
        dst = src                                       # a missing fixture goes through as is: the host must say exit 3
        if os.path.isfile(src):
            dst = os.path.join(run_dir, os.path.basename(src))
            shutil.copy2(src, dst)
        cmd += [f'--{key}', dst]
        inputs[key] = {'source': file_info(src), 'copy': file_info(dst)}
    for key in ('turns', 'command', 'inject'):
        if getattr(a, key) is not None:
            cmd += [f'--{key}', str(getattr(a, key))]
    started = datetime.datetime.now(datetime.timezone.utc)
    manifest = {'scenario': a.scenario, 'repetition': n, 'repeat': a.repeat, 'started_utc': started.isoformat(),
                'timeout_s': a.timeout, 'command_line': cmd, 'runner_argv': sys.argv, 'git': git,
                'host': dict(file_info(host), fake=is_fake(host), build_defines=None if is_fake(host) else defines),
                'inputs': inputs}
    with open(os.path.join(run_dir, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, indent=1)

    timed_out = False
    with open(os.path.join(run_dir, 'host.log'), 'wb') as log:
        t0 = time.monotonic()
        proc = subprocess.Popen(cmd, cwd=run_dir, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        try:
            code = proc.wait(timeout=a.timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            kill_tree(proc)
            code = proc.returncode
        except BaseException:                           # Ctrl+C: never leave the host behind
            kill_tree(proc)
            raise
        wall = time.monotonic() - t0

    result, bad_json = None, None
    try:
        with open(os.path.join(run_dir, 'result.json'), encoding='utf-8') as f:
            result = json.load(f)
    except FileNotFoundError:
        pass
    except ValueError as e:
        bad_json = f'result.json is not valid JSON: {e}'
    if bad_json:
        verdict, why = 'INCONSISTENT', [bad_json]
    else:
        verdict, why = judge(result, code, timed_out, a.scenario, a.turns or 0, a.command, a.inject, run_dir)
    err = (result or {}).get('error') or None
    rec = {'verdict': verdict, 'why': why, 'injected': (result or {}).get('injected') or a.inject,
           'stages': {s: v for s, v in ((result or {}).get('stages') or {}).items() if v != 'skipped'},
           'error': f'{err.get("stage")}: {err.get("message")}' if err else None,
           'exit_code': code, 'timed_out': timed_out, 'wall_s': round(wall, 2), 'pid': proc.pid,
           'fake_host': is_fake(host), 'run_dir': run_dir}
    with open(os.path.join(run_dir, 'verdict.json'), 'w', encoding='utf-8') as f:
        json.dump(rec, f, indent=1)
    print(line(rec), flush=True)
    return rec


def line(rec):
    head = ('[FAKE HOST] ' if rec['fake_host'] else '') + f'{rec["verdict"]:<12}'
    if rec['injected']:
        head += f' [injected fault: {rec["injected"]}]'
    stages = ' '.join(f'{s}:{v}' for s, v in rec['stages'].items()) or 'no stages'
    error = (rec['error'] or '').splitlines()[0][:140] if rec['error'] else ''
    code = 'killed' if rec['timed_out'] else (f'0x{rec["exit_code"] & 0xFFFFFFFF:08X}' if rec['exit_code'] not in (0, 2, 3, 4) else rec['exit_code'])
    parts = [head, stages, error and f'error {error}', '; '.join(rec['why']), f'exit={code} {rec["wall_s"]}s', rec['run_dir']]
    return ' | '.join(p for p in parts if p)


def compare_snapshots(run_dirs):
    """(names, problems): every snap_*.json of any run must exist in all runs and equal run 1's."""
    names = sorted({os.path.basename(f) for d in run_dirs for f in glob.glob(os.path.join(d, 'snap_*.json'))})
    problems = []
    for name in names:
        files = [os.path.join(d, name) for d in run_dirs]
        missing = [f for f in files if not os.path.isfile(f)]
        if missing:
            problems += [f'{name} missing in {os.path.dirname(f)}' for f in missing]
            continue
        base = snapdiff.load(files[0])
        for f in files[1:]:
            d = snapdiff.first_diff(base, snapdiff.load(f))
            if d:
                problems.append(f'{name} run 1 vs {os.path.basename(os.path.dirname(f))}: {snapdiff.describe(d)}')
    return names, problems


def parse(argv):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--scenario', required=True, choices=['init', 'load', 'new'])
    p.add_argument('--repeat', type=int, default=1)
    p.add_argument('--timeout', type=float, default=120, help='seconds per run (default 120)')
    p.add_argument('--save')
    p.add_argument('--map')
    p.add_argument('--turns', type=int)
    p.add_argument('--command', choices=['move', 'none'])
    p.add_argument('--inject', help='host fault injection: assert, dllassert, unsupported, hang, crash, stuckturn')
    for key in ('db_source', 'text_source', 'dll', 'game', 'host', 'runs_dir'):
        p.add_argument('--' + key.replace('_', '-'), dest=key, default=DEFAULTS[key], help=f'default {DEFAULTS[key]}')
    a = p.parse_args(argv)
    a.dll, a.runs_dir = os.path.abspath(a.dll), os.path.abspath(a.runs_dir)
    return a


def main(argv=None):
    """Returns (exit code, records)."""
    a = parse(argv)
    if os.name == 'nt':     # a crashing host exits with its code instead of waiting on a Windows error dialog; children inherit this
        ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002)       # SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX
    records = []
    try:
        if not os.path.isfile(a.host):
            raise Refused(f'host {a.host} does not exist (python host/build.py)')
        check_db(a.db_source)
        check_db(a.text_source)
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S')
        git, defines = git_state(), build_defines()
        for n in range(1, a.repeat + 1):
            records.append(run_once(a, n, stamp, git, defines))
    except Refused as e:
        print(f'stand: refused: {e}')
        return 2, records
    ok = all(r['verdict'] == 'PASS' for r in records)
    problems = []
    if a.repeat > 1:
        names, problems = compare_snapshots([r['run_dir'] for r in records])
        for p in problems:
            print(f'SNAPSHOT DIFF {p}')
        if names and not problems:
            print(f'snapshots agree: {", ".join(names)} x {len(records)} runs')
        elif not names:
            print('no snapshots to compare')
        ok = ok and not problems
    print(f'{sum(r["verdict"] == "PASS" for r in records)}/{len(records)} PASS' + ('; snapshots differ' if problems else ''))
    return (0 if ok else 1), records


if __name__ == '__main__':
    sys.exit(main()[0])
