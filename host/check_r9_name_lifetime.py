"""Native ownership check of the exact VP getter body and the real CvString type.

This library-only probe supplies a live name table; it does not launch an engine.
Pointer identity checks ownership without reading the old getter's dangling result.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vp', required=True, type=Path)
    parser.add_argument('--build-dir', required=True, type=Path)
    parser.add_argument('--arch', choices=('AMD64', 'I386'), default='AMD64')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    work = args.out.resolve()
    work.mkdir(parents=True, exist_ok=False)
    production = args.vp/'CvGameCoreDLL_Expansion2/CvUnitClasses.cpp'
    text = production.read_text(encoding='utf-8-sig')
    start = text.index('const char* CvUnitEntry::GetUnitNames(int i) const')
    body = text[start:text.index('\n}', start)+2]
    source = work/'probe.cpp'
    source.write_text('''#include <cstdio>
#include <cstdlib>
#include "CvString.h"
bool CvAssertDlg(const char*, const char*, unsigned int, bool&, const char*) { abort(); }
#undef PRECONDITION
#define PRECONDITION(c, message) do { if (!(c)) abort(); } while (0)
class CvUnitEntry {
public:
    CvString* m_paszUnitNames;
    int GetNumUnitNames() const { return 1; }
    const char* GetUnitNames(int i) const;
};
''' + body + '''
int main() {
    const char* values[] = {"T", "TXT_KEY_SHORT", "TXT_KEY_MERCHANT_OF_VENICE_GIOVANNI_BALZONI"};
    bool pass = true;
    for (int i = 0; i < 3; ++i) {
        CvString name(values[i]);
        CvUnitEntry entry; entry.m_paszUnitNames = &name;
        const char* result = entry.GetUnitNames(0);
        bool owned = result == name.c_str();
        printf("case=%d bytes=%I64u table_pointer=%p returned=%p owned=%d\\n", i, (unsigned long long)name.size(), name.c_str(), result, owned);
        pass = pass && owned;
    }
    CvUnitEntry empty; empty.m_paszUnitNames = NULL;
    bool nullResult = empty.GetUnitNames(0) == NULL;
    printf("absent_table_returns_null=%d\\n", nullResult);
    return pass && nullResult ? 0 : 1;
}
''')
    binary = args.build_dir.resolve()
    tc = Path(os.environ['CIV5_TOOLCHAIN'])
    vc = tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7'
    sdk = tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0'
    env = dict(os.environ, INCLUDE=str(sdk/'Include')+';'+str(vc/'include'))
    if args.arch == 'I386':
        import build
        command = [str(tc/'llvm19/bin/clang-cl.exe'), '-m32', '-msse3', '/c', '/MD', '/EHsc',
            '/Ox', '/Ob2', '/Zc:wchar_t', '/Zc:sizedDealloc-', '/Zc:threadSafeInit-', '/fp:precise']
        command += ['/D'+d for d in build.DEFINES]
        command += ['/I'+str(Path(build.VP)/d) for d in build.INCLUDE_DIRS]
        command += [str(source), '/Fo'+str(work/'probe.obj')]
        machine, manifest, vc_lib, sdk_lib = 'x86', Path(__file__).with_name('host.manifest'), vc/'lib', sdk/'Lib'
    else:
        metadata = json.loads((binary/'build.json').read_text())
        command = next(row['argv'] for row in metadata['commands'] if row['name'] == 'r1_closed_data')
        command = [str(source) if item.replace('\\', '/').endswith('/host/r1_closed_data.cpp') else
                   '/Fo'+str(work/'probe.obj') if item.startswith('/Fo') else item for item in command]
        machine, manifest, vc_lib, sdk_lib = 'x64', binary/'host-amd64.manifest', vc/'lib/amd64', sdk/'Lib/x64'
    commands = [command, [str(tc/'llvm19/bin/lld-link.exe'), '/MACHINE:'+machine, '/SUBSYSTEM:CONSOLE',
        '/OUT:'+str(work/'probe.exe'), '/MANIFEST:EMBED', '/MANIFESTINPUT:'+str(manifest),
        '/LIBPATH:'+str(vc_lib), '/LIBPATH:'+str(sdk_lib),
        'msvcrt.lib', 'msvcprt.lib', 'kernel32.lib', str(work/'probe.obj')]]
    for index, command in enumerate(commands):
        child = subprocess.run(command, env=env, capture_output=True, text=True)
        (work/f'build-{index}.log').write_text(child.stdout+child.stderr)
        child.check_returncode()
    child = subprocess.run([work/'probe.exe'], capture_output=True, text=True)
    (work/'result.json').write_text(json.dumps(dict(status='PASS' if child.returncode == 0 else 'FAIL',
        architecture=args.arch, production=str(production.resolve()), getter_body=body, commands=commands,
        exit_code=child.returncode, stdout=child.stdout, stderr=child.stderr), indent=2)+'\n')
    print(child.stdout, end='')
    return child.returncode


if __name__ == '__main__':
    raise SystemExit(main())
