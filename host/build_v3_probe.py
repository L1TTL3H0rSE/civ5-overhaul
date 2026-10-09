"""Build a private x86 Lookup observer, forwarding to the actual Firaxis library."""
from pathlib import Path
import build


def main():
    here = Path(__file__).resolve().parent
    out = here / 'out/v3-name-probe'
    out.mkdir(parents=True, exist_ok=True)
    source = (here/'host.cpp').read_text()
    signature = 'static bool snapshot(ICvGameContext1* ctx, const char* name) {'
    assert source.count(signature) == 1
    source = source.replace(signature, '#include "'+str(here/'v3_name_probe.h').replace('\\','/')+'"\n'+signature)
    marker = '    GetContext get = (GetContext)GetProcAddress(h, "DllGetGameContext");'
    assert source.count(marker) == 1
    source = source.replace(marker, '    if (!v3TraceNames(h)) { fail("V3 Lookup observer setup failed"); return 4; }\n'+marker)
    generated = out/'host-v3.cpp'
    generated.write_text(source, encoding='utf-8')
    build.OUT = str(out)
    build.SOURCES[0] = str(generated)
    build.INCLUDE_DIRS.append(str(here))
    build.build()


if __name__ == '__main__':
    main()
