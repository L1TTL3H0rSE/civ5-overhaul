"""Smooth scaling for the Civ5 UI: replacement pixel shaders that filter textures instead of point-sampling them.

Used by civ5_uiscale.pyw when civ5_uiscale.ini says "smooth = 1". The game's UI pixel shaders look a texture up
by the nearest texel, which shows as squares once the UI is drawn larger than 1:1. The shaders built here do a
bilinear lookup of the same texel grid (weighted by alpha, so transparent texels do not darken edges). At 1:1
with texels on pixel centres - text drawn from the 2x/3x glyph pages - the result is the same as before.

Most UI textures are "tile-indexed": t0 maps cells to tile numbers, t1 is an atlas of unique tiles, and four
constant-buffer rows describe them (tile size, index scale, index dims, atlas dims). A zero tile size means t1
is a plain texture. Both kinds go through one loop: a plain texture is treated as a single huge tile.

The code and its size are compiled into the game, so a replacement has to fit into the bytes of the original
shader. That rules out the HLSL compiler (its output is about twice too long) - the shaders are assembled here
from text in the notation of Microsoft's disassembler, and padded with nops to the exact original size.

Not replaced: the two-texture shader of ScrollAnim (its scrolling texture repeats, and this lookup clamps),
and the shaders without an indexed texture.
"""
import math
import struct

M32 = 0xffffffff
OPCODES = {'add': 0, 'and': 1, 'breakc': 3, 'discard': 13, 'div': 14, 'else': 18, 'endif': 21, 'endloop': 22,
           'frc': 26, 'ftoi': 27, 'ftou': 28, 'ge': 29, 'iadd': 30, 'if': 31, 'ilt': 34, 'imad': 35, 'ineg': 40,
           'ld': 45, 'loop': 48, 'lt': 49, 'mad': 50, 'mov': 54, 'movc': 55, 'mul': 56, 'nop': 58, 'resinfo': 61,
           'ret': 62, 'round_ne': 64, 'round_ni': 65, 'sample': 69, 'sample_l': 72, 'udiv': 78}
FLAGS = {'sat': 0x2000, 'nz': 0x40000, 'z': 0}                    # opcode token bits
DESTS = {'udiv': 2, 'if': 0, 'breakc': 0, 'discard': 0}            # leading operands that are written; default 1
TYPES = {'r': 0, 'v': 1, 'o': 2, 's': 6, 't': 7, 'cb': 8}
NOP, RET = 0x0100003a, 0x0100003e


def _operand(text, dest):
    if text == 'null':
        return [0xd000]
    if text.startswith('l('):
        vals = [struct.unpack('<I', struct.pack('<f', float(v)))[0] if '.' in v else int(v, 0) & M32
                for v in text[2:-1].replace(' ', '').split(',')]
        return [0x4002 if len(vals) == 4 else 0x4001] + vals
    neg = text.startswith('-')
    name, _, sel = text.lstrip('-').rpartition('.') if '.' in text else (text.lstrip('-'), '', '')
    kind = name.rstrip('0123456789[]')
    index = [int(n) for n in name[len(kind):].replace(']', '').split('[')]
    c = ['xyzw'.index(ch) for ch in sel]
    if not c:
        comps = 0                                                   # sampler: no components
    elif dest:
        comps = 2 | sum(1 << i for i in c) << 4                     # mask
    elif len(c) == 1:
        comps = 2 | 2 << 2 | c[0] << 4                              # one component
    else:
        comps = 2 | 1 << 2 | sum(v << 4 + 2 * i for i, v in enumerate(c))   # swizzle
    return [comps | TYPES[kind] << 12 | len(index) << 20 | neg << 31] + [0x41] * neg + index


