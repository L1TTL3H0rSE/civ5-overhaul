"""C5v/C5w: hash every file of a finished run into run-hashes.txt (append only), keep chosen small files, then delete the run."""
import hashlib
import os
from pathlib import Path
import shutil
import stat
import sys

# C5w: the storage follows the worktree (civ5-c5v / civ5-c5w).
TASK = Path(__file__).resolve().parents[2].name[5:]
STORAGE = Path('E:/civ5-' + TASK + ('-20261021' if TASK == 'c5x' else '-20261020'))
RUNS = 'out/core/runs' if TASK == 'c5x' else 'runs/core/runs'  # C5x: client/out -> E:/civ5-c5x-20261021/out
KEEP = ('m3-ui-run.json', 'c5j-dev.log', 'c5t-no-science.json', 'm4-ui.json', 'm4-reload.json', 'c5t-map-click.json', 'm4-checkpoint-before-save.json', 'c5v-stage3.json', 'm3-resume.json', 'c5w-memory.jsonl', 'client-memory-gate.json')


def main():
    name = sys.argv[1]
    assert name.replace('-', '').isalnum()
    root = STORAGE / RUNS / name
    assert root.is_dir(), root
    kept = STORAGE / 'kept' / name
    kept.mkdir(parents=True, exist_ok=True)
    with (STORAGE / 'run-hashes.txt').open('a', encoding='utf-8') as out:
        for path in sorted(p for p in root.rglob('*') if p.is_file()):
            digest = hashlib.sha256()
            with path.open('rb') as f:
                for block in iter(lambda: f.read(1 << 20), b''):
                    digest.update(block)
            out.write(f'{digest.hexdigest()} {path.stat().st_size} {path.relative_to(STORAGE)}\n')
            if path.name in KEEP or path.suffix == '.png' and path.parent.name == 'out' and path.name.startswith(('m3-frame-m4-', 'c5t-map-', 'm4-frame-')):
                shutil.copy2(path, kept / path.name)
    shutil.rmtree(root, onerror=lambda f, p, e: (os.chmod(p, stat.S_IWRITE), f(p)))
    print('pruned', name)


if __name__ == '__main__':
    main()
