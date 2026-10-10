"""Portable, isolated BV1 build and measurements. Python standard library only."""
import argparse
import csv
import ctypes
from ctypes import wintypes
import hashlib
import io
import json
import os
import shutil
from pathlib import Path
import subprocess
import time
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / 'out'
RUST = Path('C:/Dev/_Personal/_Mods/civ5-p2-rust/runtime/toolchain/rust')
STATUS = Path('C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/BV1/impl-status.md')
LUA_DLL = Path('C:/Dev/_Personal/_Mods/civ5-r10/host/out/x64/r1_lua.dll')
GATE = '(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | ForEach-Object { ($_.CommitLimit - $_.CommittedBytes)/1MB }).ToString([cultureinfo]::InvariantCulture)'


def environment():
    env = os.environ.copy()
    env.update(RUSTC=str(RUST / 'bin/rustc.exe'),
               CARGO_HOME=str(HERE / '.cargo-home'),
               RUSTFLAGS='-C dlltool=C:/Dev/_Personal/_Mods/civ5/toolchain/llvm19/bin/llvm-dlltool.exe',
               CARGO_BUILD_JOBS='4', CARGO_TARGET_DIR=str(HERE / 'target'),
               CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(RUST / 'lib/rustlib/x86_64-pc-windows-gnu/bin/rust-lld.exe'),
               LUA_LIB=str(LUA_DLL.parent),
               LUA_LIB_NAME='r1_lua', LUA_LINK='dylib',
               BLAKE3_PURE='1')
    return env


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def downloads():
    packages = []
    lock = HERE / 'Cargo.lock'
    checksums = {}
    if lock.exists():
        checksums = {f"{p['name']}-{p['version']}": p.get('checksum')
                     for p in tomllib.loads(lock.read_text())['package']}
    for path in sorted((HERE / '.cargo-home/registry/cache').glob('*/*.crate')):
        name, version = path.stem.rsplit('-', 1)
        digest = sha(path)
        if path.stem in checksums and digest != checksums[path.stem]:
            raise ValueError(f'Cargo.lock checksum mismatch: {path.name}')
        packages.append(dict(name=name, version=version, bytes=path.stat().st_size,
                             url=f'https://static.crates.io/crates/{name}/{name}-{version}.crate',
                             sha256=digest, lock_verified=path.stem in checksums))
    index_bytes = sum(p.stat().st_size for p in (HERE / '.cargo-home/registry/index').rglob('*') if p.is_file())
    data = dict(crates=len(packages), crate_archive_bytes=sum(p['bytes'] for p in packages),
                registry_index_disk_bytes=index_bytes, packages=packages,
                byte_definition='Compressed .crate response payloads; index disk bytes separately. HTTP/TLS wire overhead NOT MEASURED.')
    save(OUT / 'downloads.json', data)
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    prior = STATUS.read_text(encoding='utf-8').split('\n## Download ledger')[0] if STATUS.exists() else (
        'STATUS: PARTIAL\n\nBV1 in progress. IMPLEMENTER 14a: no analyst artifacts or Firaxis binaries read; no game/engine run.\n')
    ledger = '\n## Download ledger\n\nCrates downloaded only by Cargo from crates.io. Rust components are listed separately above.\n\n'
    ledger += f"{len(packages)} archives; {data['crate_archive_bytes']} archive bytes; {index_bytes} registry index disk bytes.\n\n"
    ledger += '\n'.join(f"- {p['url']} SHA256 `{p['sha256']}` ({p['bytes']} bytes)" for p in packages) + '\n'
    STATUS.write_text(prior + ledger, encoding='utf-8')
    return data


class Counters(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage',
        'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage', 'PagefileUsage',
        'PeakPagefileUsage', 'PrivateUsage')]


def process_memory(pid):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    handle = kernel.OpenProcess(0x1000 | 0x10, False, pid)
    if not handle:
        return None
    try:
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return dict(private_bytes=counters.PrivateUsage, working_set_bytes=counters.WorkingSetSize)
        return None
    finally:
        kernel.CloseHandle(handle)


def memory_sample():
    raw = subprocess.check_output(['tasklist', '/fo', 'csv', '/nh'], text=True, errors='replace')
    processes = []
    for row in csv.reader(io.StringIO(raw)):
        if len(row) < 5 or row[0].lower() not in ('rustc.exe', 'ld.exe', 'ld.lld.exe', 'rust-lld.exe', 'lld-link.exe', 'gcc.exe', 'cc.exe'):
            continue
        memory = process_memory(int(row[1]))
        processes.append(dict(image=row[0], pid=int(row[1]), tasklist_mem_usage=row[4], memory=memory))
    return dict(at=time.time(), processes=processes,
                total_private_bytes=sum(p['memory']['private_bytes'] for p in processes if p['memory']))