def assemble(lines):
    """instructions in disassembler notation -> tokens; a line may hold several, separated by ';'"""
    out = []
    for line in lines:
        for ins in filter(None, (s.strip() for s in line.split('#')[0].split(';'))):
            mnemonic, _, rest = ins.partition(' ')
            op = max((o for o in OPCODES if mnemonic == o or mnemonic.startswith(o + '_')), key=len)
            flags = sum(FLAGS[f] for f in mnemonic[len(op) + 1:].split('_') if f)
            args, depth, cur = [], 0, ''
            for ch in rest:                                         # split on commas outside l(...)
                depth += (ch == '(') - (ch == ')')
                if ch == ',' and not depth:
                    args.append(cur.strip())
                    cur = ''
                else:
                    cur += ch
            args += [cur.strip()] if cur.strip() else []
            body = [t for i, a in enumerate(args) for t in _operand(a, i < DESTS.get(op, 1))]
            out += [OPCODES[op] | flags | (len(body) + 1) << 24] + body
    return out


# The lookup. r4 = (-0.5, -1, 1, 1/scale), r8 = int (1, 0, huge, float 1e-9); result in r3.
# {T} is the constant-buffer row with the tile size; {T1} index scale, {T2} index dims, {T3} atlas dims.
LOOKUP = '''
resinfo r0.xyzw, l(0), t1.xyzw              # plain texture: one tile larger than any texture, nothing to add
mov r2.xyz, r8.zxyx                         # r2 = tile size, tiles per atlas row, tile size or 0
if_nz cb0[{T}].x
  mul r0.xy, cb0[{T2}].xyxx, cb0[{T}].xxxx  # size in texels
  ftou r2.xz, cb0[{T}].xxxx
  ftou r2.y, cb0[{T3}].x
  udiv r2.y, null, r2.y, r2.x
endif
add r0.zw, r0.xxxy, r4.yyyy                 # size - 1
mad r0.xy, v0.xyxx, r0.xyxx, r4.xxxx        # texel coordinate of the top left tap...
div_sat r0.xy, r0.xyxx, r0.zwzz
mul r0.xy, r0.xyxx, r0.zwzz                 # ...kept between the first and the last texel centre
frc r1.xy, r0.xyxx
add r1.zw, -r1.xxxy, r4.zzzz
mul r1.xyzw, r1.zxxz, r1.wwyy               # weights of the taps (0,0) (1,0) (1,1) (0,1)
ftoi r6.zw, r0.xxxy                         # r6.zw = tap
mov r3.xyzw, r8.yyyw                        # sum, with a little alpha so that the division below is safe
mov r5.w, r8.y                              # mip 0 for ld
loop
  udiv r5.xy, r6.xy, r6.zwzz, r2.xxxx       # cell of the index, texel inside the tile
  ld r7.xyzw, r5.xyww, t0.xyzw
  mad r7.x, r7.x, cb0[{T1}].x, l(0.500000)
  ftou r7.x, r7.x                           # tile number
  udiv r7.y, r7.x, r7.x, r2.y               # its row and column in the atlas
  imad r5.xy, r7.xyxx, r2.zzzz, r6.xyxx
  ld r7.xyzw, r5.xyww, t1.xyzw
  mul r7.xyz, r7.xyzx, r7.wwww              # colour weighted by alpha
  mad r3.xyzw, r7.xyzw, r1.xxxx, r3.xyzw
  mov r1.xyzw, r1.yzwx
  iadd r6.zw, r6.zzzw, r8.xxxy              # next tap: the step turns 90 degrees each time
  mov r8.xy, r8.yxyy
  ineg r8.x, r8.x
  ilt r7.x, l(0), r8.x                      # back to (1, 0) after four
  breakc_nz r7.x
endloop
div r3.xyz, r3.xyzx, r3.wwww
'''.strip().split('\n')

