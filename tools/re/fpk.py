"""Firaxis .fpk archives: list and extract. python fpk.py <name-substring> [outdir]"""
import glob, os, struct, sys
GAME = r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V"

def entries(path):
    with open(path, 'rb') as f:
        d = f.read(16 << 20)
    assert d[4:8] == b'FPK_', path
    n = struct.unpack_from('<I', d, 10)[0]; o = 14
    for _ in range(n):
        ln = struct.unpack_from('<I', d, o)[0]; o += 4
        name = d[o:o + ln].decode('latin-1'); o += (ln + 3) & ~3
        o += 8                                  # timestamp
        size, off = struct.unpack_from('<II', d, o); o += 8
        yield name, size, off

def find(sub):
    for p in glob.glob(GAME + r'\**\*.fpk', recursive=True):
        for name, size, off in entries(p):
            if sub.lower() in name.lower():
                yield p, name, size, off

if __name__ == '__main__':
    out = sys.argv[2] if len(sys.argv) > 2 else None
    for p, name, size, off in find(sys.argv[1]):
        with open(p, 'rb') as f:
            f.seek(off); data = f.read(size)
        info = ''
        if data[:4] == b'DDS ':
            h, w, _, _, mips = struct.unpack_from('<5I', data, 12)
            pf, fourcc, bits, rm, gm, bm, am = struct.unpack_from('<I4s5I', data, 80)
            info = f'{w}x{h} mips={mips} pf={pf:#x} fourcc={fourcc!r} bits={bits} masks={rm:x}/{gm:x}/{bm:x}/{am:x}'
        print(os.path.relpath(p, GAME), '|', name, size, info)
        if out:
            os.makedirs(out, exist_ok=True)
            open(os.path.join(out, name), 'wb').write(data)
