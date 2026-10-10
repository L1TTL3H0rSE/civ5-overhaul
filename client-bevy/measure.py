"""Measure our spikes with Windows DXGI ETW and tasklist; never launch the game."""
import argparse
import ctypes
from ctypes import wintypes
import datetime
import json
import os
from pathlib import Path
import statistics
import subprocess
import time
import xml.etree.ElementTree as ET

from build import OUT, ROOT, process_memory, save, sha

NS = {'e': 'http://schemas.microsoft.com/win/2004/08/events/event'}
PROVIDER = '{ca11c036-0102-4a2d-a6ad-f03cfed5d3c9}'


def timestamp(value):
    # ETW emits 100 ns precision. Keep integer ticks before subtracting.
    base, fraction = value.rstrip('Z').split('.')
    seconds = int(datetime.datetime.fromisoformat(base).replace(tzinfo=datetime.timezone.utc).timestamp())
    return seconds * 10_000_000 + int((fraction + '0000000')[:7])


def presents(path, pid):
    rows = []
    clock_offset = None
    for _, event in ET.iterparse(path, events=('end',)):
        if event.tag != '{' + NS['e'] + '}Event':
            continue
        system = event.find('e:System', NS)
        if system is not None:
            data = {e.get('Name', str(i)): e.text for i, e in enumerate(event.findall('e:EventData/e:Data', NS))}
            stamp = timestamp(system.find('e:TimeCreated', NS).get('SystemTime'))
            if 'StartTime' in data and clock_offset is None:
                # tracerpt on this machine writes local time with a malformed +02:59 offset.
                # Its trace-header StartTime is an exact UTC FILETIME for this same event.
                clock_offset = stamp - (int(data['StartTime']) - 116444736000000000)
            execution = system.find('e:Execution', NS)
            event_id = system.findtext('e:EventID', namespaces=NS)
            provider = system.find('e:Provider', NS)
            if (execution is not None and int(execution.get('ProcessID', '-1')) == pid
                    and event_id in ('42', '43') and provider is not None
                    and provider.get('Guid', '').lower().strip('{}') == PROVIDER.lower().strip('{}')):
                if clock_offset is None:
                    raise ValueError('ETW UTC trace-header clock anchor missing')
                rows.append(dict(id=int(event_id), ticks=stamp-clock_offset, data=data))
        event.clear()
    return rows


def windows(pid, close=False):
    user = ctypes.WinDLL('user32', use_last_error=True)
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user.IsWindowVisible.argtypes = [wintypes.HWND]
    user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    result = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    @callback_type
    def visit(hwnd, _):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user.IsWindowVisible(hwnd):
            rect = wintypes.RECT()
            user.GetClientRect(hwnd, ctypes.byref(rect))
            result.append(dict(hwnd=hwnd, client_size=[rect.right, rect.bottom]))
            if close:
                user.PostMessageW(hwnd, 0x10, 0, 0)  # normal WM_CLOSE to our own spike only
        return True
    user.EnumWindows(visit, 0)
    return result


