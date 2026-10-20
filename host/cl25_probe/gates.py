"""CL20: memory and disk gate totals over the task's E area (records, waits, minima)."""
import json
from pathlib import Path

ROOTS = [Path('E:/civ5-cl25-20261020'), Path('C:/Dev/_Personal/_Mods/civ5-cl25/host/work/cl8')]


def rows(pattern):
    seen = set()
    for root in ROOTS:
        for path in root.rglob(pattern):
            if path.resolve() in seen: continue
            seen.add(path.resolve())
            for line in path.read_text(errors='replace').splitlines():
                try: yield json.loads(line)
                except ValueError: pass


def summary():
    memory = [r for r in rows('*memory-gates*.jsonl')]
    disk = [r for r in rows('*disk-gates*.jsonl')]
    free = [r[k] for r in memory for k in ('free_commit_mb', 'free_mb') if isinstance(r.get(k), (int, float))]
    return dict(memory_records=len(memory), memory_waits=sum(1 for r in memory if r.get('wait_seconds')),
                min_free_commit_mb=min(free) if free else None, disk_records=len(disk),
                disk_waits=sum(1 for r in disk if r.get('wait_seconds')),
                min_e_gb=min((r['e_free_gb'] for r in disk if 'e_free_gb' in r), default=None),
                min_c_gb=min((r['c_free_gb'] for r in disk if 'c_free_gb' in r), default=None))


if __name__ == '__main__':
    print(json.dumps(summary()))
