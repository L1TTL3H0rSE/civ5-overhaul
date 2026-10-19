"""launch.py <TASK> <worktree> [brief-file-name] [extra...] -> starts a detached `codex exec` with the brief, records the PID.

The session is started through WMI (Win32_Process.Create) so it lives outside Claude Code's job object: a Claude Code restart
must not end it, and CREATE_BREAKAWAY_FROM_JOB is not always permitted (refused after the 15 Oct reboot)."""
import json, subprocess, sys, tempfile, time
from pathlib import Path

PIPE = Path(r'C:\Dev\_Personal\_Mods\civ5\host\work\pipeline')


def inner(args):
    sys.path.insert(0, r'C:\Dev\_Personal\_Mods\civ5\stand')
    import pipeline
    task, worktree = args[0], args[1]
    brief_name = args[2] if len(args) > 2 else 'brief.txt'
    extra = args[3:]  # e.g. --enable computer_use, -c overrides
    d = PIPE / task
    prompt = (d / brief_name).read_text(encoding='utf-8')
    log_name = 'impl' + brief_name[len('brief'):-len('.txt')] + '.log'
    log = (d / log_name).open('w', encoding='utf-8')
    # hidden console inherited by codex children (no Terminal windows)
    p = subprocess.Popen([*pipeline.codex_command(), 'exec', *extra, '-C', worktree, '--skip-git-repo-check', prompt],
                         stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, cwd=worktree,
                         creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)
    (d / (log_name[:-4] + '.pid')).write_text(str(p.pid))


if sys.argv[1] == '--inner':
    inner(json.loads(Path(sys.argv[2]).read_text(encoding='utf-8')))
    sys.exit()

args = sys.argv[1:]
brief_name = args[2] if len(args) > 2 else 'brief.txt'
pid_file = PIPE / args[0] / ('impl' + brief_name[len('brief'):-len('.txt')] + '.pid')
before = pid_file.stat().st_mtime if pid_file.exists() else 0
af = Path(tempfile.mkstemp(suffix='.json', dir=Path(__file__).parent)[1])
af.write_text(json.dumps(args), encoding='utf-8')
pyw = str(Path(sys.executable).with_name('pythonw.exe'))
cmd = f'"{pyw}" "{__file__}" --inner "{af}"'
ps = ("$si=New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ShowWindow=[uint16]0}; "
      f"(Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{{CommandLine='{cmd}'; "
      f"CurrentDirectory='{args[1]}'; ProcessStartupInformation=$si}}).ReturnValue")
rc = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True).stdout.strip()
assert rc == '0', f'Win32_Process.Create returned {rc!r}'
for _ in range(60):
    if pid_file.exists() and pid_file.stat().st_mtime > before:
        break
    time.sleep(1)
else:
    raise SystemExit(f'{args[0]}: no new pid file after 60 s')
print(args[0], pid_file.read_text(), pid_file.name)
