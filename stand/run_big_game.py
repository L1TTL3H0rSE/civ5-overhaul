"""R4 batch measurement. Reuses stand preparation/judging; never kills an engine."""
import argparse
from contextlib import nullcontext
import ctypes
from ctypes import wintypes
import datetime
import hashlib
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import threading
import time

import pins
import run as stand
import snapdiff
import perf
from bench.run_episode import is_x64, x86_slot

ROOT = Path(__file__).resolve().parent.parent


class Counters(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage',
        'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage',
        'PagefileUsage', 'PeakPagefileUsage', 'PrivateUsage')]


class Region(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wintypes.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wintypes.DWORD), ('Protect', wintypes.DWORD), ('Type', wintypes.DWORD)]


def memory(handle, x86=False):
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    values = Counters(); values.cb = ctypes.sizeof(values)
    if not psapi.GetProcessMemoryInfo(ctypes.c_void_p(handle), ctypes.byref(values), values.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    result = dict(working_set=values.WorkingSetSize, private_bytes=values.PrivateUsage,
                  commit=values.PagefileUsage, commit_peak=values.PeakPagefileUsage,
                  working_set_peak=values.PeakWorkingSetSize)
    if x86:
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.VirtualQueryEx.restype = ctypes.c_size_t
        address, largest, total = 0, 0, 0
        while address < 2**32:
            region = Region()
            if not kernel.VirtualQueryEx(ctypes.c_void_p(handle), ctypes.c_void_p(address), ctypes.byref(region), ctypes.sizeof(region)):
                error = ctypes.get_last_error()
                if error != 87:  # ERROR_INVALID_PARAMETER at the process address-space limit
                    raise ctypes.WinError(error)
                break
            size = min(region.RegionSize, 2**32-address)
            if not size:
                raise RuntimeError('VirtualQueryEx returned an empty region')
            if region.State == 0x10000:
                largest = max(largest, size); total += size
            address += size
        result.update(largest_free_block=largest, free_address_bytes=total, address_scan_end=address)
    return result


def cpu_times(handle):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    idle, system, user, created, ended, process_kernel, process_user = [ctypes.c_ulonglong() for _ in range(7)]
    if not kernel.GetSystemTimes(ctypes.byref(idle), ctypes.byref(system), ctypes.byref(user)):
        raise ctypes.WinError(ctypes.get_last_error())
    if not kernel.GetProcessTimes(ctypes.c_void_p(handle), ctypes.byref(created), ctypes.byref(ended),
                                  ctypes.byref(process_kernel), ctypes.byref(process_user)):
        raise ctypes.WinError(ctypes.get_last_error())
    return dict(system_idle_s=idle.value/1e7, system_total_s=(system.value+user.value)/1e7,
                process_cpu_s=(process_kernel.value+process_user.value)/1e7)


def semantic(snapshot):
    values = {p: snapdiff.get_path(snapshot, p) for p in pins.PATHS}
    if any(v is snapdiff.MISSING or v is None for v in values.values()):
        raise ValueError('R4 checkpoint has missing semantic PATHS')
    return {p: hashlib.sha256(json.dumps(v, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            for p, v in values.items()}


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def run(args):
    if os.name != 'nt' or ctypes.sizeof(ctypes.c_void_p) != 8:
        raise RuntimeError('R4 sampler requires 64-bit Windows Python')
    host_x64 = is_x64(args.host)
    if args.x86 == host_x64 or is_x64(args.dll) != host_x64:
        raise ValueError('--x86 must match the host and DLL PE architecture')
    if args.output.exists():
        raise ValueError('measurement output must be new')
    if (ROOT/'stand/runs').resolve().drive.upper() != 'D:':
        raise ValueError('R4 runs require the existing D: junction')
    mode = 'load' if args.save else 'new'
    a = stand.parse(['--scenario',mode,'--host',str(args.host),'--dll',str(args.dll),
        '--db-source',str(args.db),'--text-source',str(args.text),
        *(['--save',str(args.save)] if args.save else ['--map',str(args.fixture)]),
        *(['--post-load','water'] if args.save else []),
        *(['--mods',str(args.mods)] if args.mods else []),
        '--runs-dir',str(args.runs_dir),'--turns',str(args.turns),'--seed','430020',
        '--command','none','--repeat','1','--timeout','0','--state-hash-every',str(args.state_hash_every)])
    a.experiment_data = None
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S') + '-r4-' + args.label
    directory, cmd = stand.prepare_run(a, 1, stamp, stand.git_state(), stand.build_defines())
    directory = Path(directory)
    cmd += ['--profile','big-43','--turn-ack','stdio']
    if args.save_out:
        cmd += ['--save-out',str(directory/('continued.c5rt' if args.save else 'checkpoint.c5rt'))]
    if getattr(args, 'save_version', None) is not None:
        cmd += ['--save-version', str(args.save_version)]
    manifest = json.loads((directory/'manifest.json').read_text())
    manifest.update(command_line=cmd, timeout_s=None, profile='r4-big-43-ai-v1',
                    summary_journal=2 if args.journal_mode == 'summary' else 0,
                    journal_io=args.journal_io, major_civs=43, sampler='GetProcessMemoryInfo; VirtualQueryEx for x86')
    manifest['perf'] = args.perf
    manifest['state_hash_every'] = args.state_hash_every
    if args.perf_profile:
        copy = directory/'perf-profile.json'
        shutil.copyfile(args.perf_profile, copy)
        manifest['perf_profile'] = dict(source=stand.file_info(args.perf_profile), copy=stand.file_info(copy))
    write(directory/'manifest.json', manifest)
    env = dict(os.environ, CIV5_R1_JOURNAL_SUMMARY=str(manifest['summary_journal']),
               CIV5_R1_JOURNAL_PERSISTENT='1' if args.journal_io == 'persistent' else '0')
    env['CIV5_R7_PERF'] = '1' if args.perf else '0'
    for name in ('CIV5_P15_TRACE','CIV5_STATE_DUMP','CIV5_STATE_TRACE'):
        env.pop(name, None)
    curve, samples, paths = [], [], {}
    inventories = [dict(wall_s=0, processes=perf.inventory())]
    guard = x86_slot(ROOT/'host/work/r4/x86-slot.jsonl') if args.x86 else nullcontext()
    print('R4 run:', directory, flush=True)
    with guard, (directory/'host.log').open('w', encoding='utf-8') as log:
        started = time.perf_counter()
        proc = subprocess.Popen(cmd, cwd=directory, env=env, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        lines = queue.Queue()
        def read():
            for line in proc.stdout:
                log.write(line); log.flush(); lines.put(line)
            lines.put(None)
        reader = threading.Thread(target=read, daemon=True); reader.start()
        next_sample, next_progress, running = 0, 0, True
        sampler_error = None
        try:
            while running:
                now = time.perf_counter()
                if now >= next_sample and proc.poll() is None:
                    try:
                        samples.append(dict(wall_s=now-started, **memory(proc._handle, args.x86)))
                    except OSError:
                        if proc.poll() is None:
                            raise
                    next_sample = now + 1
                    inventory = perf.inventory()
                    if inventory != inventories[-1]['processes']:
                        inventories.append(dict(wall_s=now-started, processes=inventory))
                if now >= next_progress:
                    print(f'{args.label}: {max(len(curve)-1,0)} completed turns, {now-started:.1f}s; '
                          f'private={samples[-1]["private_bytes"]/2**20:.1f} MiB' if samples else args.label+': starting', flush=True)
                    next_progress = now+60
                try:
                    line = lines.get(timeout=.2)
                except queue.Empty:
                    continue
                if line is None:
                    running = False
                elif line.startswith('R4_SAMPLE '):
                    _, turn, ms, checkpoint = line.split()
                    snapshot = json.loads((directory/f'snap_{checkpoint}.json').read_text())
                    if snapshot['turn'] != int(turn):
                        raise ValueError('sample turn and snapshot disagree')
                    hashing_started = time.perf_counter()
                    paths[turn] = semantic(snapshot)
                    hashing_s = time.perf_counter() - hashing_started
                    measured = memory(proc._handle, args.x86)
                    item = dict(turn=int(turn), simulation_s=int(ms)/1000, wall_s=time.perf_counter()-started,
                                rng=snapdiff.get_path(snapshot,'diagnostics.rng.sync'), **measured, **cpu_times(proc._handle))
                    if args.perf:
                        item.update(json.loads((directory/'perf.jsonl').read_text().splitlines()[-1]))
                        item['python_hash_s'] = hashing_s
                    item['turn_wall_s'] = item['wall_s'] - curve[-1]['wall_s'] if curve else None
                    item['boundary_s'] = item['turn_wall_s']-item['simulation_s'] if curve else None
                    if curve:
                        total = item['system_total_s']-curve[-1]['system_total_s']
                        item['machine_cpu_percent'] = 100*(1-(item['system_idle_s']-curve[-1]['system_idle_s'])/total) if total else None
                        item['process_cpu_delta_s'] = item['process_cpu_s']-curve[-1]['process_cpu_s']
                    curve.append(item)
                    write(directory/'curve.json', curve)
                    write(directory/'paths.json', paths)
                    proc.stdin.write('continue\n'); proc.stdin.flush()
        except Exception as error:
            sampler_error = repr(error)
        finally:
            # EOF is a protocol failure handled by the host; never kill a paused or running engine.
            try:
                proc.stdin.close()
            except BrokenPipeError:
                pass
        code = proc.wait(); reader.join(); proc.stdout.close()
    result = json.loads((directory/'result.json').read_text()) if (directory/'result.json').exists() else None
    verdict, reasons = stand.judge(result, code, False, mode, args.turns, 'none', run_dir=str(directory))
    if sampler_error:
        verdict = 'INCONSISTENT'
        reasons.append('sampler failed: ' + sampler_error)
    unsupported = []
    calls = directory/'calls.jsonl'
    if calls.exists():
        with calls.open() as source:
            for line in source:
                if '"event":"unsupported"' in line:
                    unsupported.append(json.loads(line))
    records = samples + curve
    report = dict(run_dir=str(directory), pid=proc.pid, architecture='x86' if args.x86 else 'x64',
        exit_code=code, verdict=verdict, reasons=reasons, wall_s=time.perf_counter()-started,
        turns_reached=max((r['turn'] for r in curve), default=0),
        completed_rounds=max(len(curve)-1,0), curve=curve,
        peak={k: max((r[k] for r in records), default=None) for k in
              ('working_set','private_bytes','commit','commit_peak','working_set_peak')},
        last_live_sample=samples[-1] if samples else None, unsupported=unsupported, result=result,
        semantic_paths=paths, manifest=manifest)
    report['inventories'] = inventories
    write(directory/'measurement.json', report)
    write(directory/'memory-samples.json', samples)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write(args.output, report)
    print(f'{verdict}: turn {report["turns_reached"]}, exit {code}, peak {report["peak"]}', flush=True)
    return 0 if verdict == 'PASS' else 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host', type=Path, required=True); p.add_argument('--dll', type=Path, required=True)
    p.add_argument('--db', type=Path, required=True); p.add_argument('--text', type=Path, required=True)
    p.add_argument('--fixture', type=Path, default=ROOT/'host/fixtures/big_43.lua')
    p.add_argument('--mods', type=Path)
    p.add_argument('--save', type=Path, help='resume a matching-profile big-43 runtime save')
    p.add_argument('--save-out', action='store_true', help='write checkpoint.c5rt at the final boundary')
    p.add_argument('--save-version', type=int, choices=(1, 2), help='override the native host layout for new saves; loads retain their version')
    p.add_argument('--runs-dir', type=Path, default=ROOT/'stand/runs')
    p.add_argument('--turns', type=int, default=100); p.add_argument('--label', required=True)
    p.add_argument('--output', type=Path, required=True); p.add_argument('--x86', action='store_true')
    p.add_argument('--perf', action='store_true', help='R7 component timings and process inventories')
    p.add_argument('--state-hash-every', type=stand.positive_interval,
                   help='full serialization every N turns plus initial/final (default 1)')
    p.add_argument('--perf-profile', type=Path, help='explicit R7 performance policy; separate from historical pins')
    p.add_argument('--journal-mode', choices=('full', 'summary'), help='default summary (R4 mode 2)')
    p.add_argument('--journal-io', choices=('open-close', 'persistent'), help='default open-close; persistent keeps the destination fixed')
    args = p.parse_args()
    profile = {}
    if args.perf_profile:
        profile = json.loads(args.perf_profile.read_text(), object_pairs_hook=stand.unique_object)
        stand.exact_keys(profile, 'version name state_hash_every' + ''.join(' '+k for k in ('journal_mode', 'journal_io') if k in profile), 'performance profile')
        if type(profile['version']) is not int or profile['version'] != 1 or not isinstance(profile['name'], str) or not profile['name']:
            p.error('invalid performance profile')
        if type(profile['state_hash_every']) is not int:
            p.error('state_hash_every must be an integer')
    args.state_hash_every = stand.positive_interval(str(args.state_hash_every or profile.get('state_hash_every', 1)))
    for key, choices, default in (('journal_mode', ('full', 'summary'), 'summary'),
                                  ('journal_io', ('open-close', 'persistent'), 'open-close')):
        value = getattr(args, key) or profile.get(key, default)
        if value not in choices:
            p.error('invalid '+key+' in performance profile')
        setattr(args, key, value)
    if not args.runs_dir.resolve().is_relative_to((ROOT/'stand/runs').resolve()):
        p.error('R4 run directories must stay under the existing D: runs junction')
    if args.x86 and (args.save or args.save_out):
        p.error('v1 saves require x64')
    for key in ('mods','save'):
        if getattr(args,key):
            setattr(args,key,getattr(args,key).resolve())
    for key in ('host','dll','db','text','fixture','output'):
        setattr(args,key,getattr(args,key).resolve())
    if args.turns < 1:
        p.error('turns must be positive')
    return run(args)


if __name__ == '__main__':
    raise SystemExit(main())
