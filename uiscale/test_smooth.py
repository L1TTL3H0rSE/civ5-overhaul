"""Checks for civ5_uismooth.py that need no running game: the assembler against Microsoft's compiler output,
the fit into the original shaders, and the replacement shaders executed on a real Direct3D 11 device next to
the game's own ones.

    python test_smooth.py            all checks (hardware device, then the WARP software device)
    python test_smooth.py --show 4   also print the disassembly of the shader built for group 4
    python test_smooth.py --images   also write work/smooth_*.png: real UI art before and after
"""
import ctypes
import importlib.machinery
import importlib.util
import os
import re
import struct
import sys
from ctypes import HRESULT, POINTER, WINFUNCTYPE, byref, c_char_p, c_float, c_size_t, c_uint, c_ulong, c_void_p, cast

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V"
sys.path.insert(0, HERE)
import civ5_uismooth as sm

_spec = importlib.util.spec_from_loader('uis', importlib.machinery.SourceFileLoader('uis', os.path.join(HERE, 'civ5_uiscale.pyw')))
uis = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(uis)

d3dc = ctypes.WinDLL('d3dcompiler_47')
d3d11 = ctypes.WinDLL('d3d11')
d3dc.D3DCompile.argtypes = [c_char_p, c_size_t, c_char_p, c_void_p, c_void_p, c_char_p, c_char_p, c_uint, c_uint,
                            POINTER(c_void_p), POINTER(c_void_p)]
d3dc.D3DDisassemble.argtypes = [c_char_p, c_size_t, c_uint, c_char_p, POINTER(c_void_p)]
d3d11.D3D11CreateDevice.argtypes = [c_void_p, c_uint, c_void_p, c_uint, c_void_p, c_uint, c_uint, POINTER(c_void_p),
                                    POINTER(c_uint), POINTER(c_void_p)]
d3d11.D3D11CreateDevice.restype = HRESULT


def method(obj, index, *argtypes, res=HRESULT):
    """COM method by vtable index"""
    vt = cast(cast(obj, POINTER(c_void_p))[0], POINTER(c_void_p))
    fn = WINFUNCTYPE(res, c_void_p, *argtypes)(vt[index])
    return lambda *a: fn(obj, *a)


def blob_bytes(b):
    data = ctypes.string_at(method(b, 3, res=c_void_p)(), method(b, 4, res=c_size_t)())
    method(b, 2, res=c_ulong)()
    return data


def disasm(code):
    out = c_void_p()
    if d3dc.D3DDisassemble(code, len(code), 0, None, byref(out)) < 0:
        raise ValueError('not a shader D3D can read')
    return [l for l in blob_bytes(out).decode(errors='replace').replace('\0', '').splitlines()
            if l.strip() and not l.startswith('//')]


VS = b'''
struct Out { float2 uv : TEXCOORD0; float2 uv2 : TEXCOORD1; float4 color : COLOR0; float4 pos : SV_POSITION; };
Out main(uint id : SV_VertexID)
{
    Out o;
    float2 p = float2(id == 1 ? 3 : -1, id == 2 ? -3 : 1);      // one triangle over the whole target
    o.pos = float4(p, 0, 1);
    o.uv = float2(p.x + 1, 1 - p.y) * 0.5 * float2(UVX, UVY);   // target pixel -> texture coordinate
    o.uv2 = float2(UV2X, 0);
    o.color = float4(0.9, 0.7, 0.5, 0.8);
    return o;
}'''


def compile_vs(defines):
    items = [x for k, v in defines.items() for x in (k.encode(), repr(float(v)).encode())]
    macros = (c_char_p * (len(items) + 2))(*items, None, None)
    code, err = c_void_p(), c_void_p()
    if d3dc.D3DCompile(VS, len(VS), None, macros, None, b'main', b'vs_4_0', 0, 0, byref(code), byref(err)) < 0:
        raise ValueError(blob_bytes(err).decode())
    return blob_bytes(code)


