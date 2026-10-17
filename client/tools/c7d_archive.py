"""Losslessly compress large artifacts of explicitly named, completed private runs."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time

from c4b_profile import identity
from c7d_check import STORAGE, usage
from sv_gate import disk_gate, record
from sv_storage import write


def digest_stream(stream):
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b''):
        digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', nargs='+')
    args = parser.parse_args()
    active = subprocess.check_output(['powershell', '-NoProfile', '-Command',
        "Get-Process | Where-Object { $_.ProcessName -in @('client','civ5host64') } | Select-Object -ExpandProperty Path"], text=True)
    for name in args.runs:
        assert name.replace('-', '').isalnum()
        root = (STORAGE / 'runs/core/runs' / name).resolve(strict=True)
        assert root.parent == (STORAGE / 'runs/core/runs').resolve()
        assert str(root).casefold() not in active.casefold(), 'never archive an active native run'
        manifest = root / 'c7d-compressed-artifacts.json'
        assert not manifest.exists(), 'preserve prior archive receipt'
        rows = []
        for source in sorted(root.rglob('*')):
            if not source.is_file() or source.stat().st_size < 1024 * 1024:
                continue
            assert source.resolve().is_relative_to(root) and not source.is_symlink()
            before = identity(source)
            target = source.with_name(source.name + '.c7d.gz')
            assert not target.exists()
            free_c, free_e = (shutil.disk_usage(drive).free / 1024**3 for drive in ('C:/', 'E:/'))
            if free_c < 30 or free_e < 100:
                disk_gate('C7d private artifact compression')
            else:
                record(dict(command='C7d private artifact compression', time=time.time(), free_c_gb=free_c, free_e_gb=free_e, wait_seconds=0))
            with source.open('rb') as original, gzip.open(target, 'xb', compresslevel=1) as compressed:
                shutil.copyfileobj(original, compressed, 1024 * 1024)
            with gzip.open(target, 'rb') as compressed:
                assert digest_stream(compressed) == before['sha256']
            assert identity(source) == before, 'original artifact changed during compression'
            rows.append(dict(original=before, gzip=identity(target), decompressed_sha256_verified=True))
            write(manifest, rows)
            # Only this checked regular file in this closed task-owned run is removed;
            # its verified lossless bytes remain in the adjacent gzip artifact.
            assert source.resolve().is_relative_to(root)
            source.unlink()
        print(name, len(rows), 'verified compressed artifacts', flush=True)
    print('private stored bytes', usage())


if __name__ == '__main__':
    main()