def memory_gate(record, persist, query=None, sleep=time.sleep, clock=time.monotonic):
    start = clock()
    query = query or (lambda: float(subprocess.check_output(['powershell', '-NoProfile', '-Command', GATE], text=True).strip()))
    while True:
        free = query()
        item = dict(at=time.time(), free_commit_mb=free, elapsed_wait_seconds=clock() - start,
                    required_mb=8192, opened=free >= 8192)
        record.append(item)
        persist()
        print('memory gate:', json.dumps(item), flush=True)
        if free >= 8192:
            return True
        if clock() - start >= 90 * 60:
            return False
        sleep(60)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', default='cold')
    parser.add_argument('--fetch', action='store_true')
    parser.add_argument('--downloads', action='store_true')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.downloads:
        print(json.dumps({k: v for k, v in downloads().items() if k != 'packages'}, indent=2))
        return 0
    env = environment()
    cargo = str(RUST / 'bin/cargo.exe')
    if args.fetch:
        for command in ([cargo, 'generate-lockfile', '--manifest-path', str(HERE / 'Cargo.toml')],
                        [cargo, 'fetch', '--locked', '--target', 'x86_64-pc-windows-gnu', '--manifest-path', str(HERE / 'Cargo.toml')]):
            result = subprocess.run(command, cwd=ROOT, env=env)
            downloads()
            if result.returncode:
                return result.returncode
        return 0
    path = OUT / 'build.json'
    report = json.loads(path.read_text()) if path.exists() else dict(builds=[])
    record = dict(label=args.label, gate=[], status='WAITING', samples=[],
                  environment={k: env[k] for k in ('RUSTC', 'RUSTFLAGS', 'CARGO_HOME', 'CARGO_BUILD_JOBS', 'CARGO_TARGET_DIR', 'CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER', 'LUA_LIB', 'LUA_LIB_NAME', 'LUA_LINK', 'BLAKE3_PURE')},
                  sources={str(p.relative_to(ROOT)): sha(p) for p in [HERE / 'Cargo.toml', HERE / 'Cargo.lock', HERE / 'build.rs', *sorted(p for p in (HERE / 'src').rglob('*') if p.is_file())]},
                  peak_scope='all visible rustc/linker PIDs from tasklist; possible concurrent builds retained',
                  sample_seconds=5)
    report['builds'].append(record)
    persist = lambda: save(path, report)
    if not memory_gate(record['gate'], persist):
        record['status'] = 'BLOCKED'
        persist()
        return 3
    command = [cargo, 'build', '--locked', '--release', '--manifest-path', str(HERE / 'Cargo.toml')]
    record.update(command=command, status='RUNNING', started_at=time.time())
    started = time.perf_counter()
    persist()
    with (OUT / f'build-{len(report["builds"]):02d}-{args.label}.log').open('w', encoding='utf-8') as log:
        proc = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        while proc.poll() is None:
            record['samples'].append(memory_sample())
            persist()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
    record.update(exit=proc.returncode, elapsed_seconds=time.perf_counter() - started,
                  status='PASS' if proc.returncode == 0 else 'FAIL')
    record['sources_unchanged'] = all(sha(ROOT / p) == digest for p, digest in record['sources'].items())
    record['peak_sampled_private_bytes'] = max((s['total_private_bytes'] for s in record['samples']), default=0)
    exe = HERE / 'target/release/civ5-client-bevy.exe'
    if proc.returncode == 0:
        shutil.copyfile(LUA_DLL, exe.parent / 'r1_lua.dll')
        record['binary'] = dict(path=str(exe), bytes=exe.stat().st_size, sha256=sha(exe))
        record['lua'] = dict(dll=str(LUA_DLL), sha256=sha(LUA_DLL), bytes=LUA_DLL.stat().st_size,
                             import_library_sha256=sha(LUA_DLL.with_suffix('.lib')))
    report['downloads'] = {k: v for k, v in downloads().items() if k != 'packages'}
    persist()
    print(json.dumps({k: v for k, v in record.items() if k not in ('samples', 'sources')}, indent=2))
    return proc.returncode


if __name__ == '__main__':
    raise SystemExit(main())