class Device:
    def __init__(self, warp):
        self.dev, self.ctx = c_void_p(), c_void_p()
        levels = (c_uint * 1)(0xb000)
        d3d11.D3D11CreateDevice(None, 5 if warp else 1, None, 0, levels, 1, 7, byref(self.dev), None, byref(self.ctx))
        self.keep = []

    def texture(self, w, h, fmt, data=None, bind=8, usage=0, cpu=0):
        desc, tex = struct.pack('<11I', w, h, 1, 1, fmt, 1, 0, usage, bind, cpu, 0), c_void_p()
        init = None
        if data is not None:
            buf = ctypes.create_string_buffer(bytes(data), len(data))
            self.keep.append(buf)
            init = struct.pack('<QII', ctypes.addressof(buf), len(data) // h, 0)
        method(self.dev, 5, c_char_p, c_char_p, POINTER(c_void_p))(desc, init, byref(tex))
        return tex

    def view(self, tex, target=False):
        v = c_void_p()
        method(self.dev, 9 if target else 7, c_void_p, c_void_p, POINTER(c_void_p))(tex, None, byref(v))
        return v

    def shader(self, blob, vertex=False, length=None):
        s = c_void_p()
        method(self.dev, 12 if vertex else 15, c_char_p, c_size_t, c_void_p, POINTER(c_void_p))(
            blob, length or len(blob), None, byref(s))
        return s

    def render(self, ps_blob, size, uv_scale, cb, textures, uv2x=0.25):
        """Draw one triangle over a size[0] x size[1] float target; -> array (h, w, 4), -1 where discarded.
        textures: {slot: (w, h, dxgi format, bytes)}"""
        w, h = size
        dev, ctx = self.dev, self.ctx
        target = self.texture(w, h, 2, bind=0x20)                               # R32G32B32A32_FLOAT, render target
        rtv = self.view(target, True)
        method(ctx, 50, c_void_p, POINTER(c_float * 4), res=None)(rtv, byref((c_float * 4)(-1, -1, -1, -1)))
        method(ctx, 33, c_uint, POINTER(c_void_p), c_void_p, res=None)(1, byref(rtv), None)
        method(ctx, 44, c_uint, c_char_p, res=None)(1, struct.pack('<6f', 0, 0, w, h, 0, 1))
        method(ctx, 24, c_uint, res=None)(4)                                    # triangle list
        vs = self.shader(compile_vs(dict(UVX=w * uv_scale[0], UVY=h * uv_scale[1], UV2X=uv2x)), True)
        method(ctx, 11, c_void_p, c_void_p, c_uint, res=None)(vs, None, 0)
        method(ctx, 9, c_void_p, c_void_p, c_uint, res=None)(self.shader(ps_blob), None, 0)
        srvs = (c_void_p * 4)()
        for slot, (tw, th, fmt, data) in textures.items():
            srvs[slot] = self.view(self.texture(tw, th, fmt, data))
        method(ctx, 8, c_uint, c_uint, POINTER(c_void_p), res=None)(0, 4, srvs)
        sampler = c_void_p()                                                    # point, clamp: the UI default
        method(dev, 23, c_char_p, POINTER(c_void_p))(struct.pack('<4IfII4f2f', 0, 3, 3, 3, 0, 1, 1, 0, 0, 0, 0, 0, 3.4e38), byref(sampler))
        method(ctx, 10, c_uint, c_uint, POINTER(c_void_p), res=None)(0, 4, (c_void_p * 4)(sampler, sampler, sampler, sampler))
        data = np.asarray(cb, dtype='<f4').tobytes()
        buf, keep = c_void_p(), ctypes.create_string_buffer(data, len(data))
        method(dev, 3, c_char_p, c_char_p, POINTER(c_void_p))(struct.pack('<6I', len(data), 0, 4, 0, 0, 0),
                                                              struct.pack('<QII', ctypes.addressof(keep), 0, 0), byref(buf))
        method(ctx, 16, c_uint, c_uint, POINTER(c_void_p), res=None)(0, 1, byref(buf))
        method(ctx, 13, c_uint, c_uint, res=None)(3, 0)
        staging = self.texture(w, h, 2, bind=0, usage=3, cpu=0x20000)
        method(ctx, 47, c_void_p, c_void_p, res=None)(staging, target)
        mapped = (c_void_p * 2)()                                               # pData, RowPitch | DepthPitch
        method(ctx, 14, c_void_p, c_uint, c_uint, c_uint, c_void_p)(staging, 0, 1, 0, byref(mapped))
        pitch = struct.unpack('<I', struct.pack('<Q', mapped[1] or 0)[:4])[0]
        raw = ctypes.string_at(mapped[0], pitch * h)
        method(ctx, 15, c_void_p, c_uint, res=None)(staging, 0)
        return np.frombuffer(raw, dtype='<f4').reshape(h, pitch // 4)[:, :w * 4].reshape(h, w, 4).copy()


def originals():
    data = open(os.path.join(GAME, 'CivilizationV_DX11.exe'), 'rb').read()
    found = [b for _, b in uis.blobs(data) if uis.patch_clip(b, 2)]
    assert len(found) == uis.CLIP_SHADERS
    return found


def test_assembler(orig):
    """Re-assemble the listing of each original SM4.0 shader: must give Microsoft's tokens back."""
    done = 0
    for blob in orig[2::3]:
        lines = [l.strip() for l in disasm(blob)]
        if any('|' in l for l in lines):            # abs() operands: not needed here, not supported
            continue
        code = dict(sm.chunks(blob))[b'SHDR']
        tokens = list(struct.unpack_from(f'<{len(code) // 4}I', code))
        i = 2
        while tokens[i] & 0x7ff >= 88:              # skip the declarations
            i += tokens[i] >> 24 & 0x7f
        mine = sm.assemble(l for l in lines if not l.startswith(('dcl_', 'ps_')))
        assert mine == tokens[i:], 'assembler differs from the compiler'
        done += 1
    return done


def text(lines):
    """instructions without declarations, padding, comments and the values of immediates"""
    out = []
    for line in lines:
        for ins in line.split('#')[0].split(';'):
            ins = re.sub(r'l\([^)]*\)', 'l()', ' '.join(ins.split()))
            if ins and not ins.startswith(('dcl_', 'ps_', 'nop')):
                out.append(ins)
    return out


def source(g):
    rows, clip, tile, inputs, output = sm.GROUPS[g]
    head = ['mov r4.xyzw, l()', 'mov r8.xyzw, l()', 'mul r7.xy, v2.xyxx, r4.wwww', f'lt r7.zw, r7.xxxy, cb0[{clip}].xxxz',
            f'lt r7.xy, cb0[{clip}].ywyy, r7.xyxx', 'discard_nz r7.x; discard_nz r7.y; discard_nz r7.z; discard_nz r7.w']
    return head + [l.format(T=tile, T1=tile + 1, T2=tile + 2, T3=tile + 3) for l in sm.LOOKUP] + [output, 'ret']


def test_fit(orig):
    """Every replacement fits, D3D reads it back as the text it was built from, and takes the padded container."""
    spare = {}
    for g in sm.GROUPS:
        tokens = sm.code(g, 2)
        for target in range(3):
            blob = orig[g * 3 + target]
            new = sm.replace(blob, g, 2, uis.dxbc_checksum)
            assert len(new) == len(blob) and new[4:20] == uis.dxbc_checksum(new)
            lines = [l.strip() for l in disasm(new)]
            assert lines[0] == 'ps_4_0' and text(lines) == text(source(g)), f'group {g}: D3D reads the code differently'
            room = len(next(d for n, d in sm.chunks(blob) if n in (b'SHDR', b'SHEX'))) // 4 - 2
            spare[g] = min(spare.get(g, 999), room - len(tokens))
    return spare


def image(rng, cells, tile):
    """Random RGBA test image built from few distinct tiles; -> (array h,w,4 uint8, textures for the indexed
    form, constant rows for it): transparent, opaque and in-between texels, some repeated tiles."""
    cw, ch = cells
    n = max(2, cw * ch * 2 // 3)
    tiles = rng.integers(0, 256, (n, tile, tile, 4), dtype=np.uint8)
    tiles[::3, ..., 3] = 255
    tiles[1::4, ..., 3] = 0
    index = rng.integers(0, n, (ch, cw)).astype('<u2')
    img = np.zeros((ch * tile, cw * tile, 4), dtype=np.uint8)
    for y in range(ch):
        for x in range(cw):
            img[y * tile:(y + 1) * tile, x * tile:(x + 1) * tile] = tiles[index[y, x]]
    per = int(np.ceil(np.sqrt(n)))
    rows = -(-n // per)
    atlas = np.zeros((rows * tile, per * tile, 4), dtype=np.uint8)
    for i in range(n):
        atlas[i // per * tile:(i // per + 1) * tile, i % per * tile:(i % per + 1) * tile] = tiles[i]
    tex = {0: (cw, ch, 56, index.tobytes()), 1: (per * tile, rows * tile, 28, atlas.tobytes())}     # R16_UNORM, RGBA8
    desc = [[tile, 0, 0, 0], [65535, 0, 0, 0], [cw, ch, 0, 0], [per * tile, rows * tile, 0, 0]]
    return img, tex, desc


def constants(group, desc=None, clip=(-1e9, 1e9, -1e9, 1e9), flag=0.0):
    rows, clip_row, tile_row, _, _ = sm.GROUPS[group]
    cb = np.zeros((rows, 4), dtype=np.float32)
    cb[clip_row] = clip
    cb[tile_row - 1, 0] = flag                      # groups 0 and 9: text mode; unused row in the others
    if desc:
        cb[tile_row:tile_row + 4] = desc
    return cb


def reference(img, k, size):
    """bilinear, clamped to the edge, colour weighted by alpha"""
    a = img.astype(np.float64) / 255
    h, w = a.shape[:2]
    out = np.zeros((size[1], size[0], 4))
    vx = np.clip((np.arange(size[0]) + 0.5) / k - 0.5, 0, w - 1)
    vy = np.clip((np.arange(size[1]) + 0.5) / k - 0.5, 0, h - 1)
    bx, by = np.floor(vx).astype(int), np.floor(vy).astype(int)
    fx, fy = vx - bx, vy - by
    for dy in (0, 1):
        for dx in (0, 1):
            t = a[np.minimum(by + dy, h - 1)][:, np.minimum(bx + dx, w - 1)]
            wgt = np.outer(fy if dy else 1 - fy, fx if dx else 1 - fx)[..., None] * t[..., 3:]
            out[..., :3] += t[..., :3] * wgt
            out[..., 3:] += wgt
    out[..., :3] /= out[..., 3:] + 1e-9
    return out


def close(a, b, tol, what):
    """compare what ends up on screen: alpha, and colour where there is any"""
    assert a.shape == b.shape, what
    err = max(np.abs(a[..., 3] - b[..., 3]).max(), np.abs(a[..., :3] * a[..., 3:] - b[..., :3] * b[..., 3:]).max())
    assert err < tol, f'{what}: differs by {err:.6f}'
    return err


def test_render(dev, orig):
    rng = np.random.default_rng(5)
    worst = dict(same=0.0, tiles=0.0, bilinear=0.0)
    for g in sm.GROUPS:
        rows, clip_row, tile_row, inputs, _ = sm.GROUPS[g]
        game = orig[g * 3 + 2]
        for tile, cells in ((4, (11, 7)), (1, (9, 13)), (8, (5, 6))):
            img, tex, desc = image(rng, cells, tile)
            h, w = img.shape[:2]
            plain = {1: (w, h, 28, img.tobytes())}
            for flag in ((0.0, 1.0) if g in (0, 9) else (0.0,)):
                for uv2x in ((0.25, 0.75) if g == 7 else (0.25,)):
                    # 1:1, texels on pixel centres, part of the picture clipped away: nothing may change
                    clip = (3, w - 2, 1, h - 4)
                    for textures, d in ((tex, desc), (plain, None)):
                        cb = constants(g, d, clip, flag)
                        a = dev.render(game, (w, h), (1 / w, 1 / h), cb, textures, uv2x)
                        b = dev.render(sm.replace(game, g, 1, uis.dxbc_checksum), (w, h), (1 / w, 1 / h), cb, textures, uv2x)
                        assert (a[..., 3] == -1).any() and ((a[..., 3] == -1) == (b[..., 3] == -1)).all(), 'clip rect'
                        worst['same'] = max(worst['same'], close(a, b, 2e-5, f'group {g} at 1:1'))
                    # larger: the same picture stored as tiles and as a plain texture must come out alike,
                    # and both must be the bilinear picture
                    for k in (2, 3, 1.5, 2.75):
                        size = (round(w * k), round(h * k))
                        new = sm.replace(game, g, k, uis.dxbc_checksum)
                        clip = (2, w - 3, 2, h - 1)                             # in UI units, k pixels each
                        a = dev.render(new, size, (1 / (w * k), 1 / (h * k)), constants(g, desc, clip, flag), tex, uv2x)
                        b = dev.render(new, size, (1 / (w * k), 1 / (h * k)), constants(g, None, clip, flag), plain, uv2x)
                        worst['tiles'] = max(worst['tiles'], close(a, b, 2e-5, f'group {g} x{k}: tiles against plain'))
                        old = dev.render(uis.patch_clip(game, k), size, (1 / (w * k), 1 / (h * k)), constants(g, desc, clip, flag), tex, uv2x)
                        cut = old[..., 3] == -1
                        assert cut.any() and (cut == (a[..., 3] == -1)).all(), f'group {g} x{k}: clip rect'
                        # what the game's shader does with a texel, applied to the filtered texel
                        ref = reference(img, k, size)
                        col = np.array([0.9, 0.7, 0.5, 0.8])
                        if g in (0, 9) and flag:
                            want = np.concatenate([np.broadcast_to(col[:3], ref[..., :3].shape), ref[..., 3:] * col[3]], -1)
                        elif g in (0, 2):
                            want = np.concatenate([ref[..., :3], ref[..., 3:] * col[3]], -1)
                        elif g in (4, 7):
                            want = ref * col * (uv2x <= 0.5)
                        else:
                            want = ref
                        want[cut] = -1
                        worst['bilinear'] = max(worst['bilinear'], close(a, want, 2e-4, f'group {g} x{k}: bilinear'))
    return worst

def game_texture(atlas, index):
    """a tile-indexed texture as the game stores it (two .dds files) -> (device textures, constant rows, size)"""
    tile = int(index[0x76:0x79], 16)
    ah, aw = struct.unpack_from('<2I', atlas, 12)
    ih, iw = struct.unpack_from('<2I', index, 12)
    ibits, abits = struct.unpack_from('<I', index, 88)[0], struct.unpack_from('<I', atlas, 88)[0]
    tex = {0: (iw, ih, 61 if ibits == 8 else 56, index[128:128 + iw * ih * ibits // 8]),          # R8 / R16
           1: (aw, ah, 87 if abits == 32 else 65, atlas[128:128 + aw * ah * abits // 8])}         # BGRA8 / A8
    return tex, [[tile, 0, 0, 0], [255 if ibits == 8 else 65535, 0, 0, 0], [iw, ih, 0, 0], [aw, ah, 0, 0]], (iw * tile, ih * tile)


def archived(name):
    sys.path.insert(0, os.path.join(HERE, '..', 'tools', 're'))
    import fpk
    for path, n, size, off in fpk.find(name):
        if n.lower() == name:
            with open(path, 'rb') as f:
                f.seek(off)
                atlas = f.read(size)
            for path2, n2, size2, off2 in [(path, *e) for e in fpk.entries(path)]:   # the index from the same archive
                if n2.lower() == name[:-4] + '-index.dds':
                    with open(path2, 'rb') as f:
                        f.seek(off2)
                        return atlas, f.read(size2)


def images(dev, orig):
    """work/smooth_art.png and smooth_text.png: the game's shader (left) and the replacement (right)"""
    from PIL import Image
    out = os.path.join(HERE, 'work')
    os.makedirs(out, exist_ok=True)

    def shot(blob, tex, desc, size, k, group, flag, crop):
        cb = constants(group, desc, flag=flag)
        a = dev.render(blob, (round(size[0] * k), round(size[1] * k)), (1 / (size[0] * k), 1 / (size[1] * k)), cb, tex)
        a = a[round(crop[1] * k):round(crop[3] * k), round(crop[0] * k):round(crop[2] * k)]
        rgb = a[..., :3] * a[..., 3:] + (1 - a[..., 3:]) * (np.array([38, 44, 52]) / 255)
        return Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8))

    def sheet(name, tex, desc, size, group, flag, crop, scales, zoom):
        rows = []
        for k in scales:
            old = shot(uis.patch_clip(orig[group * 3 + 2], k), tex, desc, size, k, group, flag, crop)
            new = shot(sm.replace(orig[group * 3 + 2], group, k, uis.dxbc_checksum), tex, desc, size, k, group, flag, crop)
            rows.append((old, new))
        w = max(o.size[0] for o, _ in rows) * zoom
        page = Image.new('RGB', (w * 2 + 12, sum(o.size[1] * zoom + 12 for o, _ in rows)), (90, 90, 90))
        y = 0
        for old, new in rows:
            for x, im in ((0, old), (w + 12, new)):
                page.paste(im.resize((im.size[0] * zoom, im.size[1] * zoom), Image.NEAREST), (x, y))
            y += old.size[1] * zoom + 12
        page.save(os.path.join(out, name))
        return page.size

    tex, desc, size = game_texture(*archived('unitportraits64_exp2.dds'))
    same = [dev.render(b, size, (1 / size[0], 1 / size[1]), constants(10, desc), tex)
            for b in (orig[32], sm.replace(orig[32], 10, 1, uis.dxbc_checksum))]
    close(same[0], same[1], 5e-4, 'real art at 1:1')     # 1/8 of an 8-bit step: rounding of the tap position
    print('art  ', sheet('smooth_art.png', tex, desc, size, 10, 0.0, (0, 0, 192, 64), (2, 1.5, 2.5), 2))
    fonts = os.path.join(HERE, '..', 'fonts', 'out', 'UI_4K', 'x2')
    tex, desc, size = game_texture(open(os.path.join(fonts, 'TwCenMT20Base.dds'), 'rb').read(),
                                   open(os.path.join(fonts, 'TwCenMT20Base-index.dds'), 'rb').read())
    same = [dev.render(b, size, (1 / size[0], 1 / size[1]), constants(0, desc, flag=1.0), tex)
            for b in (orig[2], sm.replace(orig[2], 0, 1, uis.dxbc_checksum))]
    close(same[0], same[1], 5e-4, 'text at 1:1')
    # the 2x glyph page at UI scale 2 (1:1), 1.5 and 1.25: k is screen pixels per texel
    print('text ', sheet('smooth_text.png', tex, desc, size, 0, 1.0, (0, 60, 520, 190), (1, 0.75, 0.625), 2))


def main():
    orig = originals()
    print('assembler: reproduces', test_assembler(orig), 'of the game\'s SM4.0 UI shaders token for token')
    print('fit: spare tokens per group', test_fit(orig))
    if '--show' in sys.argv:
        g = int(sys.argv[sys.argv.index('--show') + 1])
        print('\n'.join(disasm(sm.replace(orig[g * 3 + 2], g, 2, uis.dxbc_checksum))))
    for warp in (False, True):
        worst = test_render(Device(warp), orig)
        print('WARP' if warp else 'GPU ', 'largest differences:', {k: f'{v:.1e}' for k, v in worst.items()})
    if '--images' in sys.argv:
        images(Device(False), orig)
    print('ok')


if __name__ == '__main__':
    main()