def creation_ticks(proc):
    values = [wintypes.FILETIME() for _ in range(4)]
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    if not kernel.GetProcessTimes(int(proc._handle), *(ctypes.byref(v) for v in values)):
        raise ctypes.WinError(ctypes.get_last_error())
    return (values[0].dwHighDateTime << 32 | values[0].dwLowDateTime) - 116444736000000000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--label', required=True)
    parser.add_argument('--duration', type=float, default=20)
    parser.add_argument('args', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    exe = args.exe.resolve()
    allowed = {ROOT / 'client-bevy/target/release/civ5-client-bevy.exe',
               Path('C:/Dev/_Personal/_Mods/civ5-c3/client/out/client.exe')}
    if exe not in {p.resolve() for p in allowed}:
        parser.error('only the BV1 or read-only C3 spike is allowed')
    ctypes.WinDLL('user32').SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
    base = OUT / args.label
    session = f'BV1_DXGI_{time.time_ns()}'
    command = [str(exe), *(args.args[1:] if args.args[:1] == ['--'] else args.args)]
    record = dict(command=command, cwd=str(ROOT), binary_sha256=sha(exe), samples=[], etw_commands=[],
                  environment={'WGPU_BACKEND': os.environ.get('WGPU_BACKEND', 'unset: automatic selection')})
    start_trace = ['logman', 'start', session, '-ets', '-p', PROVIDER, '0x2', '5', '-o', str(base.with_suffix('.etl'))]
    result = subprocess.run(start_trace, capture_output=True, text=True)
    record['etw_commands'].append(dict(command=start_trace, exit=result.returncode, output=result.stdout + result.stderr))
    tracing = result.returncode == 0
    try:
        with base.with_suffix('.stdout.log').open('w', encoding='utf-8') as stdout, base.with_suffix('.stderr.log').open('w', encoding='utf-8') as stderr:
            proc = subprocess.Popen(command, cwd=ROOT, stdout=stdout, stderr=stderr)
            record.update(pid=proc.pid, creation_ticks=creation_ticks(proc))
            first_window = None
            started = time.monotonic()
            while proc.poll() is None:
                now = time.monotonic()
                visible = windows(proc.pid)
                if visible and first_window is None:
                    first_window = now
                sample = dict(at_ticks=time.time_ns() // 100, elapsed=now-started, windows=visible,
                              memory=process_memory(proc.pid),
                              tasklist=subprocess.check_output(['tasklist', '/fi', f'PID eq {proc.pid}', '/fo', 'csv', '/nh'], text=True, errors='replace').strip())
                record['samples'].append(sample)
                if (first_window is not None and now-first_window >= args.duration) or now-started > 90:
                    record['close_requested'] = windows(proc.pid, close=True)
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        record['still_running'] = True  # never terminate a process
                    break
                time.sleep(1)
            record['exit'] = proc.poll()
    finally:
        if tracing:
            stop = ['logman', 'stop', session, '-ets']
            result = subprocess.run(stop, capture_output=True, text=True)
            record['etw_commands'].append(dict(command=stop, exit=result.returncode, output=result.stdout + result.stderr))
        save(base.with_suffix('.json'), record)
    if tracing:
        convert = ['tracerpt', str(base.with_suffix('.etl')), '-o', str(base.with_suffix('.xml')), '-of', 'XML', '-y']
        result = subprocess.run(convert, cwd=OUT, capture_output=True, text=True)
        record['etw_commands'].append(dict(command=convert, exit=result.returncode, output=result.stdout + result.stderr))
        if result.returncode == 0:
            events = presents(base.with_suffix('.xml'), proc.pid)
            record['present_events'] = events
            starts = [row for row in events if row['id'] == 42]
            chains = sorted({row['data'].get('pIDXGISwapChain') for row in starts})
            record['swap_chains'] = chains
            record['test_presents'] = sum(int(row['data'].get('Flags', '0'), 0) & 1 != 0 for row in starts)
            record['clock_anchor'] = 'UTC FILETIME StartTime from the ETW trace header; tracerpt local SystemTime offset is not trusted'
            stops = [row['ticks'] for row in events if row['id'] == 43]
            record['present_stop_count'] = len(stops)
            if stops:
                record['startup_seconds'] = (stops[0]-record['creation_ticks']) / 10_000_000
            times = [(b-a)/10_000 for a, b in zip(stops[30:330], stops[31:331])]
            record.update(frame_samples_ms=times, median_frame_ms=statistics.median(times) if len(times) == 300 and len(chains) == 1 and not record['test_presents'] else None,
                          frame_definition='DXGI PresentStop intervals, 30 warmup frames then 300 intervals; wall/present cadence, not GPU-only time',
                          startup_definition='Windows process creation to first DXGI PresentStop; not complete UI readiness')
            at_menu = [s for s in record['samples'] if s['memory'] and len(stops) > 30 and s['at_ticks'] >= stops[30]]
            if at_menu:
                record['menu_private_bytes_median'] = statistics.median(s['memory']['private_bytes'] for s in at_menu)
                record['menu_memory_samples'] = len(at_menu)
    save(base.with_suffix('.json'), record)
    print(json.dumps({k:v for k,v in record.items() if k not in ('samples','present_events','frame_samples_ms')}, indent=2))


if __name__ == '__main__':
    assert timestamp('2026-10-10T12:00:00.1234567Z') % 10_000_000 == 1234567
    main()
