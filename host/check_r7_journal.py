"""Native R7 journal checks. Keeps every artifact; never loads or kills an engine."""
import argparse
import json
import os
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build-dir', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out, work = a.build_dir.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=False)
    tc = Path(os.environ['CIV5_TOOLCHAIN'])
    vc = tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7'
    sdk = tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0'
    env = dict(os.environ, INCLUDE=str(sdk/'Include')+';'+str(vc/'include'), CIV5_R7_PERF='1')
    source = work/'probe.cpp'
    source.write_text('''#include "r1_journal.h"
#include <cstdio>
#include <cstring>
#include <cstdlib>
extern "C" __declspec(noreturn) void __cdecl __std_terminate(void) { abort(); }
int main(int argc, char** argv) {
    r1_perf_reset();
    if (argc > 1 && !strcmp(argv[1], "rollover")) {
        for (int i = 0; i < 65537; ++i) r1_call("FDataStream::rollover");
        r1_unsupported("stop", "[42]");
    }
    r1_call("engine.R7"); r1_call("engine.R7"); r1_call("Database::R7");
    r1_call("FLua::R7"); r1_call("Localization::R7"); r1_call("FDataStream::R7");
    r1_call("argument", "[7]");
    puts(r1_perf_json().c_str()); fflush(stdout);
    if (argc > 1) return 0;
    r1_unsupported("stop", "[42]");
}
''')
    metadata = json.loads((out/'build.json').read_text())
    command = next(c['argv'] for c in metadata['commands'] if c['name'] == 'r1_journal')
    command = [str(source) if arg.replace('\\', '/').endswith('/host/r1_journal.cpp') else
               '/Fo'+str(work/'probe.obj') if arg.startswith('/Fo') else arg for arg in command]
    commands = [command, [str(tc/'llvm19/bin/lld-link.exe'), '/MACHINE:x64', '/SUBSYSTEM:CONSOLE',
        '/OUT:'+str(work/'probe.exe'), '/MANIFEST:EMBED', '/MANIFESTINPUT:'+str(out/'host-amd64.manifest'),
        '/LIBPATH:'+str(vc/'lib/amd64'), '/LIBPATH:'+str(sdk/'Lib/x64'),
        'msvcrt.lib', 'msvcprt.lib', 'kernel32.lib', str(work/'probe.obj'), str(out/'r1_journal.obj')]]
    for command in commands:
        child = subprocess.run(command, env=env, capture_output=True, text=True)
        (work/('compile.log' if '/c' in command else 'link.log')).write_text(child.stdout + child.stderr)
        child.check_returncode()
    results = []
    for persistent, mode in ((p, m) for p in ('0', '1') for m in ('0', '1', '2')):
        path = work/(persistent+'-'+mode+'.jsonl')
        child = subprocess.run([work/'probe.exe'], env=dict(env, CIV5_R1_JOURNAL=str(path),
                               CIV5_R1_JOURNAL_SUMMARY=mode, CIV5_R1_JOURNAL_PERSISTENT=persistent), capture_output=True, text=True)
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        assert child.returncode == 78, child.stderr
        assert rows[-1] == dict(event='unsupported', symbol='stop', args=[42])
        assert rows[-2] == dict(event='call', symbol='argument', args=[7])
        measured = json.loads(child.stdout)
        assert {k: v['calls'] for k, v in measured.items()} == dict(database=1, lua=1, localization=1, fireworks=1, other=3)
        assert all(v['seconds'] > 0 for v in measured.values())
        if mode == '0':
            assert len(rows) == 8 and all(r['event'] == 'call' for r in rows[:-1])
        if mode == '2':
            names = ('engine.R7', 'engine.R7', 'Database::R7', 'FLua::R7', 'Localization::R7', 'FDataStream::R7')
            h = 14695981039346656037
            for name in names:
                for byte in name.encode()+b'\0':
                    h = ((h ^ byte)*1099511628211) & (2**64-1)
            assert rows[0]['args'] == dict(calls=6, ordered_fnv1a64=f'{h:016x}', counts={n: names.count(n) for n in names})
        normal = work/(persistent+'-'+mode+'-normal.jsonl')
        returned = subprocess.run([work/'probe.exe', 'normal'], env=dict(env, CIV5_R1_JOURNAL=str(normal),
                                  CIV5_R1_JOURNAL_SUMMARY=mode, CIV5_R1_JOURNAL_PERSISTENT=persistent), capture_output=True)
        assert returned.returncode == 0
        assert normal.read_bytes() == b''.join(path.read_bytes().splitlines(keepends=True)[:-1])
        if persistent == '1':
            assert path.read_bytes() == (work/('0-'+mode+'.jsonl')).read_bytes()
        results.append(dict(mode=mode, persistent=persistent, exit_code=child.returncode, rows=rows, measured=measured))
    child = subprocess.run([work/'probe.exe'], env=dict(env, CIV5_R1_JOURNAL=str(work/'missing/calls.jsonl')),
                           capture_output=True)
    assert child.returncode == 74
    invalid_path_exit = child.returncode
    rollover = []
    for persistent in ('0', '1'):
        path = work/(persistent+'-rollover.jsonl')
        child = subprocess.run([work/'probe.exe', 'rollover'], env=dict(env, CIV5_R1_JOURNAL=str(path),
                               CIV5_R1_JOURNAL_SUMMARY='2', CIV5_R1_JOURNAL_PERSISTENT=persistent), capture_output=True)
        assert child.returncode == 78
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        assert len(rows) == 3 and rows[-1] == dict(event='unsupported', symbol='stop', args=[42])
        for row, count in zip(rows, (65536, 1)):
            h = 14695981039346656037
            for _ in range(count):
                for byte in b'FDataStream::rollover\0':
                    h = ((h ^ byte)*1099511628211) & (2**64-1)
            assert row['args'] == dict(calls=count, ordered_fnv1a64=f'{h:016x}', counts={'FDataStream::rollover':count})
        rollover.append(rows)
    assert rollover[0] == rollover[1]
    (work/'checks.json').write_text(json.dumps(dict(status='PASS', commands=commands, modes=results,
                                                  invalid_path_exit=invalid_path_exit, rollover=rollover), indent=2)+'\n')
    print('PASS: full/summary refusal, arguments, order fingerprint, adapter counters, rollover and open failure')


if __name__ == '__main__':
    main()
