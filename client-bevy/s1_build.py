"""S1 owned build, link and run gates. Never changes BV1 build defaults."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import tomllib

import build
from s1_vectors import HERE, ROOT, OUT, save, sha

STATUS = Path('C:/Dev/_Personal/_Mods/civ5/host/work/pipeline/S1c/impl-status.md')
RUST = build.RUST


def gate(label, threshold):
    while True:
        free = float(subprocess.check_output(['powershell', '-NoProfile', '-Command', build.GATE], text=True).strip())
        row = dict(time=time.time(), label=label, required_mb=threshold, free_commit_mb=free, wait_seconds=0 if free >= threshold else 60)
        OUT.mkdir(parents=True, exist_ok=True)
        # Each linker PID owns its log, avoiding concurrent append races.
        with (OUT/f'gate-{os.getpid()}.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row)+'\n')
        print('S1 gate', json.dumps(row), file=sys.stderr, flush=True)
        if free >= threshold:
            return
        time.sleep(60)


def env(target):
    value = build.environment()
    wrapper = OUT/'link.cmd'
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(f'@"{sys.executable}" "{Path(__file__).resolve()}" link %*\n', encoding='ascii')
    value.update(CARGO_BUILD_JOBS='2', CARGO_TARGET_DIR=str(target),
                 CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(wrapper),
                 RUSTFLAGS=value['RUSTFLAGS']+' -C linker-flavor=ld.lld -C link-self-contained=yes')
    return value


def ledger():
    packages = [p for p in tomllib.loads((HERE/'Cargo.lock').read_text())['package'] if 'checksum' in p]
    rows = [dict(name=p['name'], version=p['version'], sha256=p['checksum'],
                 url=f"https://static.crates.io/crates/{p['name']}/{p['name']}-{p['version']}.crate") for p in packages]
    save(OUT/'downloads-declared.json', rows)
    text = STATUS.read_text(encoding='utf-8').split('\n## Downloads')[0]
    text += '\n## Downloads\n\nLocked crates only. These identities are recorded BEFORE Cargo fetch/build. Rust toolchain reused read-only; no Rust component download.\n\n'
    text += '\n'.join(f"- {r['url']} SHA256 `{r['sha256']}`" for r in rows)+'\n'
    STATUS.write_text(text, encoding='utf-8')


def main():
    if len(sys.argv)>1 and sys.argv[1]=='link':
        gate('link', 8192)
        return subprocess.call([str(RUST/'lib/rustlib/x86_64-pc-windows-gnu/bin/rust-lld.exe'), *sys.argv[2:]])
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['fetch','build','run'])
    p.add_argument('--label', default='development')
    p.add_argument('--target', type=Path, default=HERE/'target')
    p.add_argument('--bin', default='civ5-s1')
    args, extra = p.parse_known_args()
    if args.action=='run':
        gate('scene '+args.label, 6144)
        return subprocess.call([str(args.target/'release'/f'{args.bin}.exe'), *extra])
    ledger()
    cargo = str(RUST/'bin/cargo.exe')
    command = [cargo, args.action, '--locked', '--manifest-path', str(HERE/'Cargo.toml')]
    if args.action=='fetch':
        command += ['--target', 'x86_64-pc-windows-gnu']
    else:
        command += ['--release', '--bin', args.bin, '-j', '2', *extra]
        if args.bin=='civ5-s1':
            command += ['--features', 's1']
        gate('cargo '+args.label, 8192)
    sources = {str(path.relative_to(ROOT)):sha(path) for path in
               [HERE/'Cargo.toml', HERE/'Cargo.lock', HERE/'build.rs',
                *sorted((HERE/'s1').glob('*.rs')), *sorted((HERE/'s1').glob('*.wgsl')),
                *sorted((HERE/'src').glob('*.rs')), *sorted((HERE/'src').glob('*.wgsl')),
                HERE/'src/client.manifest']}
    started = time.perf_counter()
    with (OUT/f'{args.label}.log').open('w', encoding='utf-8') as log:
        result = subprocess.run(command, cwd=ROOT, env=env(args.target), stdout=log, stderr=subprocess.STDOUT)
    row = dict(label=args.label, command=command, seconds=time.perf_counter()-started, exit=result.returncode,
               environment=env(args.target), lock_sha256=sha(HERE/'Cargo.lock'), sources=sources,
               sources_unchanged=all(sha(ROOT/name)==digest for name,digest in sources.items()))
    # Do not export the inherited environment (it may contain owner secrets).
    row['environment'] = {k:row['environment'][k] for k in ('RUSTC','RUSTFLAGS','CARGO_HOME','CARGO_BUILD_JOBS','CARGO_TARGET_DIR','CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER')}
    binary = args.target/'release'/f'{args.bin}.exe'
    if result.returncode==0 and args.action=='build':
        row['binary'] = dict(bytes=binary.stat().st_size, sha256=sha(binary))
        if args.bin=='civ5-client-bevy':
            shutil.copyfile(build.LUA_DLL, binary.parent/build.LUA_DLL.name)
    save(OUT/f'{args.label}.json', row)
    print(json.dumps(row, indent=2))
    return result.returncode


if __name__=='__main__':
    raise SystemExit(main())
