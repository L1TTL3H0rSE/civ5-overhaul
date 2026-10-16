"""Run the provided CL5 canonical prefix against private, hash-preserved inputs."""
import argparse
import contextlib
import ctypes
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import time

from c4b_profile import OUT, REPO, identity, write
from sv_gate import disk_gate
from sv_storage import copy_file

ROOT = Path('D:/civ5-c5b-20261012')
ENV = dict(CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT='1', CIV5_R7_PERF='0',
           PYTHONDONTWRITEBYTECODE='1')


class GuardedFunction:
    """Preserve ctypes signatures/results; add admission before the published ABI call."""
    def __init__(self, function, before, after=None):
        object.__setattr__(self, '_function', function)
        object.__setattr__(self, '_before', before)
        object.__setattr__(self, '_after', after)

    def __getattr__(self, name):
        return getattr(self._function, name)

    def __setattr__(self, name, value):
        setattr(self._function, name, value)

    def __call__(self, *args):
        self._before()
        result = self._function(*args)
        if self._after:
            self._after(result)
        return result


def guarded_replay(command, log, receipt, receipt_path, entry=None, tutorial_settings=None):
    # The provided runner's legacy C-only checks are augmented at its caller boundary.
    load = {'civ5core_open', 'civ5core_load_save'}
    write_abi = load | {'civ5core_submit', 'civ5core_end_turn', 'civ5core_end_turn_interactive', 'civ5core_save'}
    receipt['admissions'] = []

    def admit(name, memory=False):
        disk_gate('C5b reference ' + name)
        if memory:
            while True:
                result = subprocess.check_output(['powershell', '-NoProfile', '-Command',
                    '(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | % { ($_.CommitLimit - $_.CommittedBytes)/1MB })'], text=True)
                free = float(result.strip().replace(',', '.'))
                assert free >= 0
                receipt['memory_gates'].append(dict(command=name, time=time.time(), free_commit_mb=free,
                                                    wait_seconds=0 if free >= 6144 else 60))
                write(receipt_path, receipt)
                if free >= 6144:
                    break
                time.sleep(60)
        receipt['admissions'].append(dict(name=name, memory=memory, time=time.time()))
        write(receipt_path, receipt)

    class Admission:
        def __init__(self, name, *args, **kwargs):
            if Path(str(name)).name.lower() in {'civ5core64.dll', 'cvgamecore_expansion2.dll', 'r1_lua.dll'}:
                admit('library ' + Path(str(name)).name, True)
            super().__init__(name, *args, **kwargs)

        def __getitem__(self, name):
            function = super().__getitem__(name)
            after = None
            if name == 'civ5core_open' and tutorial_settings is not None:
                def after(handle):
                    if not handle:
                        return
                    settings = self.civ5core_set_tutorial_settings
                    settings.argtypes = [ctypes.c_uint64, ctypes.c_char_p]
                    settings.restype = ctypes.c_int
                    assert settings(handle, str(tutorial_settings).encode('utf-8')) == 1, 'CL9 reference tutorial settings refused'
                    receipt.setdefault('tutorial_configured_handles', []).append(handle)
                    write(receipt_path, receipt)
            return GuardedFunction(function, lambda: admit(name, name in load), after) if name in write_abi else function

    cdll, windll, popen, copyfile = ctypes.CDLL, ctypes.WinDLL, subprocess.Popen, shutil.copyfile

    class GuardedCDLL(Admission, cdll):
        pass

    class GuardedWinDLL(Admission, windll):
        pass

    class GuardedPopen(popen):
        def __init__(self, args, *positional, **kwargs):
            executable = args[0] if isinstance(args, (list, tuple)) else args
            if 'civ5host64.exe' in str(executable).lower():
                admit('standalone host load', True)
                if tutorial_settings is not None:
                    args = [*args, '--tutorial-settings-copy', str(tutorial_settings)]
            super().__init__(args, *positional, **kwargs)

    def guarded_copy(source, destination, *args, **kwargs):
        if Path(source).stat().st_size >= 1 << 20:
            admit('copy ' + Path(source).name)
        return copyfile(source, destination, *args, **kwargs)

    old_argv, old_cwd = sys.argv, Path.cwd()
    loader_types = ctypes.cdll._dlltype, ctypes.windll._dlltype
    ctypes.CDLL, ctypes.WinDLL, subprocess.Popen, shutil.copyfile = GuardedCDLL, GuardedWinDLL, GuardedPopen, guarded_copy
    ctypes.cdll._dlltype, ctypes.windll._dlltype = GuardedCDLL, GuardedWinDLL
    try:
        os.environ.update(ENV)
        sys.dont_write_bytecode = True
        os.chdir(REPO)
        sys.argv = list(map(str, command[1:]))
        with log.open('w', encoding='utf-8') as output, contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            try:
                if entry is None:
                    runpy.run_path(str(command[1]), run_name='__main__')
                else:
                    raise SystemExit(entry())
            except SystemExit as result:
                return result.code or 0
        return 0
    finally:
        ctypes.CDLL, ctypes.WinDLL, subprocess.Popen, shutil.copyfile = cdll, windll, popen, copyfile
        ctypes.cdll._dlltype, ctypes.windll._dlltype = loader_types
        sys.argv = old_argv
        os.chdir(old_cwd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    args = parser.parse_args()
    assert args.name.replace('-', '').isalnum()
    assert REPO.name == 'civ5-c5b'
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip() == 'codex/C5b'
    # These two ignored output/input junctions are private to this worktree.
    assert (REPO / 'host/work/cl3').resolve() == ROOT / 'standalone-inputs'
    assert (REPO / 'host/work/cl5').resolve() == ROOT / 'standalone'
    target = ROOT / 'standalone' / args.name
    assert not target.exists(), 'preserve earlier runs; choose a fresh name'
    assert sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file()) < 40 * 1024**3
    profile = json.loads((OUT / 'm2-profile.json').read_text())
    inputs = []
    for key, filename in (('save', 'AutoSave_Post_0128 BC-0800.Civ5Save'),
                          ('database', 'modded.db'), ('localization', 'localization.db')):
        source = Path(profile['core'][key]['path'])
        before = identity(source)
        assert before['sha256'] == profile['core'][key]['sha256']
        destination = ROOT / 'standalone-inputs' / filename
        if not destination.exists():
            copy_file(source, destination)
        copied = identity(destination)
        assert copied['sha256'] == before['sha256']
        inputs.append(dict(source=before, copy=copied))
    binaries = {name: identity(OUT / 'core' / name) for name in
                ('civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll', 'civ5host64.exe')}
    for name, row in binaries.items():
        assert row['sha256'] == identity(Path('D:/civ5-cl6-20261011/out/cl6') / name)['sha256']
        expected = ('2a8a3038bed29d1cbcd15630be68f2a1a02a7123e10861f3329b53a553c72595'
                    if name == 'civ5host64.exe' else profile['core']['bundle_files'][name]['sha256'])
        assert row['sha256'] == expected, 'STOP: pinned CL6 bundle mismatch: ' + name
    receipt = dict(inputs=inputs, binaries=binaries, environment=ENV, memory_gates=[],
                   script='host/cl5_probe/run.py --turns 0', result='RUNNING')
    receipt_path = OUT / ('c5b-reference-' + args.name + '.json')
    while True:
        probe = subprocess.check_output(['powershell', '-NoProfile', '-Command',
            '(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | % { ($_.CommitLimit - $_.CommittedBytes)/1MB })'], text=True)
        free = float(probe.strip().replace(',', '.'))
        receipt['memory_gates'].append(dict(time=time.time(), free_commit_mb=free, wait_seconds=0 if free >= 6144 else 60))
        write(receipt_path, receipt)
        if free >= 6144:
            break
        time.sleep(60)
    disk_gate('C5b CL5 canonical prefix ' + args.name)
    log = ROOT / 'standalone' / (args.name + '-driver.log')
    command = [sys.executable, REPO / 'host/cl5_probe/run.py', '--bundle', OUT / 'core', '--out', target, '--turns', '0']
    result = guarded_replay(command, log, receipt, receipt_path)
    receipt.update(result='completed', exit=result, output=str(target), log=identity(log))
    if result == 0:
        admitted = [r['name'] for r in receipt['admissions']]
        assert admitted.count('civ5core_open') == admitted.count('civ5core_load_save') == 2
        assert admitted.count('standalone host load') == 1
    receipt['protected_inputs_unchanged'] = all(identity(Path(row['source']['path'])) == row['source'] and
                                               identity(Path(row['copy']['path'])) == row['copy'] for row in inputs)
    assert receipt['protected_inputs_unchanged']
    assert binaries == {name: identity(OUT / 'core' / name) for name in binaries}
    write(receipt_path, receipt)
    print('CL5 reference exit', result, 'receipt', receipt_path)
    return result


if __name__ == '__main__':
    events = []
    def call(value):
        events.append(value)
        return value + 1
    guarded = GuardedFunction(call, lambda: events.append('gate'))
    guarded.restype = 'kept'
    assert guarded(7) == 8 and events == ['gate', 7] and call.restype == guarded.restype == 'kept'
    raise SystemExit(main())
