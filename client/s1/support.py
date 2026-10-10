"""Owned outputs, profile identity and mandatory free-commit gate for S1b."""
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / 'out'
SPEC = HERE.parent / 'spec/3d'
PROFILE_COMMIT = 'c6afea28ee8a86a26c857d3f87449d87f7fbbf91'
LAUNCH_COMMIT = 'ce74fdd3809e373035731e5686d719703670c3b2'
GAME = "Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def owned(path):
    path = Path(path).resolve()
    if OUT.resolve() not in path.parents:
        raise ValueError('output must be a child of client/s1/out')
    return path


def gate(command):
    OUT.mkdir(exist_ok=True)
    while True:
        result = subprocess.run(['powershell', '-NoProfile', '-Command',
            '(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | % { ($_.CommitLimit - $_.CommittedBytes)/1MB })'],
            capture_output=True, text=True, check=True)
        free = float(result.stdout.strip().replace(',', '.'))
        row = dict(command=command, time=time.time(), free_commit_mb=free, wait_seconds=0 if free >= 6144 else 60)
        with (OUT / 'memory-gates.jsonl').open('a', encoding='utf-8') as log:
            log.write(json.dumps(row) + '\n')
        print(f'MEMORY {command}: {free:.2f} MiB; ' + ('PASS' if free >= 6144 else 'WAIT 60 s'), flush=True)
        if free >= 6144:
            return row
        time.sleep(60)


def profile():
    files = {str(p.relative_to(SPEC)): hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
             for p in sorted(SPEC.rglob('*')) if p.is_file()}
    return dict(profile='S1-3D-v1', profile_commit=PROFILE_COMMIT, launch_commit=LAUNCH_COMMIT,
                canonical_utf8_lf_sha256=files, assets=json.loads((SPEC / 'assets.json').read_text()))


def check_profile():
    frozen = json.loads((HERE / 'profile.json').read_text(encoding='utf-8'))
    if profile() != frozen:
        raise ValueError('S1a profile changed; analyst must version corrections for both implementations')
    return frozen
