"""Civ5 font pages: read/write the tile-indexed textures the game stores its glyph atlases in.

A page (512x512 virtual, A8; 256x256 BGRA for the sheets of icons used inside text) is stored as <name>.dds = atlas of unique NxN tiles and <name>-index.dds = L16 map of
tile numbers; N is the hex number in the 'BCnnn' tag at header offset 0x74. The UI shader samples
atlas[tile(index[cell])] with glyph UVs normalised by the size declared in the .ggxml, so a page of any resolution
can be supplied: 8x8 tiles under a 128x128 index give a 1024x1024 page for the same glyph rectangles."""
import os, re, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 're'))
import fpk
from PIL import Image

GAME = fpk.GAME
FONT_DIR = GAME + r'\Assets\UI\Fonts\Tw Cent MT'
SIZES = (14, 16, 18, 20, 22, 24)
TAG = 0x74
RAW = {'L': 'L', 'RGBA': 'BGRA'}        # PIL mode -> order of the bytes in the file


def ggxml(size, path=None):
    """-> (declared (w, h), [(layer name, src)], font attrs, [glyph dicts]) of a Tw Cen MT size, or of the file at path"""
    s = open(path or os.path.join(FONT_DIR, f'TwCenMT{size}.ggxml'), encoding='utf-8').read()
    dims = tuple(int(x) for x in re.search(r'<textures width="(\d+)" height="(\d+)"', s).groups())
    tex = re.findall(r'<texture name="([^"]*)" src="([^"]*)"', s)
    attrs = {k: int(v) for k, v in re.findall(r'(\w+)="(-?\d+)"', re.search(r'<glyphs ([^>]*)>', s).group(1))}
    glyphs = [{k: int(v) for k, v in re.findall(r'(\w+)="(-?\d+)"', g)} for g in re.findall(r'<glyph ([^>]*)/>', s)]
    return dims, tex, attrs, glyphs


_raw = {}
def raw(name):
    """file bytes from the game archives, by name (case-insensitive)"""
    if not _raw:                        # the icon sheets differ between the base game and the expansions: take the last
        for pattern, archive in (('twcenmt', ''), ('fonticons', 'Expansion2UITextures')):
            for p, n, size, off in fpk.find(pattern):
                if archive in p:
                    with open(p, 'rb') as f:
                        f.seek(off); _raw.setdefault(n.lower(), f.read(size))
    return _raw[name.lower()]


def tile_size(dds):
    return int(dds[TAG + 2:TAG + 5], 16)


def decode(atlas, index, mode='L'):
    """-> (page as PIL image of that mode, tile size)"""
    n = tile_size(index)
    ah, aw = struct.unpack_from('<2I', atlas, 12); ih, iw = struct.unpack_from('<2I', index, 12)
    a = Image.frombytes(mode, (aw, ah), atlas[128:128 + aw * ah * len(mode)], 'raw', RAW[mode])
    idx = struct.unpack_from(f'<{iw * ih}H', index, 128)
    per_row = aw // n
    page = Image.new(mode, (iw * n, ih * n))
    for cell, t in enumerate(idx):
        if t:
            x, y = t % per_row * n, t // per_row * n
            page.paste(a.crop((x, y, x + n, y + n)), (cell % iw * n, cell // iw * n))
    return page, n


def encode(page, n, atlas_hdr, index_hdr):
    """page ('L' or 'RGBA', multiple of n) -> (atlas dds, index dds), reusing the original 128-byte headers"""
    w, h = page.size; iw, ih = w // n, h // n
    mode, blank = page.mode, bytes(n * n * len(page.mode))
    tiles, order, idx = {blank: 0}, [blank], []
    for cy in range(ih):
        for cx in range(iw):
            t = page.crop((cx * n, cy * n, cx * n + n, cy * n + n)).tobytes('raw', RAW[mode])
            if t not in tiles:
                tiles[t] = len(order); order.append(t)
            idx.append(tiles[t])
    assert len(order) < 65536
    per_row = max(1, int(len(order) ** 0.5 + 0.999)); rows = -(-len(order) // per_row)
    a = Image.new(mode, (per_row * n, rows * n))
    for i, t in enumerate(order):
        a.paste(Image.frombytes(mode, (n, n), t, 'raw', RAW[mode]), (i % per_row * n, i // per_row * n))
    tag = b'BC%03X' % n

    def hdr(h0, hh, ww):
        b = bytearray(h0[:128]); struct.pack_into('<2I', b, 12, hh, ww); b[TAG:TAG + 5] = tag
        return bytes(b)
    return hdr(atlas_hdr, a.size[1], a.size[0]) + a.tobytes('raw', RAW[mode]), hdr(index_hdr, ih, iw) + struct.pack(f'<{len(idx)}H', *idx)


if __name__ == '__main__':           # self-check: every original page survives decode -> encode -> decode
    n_pages = 0
    for size in SIZES:
        dims, tex, attrs, glyphs = ggxml(size)
        for name, src in tex:
            base = src[:-4]
            atlas, index = raw(src), raw(base + '-index.dds')
            page, n = decode(atlas, index)
            assert page.size == dims, (src, page.size, dims)
            a2, i2 = encode(page, n, atlas, index)
            assert decode(a2, i2)[0].tobytes() == page.tobytes(), src
            n_pages += 1
            if len(sys.argv) > 1 and name in ('', f'TwCenMT{size}Stroke', f'TwCenMT{size}Shadow', f'TwCenMT{size}Soft'):
                page.save(os.path.join(sys.argv[1], f'{base}.png'))
        print(size, dims, [s for _, s in tex], attrs, 'glyphs', len(glyphs), 'tile', n)
    print('ok:', n_pages, 'pages round-trip')