# group (position of the shader among the UI pixel shaders, three feature levels each) ->
#   constant-buffer rows, clip rect row, tile size row, vertex inputs read besides v0.xy, output code
GROUPS = {
    0: (9, 3, 5, {1: 'xyzw'}, 'mul r3.w, r3.w, v1.w; movc o0.xyz, cb0[4].xxxx, v1.xyzx, r3.xyzx; mov o0.w, r3.w'),
    2: (9, 3, 5, {1: 'w'}, 'mul o0.w, r3.w, v1.w; mov o0.xyz, r3.xyzx'),
    4: (11, 6, 7, {1: 'xyzw'}, 'mul o0.xyzw, r3.xyzw, v1.xyzw'),
    7: (11, 6, 7, {0: 'z', 1: 'xyzw'}, 'ge r7.x, l(0.500000), v0.z; mul r3.xyzw, r3.xyzw, v1.xyzw; and o0.xyzw, r3.xyzw, r7.xxxx'),
    9: (8, 2, 4, {1: 'xyzw'}, 'mul r7.w, r3.w, v1.w; mov r7.xyz, v1.xyzx; movc o0.xyzw, cb0[3].xxxx, r7.xyzw, r3.xyzw'),
    10: (8, 2, 4, {}, 'mov o0.xyzw, r3.xyzw'),
}


def code(group, scale):
    """SM4.0 pixel shader tokens (after the version and length tokens) for a group"""
    rows, clip, tile, inputs, output = GROUPS[group]
    mask = lambda m: 2 | sum(1 << 'xyzw'.index(ch) for ch in m) << 4
    dcl = [0x04000059, 0x00208e46, 0, rows]                         # dcl_constantbuffer cb0[rows]
    for t in (0, 1):
        dcl += [0x04001858, 0x00107000, t, 0x5555]                  # dcl_resource_texture2d (float x4) tN
    dcl += [0x03001062, 0x00101000 | mask('xy'), 0]                 # dcl_input_ps linear v0.xy
    for reg, m in sorted(inputs.items()):
        dcl += [0x03001062, 0x00101000 | mask(m), reg]
    dcl += [0x04002064, 0x00101000 | mask('xy'), 2, 1]              # dcl_input_ps_siv linear noperspective v2.xy, position
    dcl += [0x03000065, 0x00102000 | mask('xyzw'), 0]               # dcl_output o0.xyzw
    dcl += [0x02000068, 9]                                          # dcl_temps 9
    body = [f'mov r4.xyzw, l(-0.500000, -1.000000, 1.000000, {1 / scale!r})',
            'mov r8.xyzw, l(1, 0, 0x40000000, 0x3089705f)',         # ints 1, 0, 2^30 and the float 1e-9
            'mul r7.xy, v2.xyxx, r4.wwww',                          # clip rect is in UI units
            f'lt r7.zw, r7.xxxy, cb0[{clip}].xxxz',
            f'lt r7.xy, cb0[{clip}].ywyy, r7.xyxx',
            'discard_nz r7.x; discard_nz r7.y; discard_nz r7.z; discard_nz r7.w']
    body += [s.format(T=tile, T1=tile + 1, T2=tile + 2, T3=tile + 3) for s in LOOKUP] + [output, 'ret']
    return dcl + assemble(body)


def chunks(blob):
    n = struct.unpack_from('<I', blob, 28)[0]
    return [(blob[o:o + 4], blob[o + 8:o + 8 + struct.unpack_from('<I', blob, o + 4)[0]])
            for o in struct.unpack_from(f'<{n}I', blob, 32)]


def replace(blob, group, scale, checksum):
    """The original shader container with its code replaced, same length. None if the group is not replaced."""
    if group not in GROUPS:
        return None
    parts = chunks(blob)
    room = len(next(d for name, d in parts if name in (b'SHDR', b'SHEX'))) // 4 - 2
    tokens = code(group, scale)
    assert len(tokens) <= room and tokens[-1] == RET, f'group {group}: {len(tokens)} tokens, room for {room}'
    tokens[-1:] = [NOP] * (room - len(tokens)) + [RET]
    shdr = struct.pack(f'<{room + 2}I', 0x40, room + 2, *tokens)    # ps_4_0: runs on every feature level the game uses
    out, body = bytearray(blob[:32 + 4 * len(parts)]), b''
    for name, data in parts:
        body += (b'SHDR' + struct.pack('<I', len(shdr)) + shdr) if name in (b'SHDR', b'SHEX') else name + struct.pack('<I', len(data)) + data
    out += body
    assert len(out) == len(blob)
    out[4:20] = checksum(out)
    return bytes(out)
