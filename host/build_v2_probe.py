"""Build an isolated x86 test host; no changes to the candidate DLL or normal host."""
import os
from pathlib import Path
import subprocess
import build


def main():
    here = Path(__file__).resolve().parent
    out = here / 'out/v2-probe'
    out.mkdir(parents=True, exist_ok=True)
    source = (here / 'host.cpp').read_text()
    original = '{ "CIVILIZATION_ROME", "LEADER_AUGUSTUS" }'
    assert source.count(original) == 1
    source = source.replace(original, '{ getenv("CIV5_V2_SPAIN") ? "CIVILIZATION_SPAIN" : "CIVILIZATION_ROME", getenv("CIV5_V2_SPAIN") ? "LEADER_ISABELLA" : "LEADER_AUGUSTUS" }')
    signature = 'static bool snapshot(ICvGameContext1* ctx, const char* name) {'
    assert source.count(signature) == 1
    source = source.replace(signature, '#include "v2_probe.h"\n' + signature + '\n    if (!v2Probe(ctx, name)) return false;')
    generated = out / 'host-v2.cpp'
    generated.write_text(source, encoding='utf-8')
    build.OUT = str(out)
    build.SOURCES[0] = str(generated)
    original_run = subprocess.run

    def command(args, **kwargs):
        if Path(args[0]).name == 'clang-cl.exe':
            args = [*args, '/clang:-fno-access-control', '/I' + str(here)]
        return original_run(args, **kwargs)

    subprocess.run = command
    try:
        build.build()
    finally:
        subprocess.run = original_run


if __name__ == '__main__':
    main()
