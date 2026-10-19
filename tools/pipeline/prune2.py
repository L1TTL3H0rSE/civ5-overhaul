"""prune2.py [--run] <worktree-name>... -> remove ONLY the named merged civ5 worktrees from C: (owner: "Удаляй", 16 Oct). Dry run by default.

19 Oct lesson: the old KEEP-complement mode removed two live worktrees (civ5-c5o, civ5-c6k) whose names were not in KEEP. Now every
target is named explicitly, and a target is refused while any claude/codex process command line mentions its path.
Per worktree: skip if tracked changes; copy a real host/work/analysis dir to E:\\civ5-moved\\<wt>\\host\\work\\analysis (verified by
file count and bytes); unlink junctions/symlinks inside (link only); `git worktree remove --force`. Branches and commits stay.
"""
import os, shutil, subprocess, sys
from pathlib import Path

MAIN = Path(r'C:\Dev\_Personal\_Mods\civ5')
E = Path(r'E:\civ5-moved')
LOG = E / 'worktree-cleanup-20261016.log'
NEVER = {'civ5', 'civ5-a6', 'civ5-p2-rust', 'civ5-c2', 'civ5-cl6', 'civ5-rp1', 'civ5-s1b', 'civ5-s1c', 'civ5-r10', 'civ5-c6l', 'civ5-c6m', 'civ5-c6n', 'civ5-c6o', 'civ5-c6p', 'civ5-c6q', 'civ5-c6r', 'civ5-c6s', 'civ5-c6t', 'civ5-c6u', 'civ5-c6v', 'civ5-c6w', 'civ5-c6x', 'civ5-c6y', 'civ5-c6z'}


def git(*args, cwd=MAIN):
    return subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True)


def census(root):
    n = size = 0
    for dirpath, _, files in os.walk(root):
        for f in files:
            n += 1
            size += os.path.getsize(os.path.join(dirpath, f))
    return n, size


def unlink_links(root):
    removed = []
    for dirpath, dirnames, filenames in os.walk(root):
        for name in list(dirnames):
            p = os.path.join(dirpath, name)
            if os.path.isjunction(p) or os.path.islink(p):
                os.rmdir(p)  # removes the link itself
                dirnames.remove(name)
                removed.append(p)
        for name in filenames:
            p = os.path.join(dirpath, name)
            if os.path.islink(p):
                os.unlink(p)
                removed.append(p)
    return removed


def live_sessions():
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='claude.exe' or Name='codex.exe' or Name='pythonw.exe'\" | "
          "ForEach-Object { $_.CommandLine }")
    out = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True).stdout
    return out.lower()


run = '--run' in sys.argv
targets = [a for a in sys.argv[1:] if a != '--run']
if not targets:
    sys.exit('usage: prune2.py [--run] <worktree-name>...  (explicit targets only)')
cmdlines = live_sessions()
lines = []
worktrees = {Path(l[9:]).name: Path(l[9:]) for l in git('worktree', 'list', '--porcelain').stdout.splitlines() if l.startswith('worktree ')}
for name in targets:
    wt = worktrees.get(name)
    if wt is None:
        lines.append(f'SKIP {name}: not a registered worktree'); continue
    if name in NEVER:
        lines.append(f'SKIP {name}: protected'); continue
    if str(wt).lower() in cmdlines or name.lower() in cmdlines:
        lines.append(f'SKIP {name}: a live session references it'); continue
    if not wt.exists():
        lines.append(f'SKIP {wt}: missing'); continue
    if git('status', '--porcelain', '--untracked-files=no', cwd=wt).stdout.strip():
        lines.append(f'SKIP {wt}: uncommitted tracked changes'); continue
    an = wt / 'host/work/analysis'
    note = ''
    if an.is_dir() and not (os.path.isjunction(an) or os.path.islink(an)) and census(an) != (0, 0):
        dst = E / wt.name / 'host/work/analysis'
        note = f'analysis {census(an)} -> {dst}'
        if run:
            if not dst.exists():
                rc = subprocess.run(['robocopy', str(an), str(dst), '/E', '/COPY:DAT', '/R:1', '/W:1', '/NFL', '/NDL', '/NP', '/NJH'],
                                    capture_output=True).returncode
                assert rc < 8, f'robocopy {rc} for {an}'
            assert census(dst) == census(an), f'analysis copy mismatch for {wt}'
    if not run:
        lines.append(f'WOULD REMOVE {wt.name} {note}'); continue
    links = unlink_links(wt)
    r = git('worktree', 'remove', '--force', str(wt))
    ok = r.returncode == 0 and not wt.exists()
    lines.append(f'{"REMOVED" if ok else "FAILED"} {wt.name}; links unlinked {len(links)}; {note}; {r.stderr.strip()[:200]}')
lines.append(f'C: free {shutil.disk_usage("C:/").free / 2**30:.1f} GB')
print('\n'.join(lines))
if run:
    E.mkdir(exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('owner: "Удаляй" (16 Oct)\n' + '\n'.join(lines) + '\n')
