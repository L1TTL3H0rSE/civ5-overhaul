"""Record the owner's last game session: errors from the game logs + the launcher's memory curve.

    python stand/playlog.py            # writes stand/playlogs/<launch time>.md, raw logs to host/work/playlogs/<launch time>/

Reads only. The game rewrites its Logs/ on every launch, so run this after each session you want to keep.
"""
import hashlib
import os
import re
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = Path(os.environ.get('USERPROFILE', '')) / 'Documents' / 'My Games' / "Sid Meier's Civilization 5"
GAME = Path(os.environ.get('CIV5_GAME_DIR', "Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V"))
ERROR = re.compile(r'error|nil value|attempt to|bad argument|stack traceback|assert', re.I)
NOISE = re.compile(r'ran without error|without errors', re.I)


def tail_session(launcher_log):
    """Lines of the last launch in civ5_uiscale.log (the launcher writes memory every 5 minutes)."""
    lines = launcher_log.read_text(encoding='utf-8', errors='replace').splitlines()
    starts = [i for i, l in enumerate(lines) if ' launch: ' in l]
    return lines[starts[-1]:] if starts else []


def counted(path, pattern):
    if not path.exists():
        return []
    hits = Counter()
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        if pattern.search(line) and not NOISE.search(line):
            hits[re.sub(r'^\[[0-9.]+\]\s*', '', line).strip()] += 1
    return hits.most_common()


def main():
    logs = DOCS / 'Logs'
    session = tail_session(GAME / 'civ5_uiscale.log')
    stamp = session[0][:8].replace(':', '') if session else 'unknown'
    day = max((p.stat().st_mtime for p in logs.glob('*.log')), default=0)
    name = f'{__import__("time").strftime("%Y-%m-%d", __import__("time").localtime(day))}-{stamp}'
    raw = ROOT / 'host' / 'work' / 'playlogs' / name
    raw.mkdir(parents=True, exist_ok=True)
    copied = {}
    for src in list(logs.glob('*.log')) + [GAME / 'CvAssert.log', GAME / 'civ5_uiscale.log']:
        if src.exists() and src.stat().st_size < 50 << 20:
            shutil.copyfile(src, raw / src.name)
            copied[src.name] = hashlib.sha256(src.read_bytes()).hexdigest()[:16]
    memory = [l for l in session if 'memory:' in l or 'exited' in l]
    free = [int(m.group(1)) for l in memory for m in [re.search(r'largest free block (\d+) MB', l)] if m]
    out = [f'# Game session {name}', '',
           f'Launch: `{session[0] if session else "n/a"}`', f'End: `{session[-1] if session else "n/a"}`', '',
           '## Memory (launcher, 32-bit address space)', '',
           f'Largest free block: start {free[0] if free else "?"} MB → min {min(free) if free else "?"} MB '
           f'({len(memory)} samples). Below ~300 MB the game drops UI textures (flicker/vanish); below ~150 MB it tends to crash.', '',
           '```', *memory[-8:], '```', '', '## Lua.log — errors (unique, count)', '']
    for text, n in counted(logs / 'Lua.log', ERROR)[:30]:
        out.append(f'- {n}× `{text[:220]}`')
    out += ['', '## CustomMods.log — warnings/errors', '']
    for text, n in counted(logs / 'CustomMods.log', re.compile(r'error|warning|fail|assert', re.I))[:20]:
        out.append(f'- {n}× `{text[:220]}`')
    out += ['', '## Asserts and crash dumps', '']
    assert_log = GAME / 'CvAssert.log'
    out.append(f'- CvAssert.log: {assert_log.stat().st_size if assert_log.exists() else 0} bytes, '
               f'mtime {__import__("time").strftime("%Y-%m-%d %H:%M", __import__("time").localtime(assert_log.stat().st_mtime)) if assert_log.exists() else "n/a"}')
    dumps = sorted((GAME / 'crashlogs').glob('*.dmp')) if (GAME / 'crashlogs').exists() else []
    out.append(f'- crash dumps in game dir: {len(dumps)} (newest {dumps[-1].name if dumps else "none"})')
    out += ['', '## Raw copies', '', f'`host/work/playlogs/{name}/` (ignored): ' + ', '.join(f'{k} {v}' for k, v in sorted(copied.items())), '',
            '## Classification (filled by the reviewer)', '', '- ']
    dest = ROOT / 'stand' / 'playlogs' / f'{name}.md'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(dest)


if __name__ == '__main__':
    main()
