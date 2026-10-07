import ctypes, ctypes.wintypes as wt, struct, sys, re
sys.path.insert(0, r"C:\Users\Maks\AppData\Roaming\Claude\scratch-workspaces\3437f541-9ade-45ba-a3f2-0ee4465f43b5\bfe3ac08-358e-4145-aafe-8b89141b6693\scratch-2026-10-05-ffebad")
import civ5_uiscale_test as t
k32 = t.k32
class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p), ('AllocationProtect', wt.DWORD),
                ('PartitionId', wt.WORD), ('RegionSize', ctypes.c_size_t), ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]
k32.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
k32.VirtualQueryEx.restype = ctypes.c_size_t
def regions(h):
    a = 0
    while a < 0xFFFF0000:
        m = MBI()
        if not k32.VirtualQueryEx(h, a, ctypes.byref(m), ctypes.sizeof(m)): break
        base, size = m.BaseAddress or 0, m.RegionSize
        if m.State == 0x1000 and not (m.Protect & 0x100) and (m.Protect & 0xEE):  # committed, not guard, readable
            yield base, size, m.Type
        a = base + size
def flts(v):
    b = struct.unpack('<I', struct.pack('<f', v))[0]
    return [struct.pack('<I', b + d) for d in (-2, -1, 0, 1, 2)]
def scan(h, pats_a, pats_b, win=64):
    hits = []
    for base, size, typ in regions(h):
        buf, got = ctypes.create_string_buffer(size), ctypes.c_size_t()
        if not k32.ReadProcessMemory(h, base, buf, size, ctypes.byref(got)): continue
        data = buf.raw[:got.value]
        for pa in pats_a:
            for m in re.finditer(re.escape(pa), data):
                i = m.start()
                if i % 4: continue
                near = data[max(0, i - win): i + win]
                if any(pb in near for pb in pats_b):
                    hits.append((base + i, typ))
    return hits
if __name__ == '__main__':
    pid, base, h = t.find_game()
    bw = t.u32(h, base + t.BACKBUFFER_W); bh = t.u32(h, base + t.BACKBUFFER_H)
    print('exe base', hex(base), 'backbuffer', bw, bh)
    A = flts(2.0 / bw); B = flts(2.0 / bh) + flts(-2.0 / bh)
    hits = scan(h, A, B)
    print(len(hits), 'hits')
    img_lo, img_hi = base, base + 0x6484000 + 0x94400
    for a, typ in hits[:60]:
        tag = 'EXE+%#x (static %#x)' % (a - base, a - base + 0x400000) if img_lo <= a < img_hi else {0x20000: 'private', 0x40000: 'mapped', 0x1000000: 'image'}.get(typ, hex(typ))
        print(hex(a), tag, t.rd(h, a - 16, 48).hex(' ', 4))
