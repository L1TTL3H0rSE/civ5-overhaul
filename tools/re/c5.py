import pefile, struct, re, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
EXE = r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V\CivilizationV_DX11.exe"
pe = pefile.PE(EXE, fast_load=True)
BASE = pe.OPTIONAL_HEADER.ImageBase
img = pe.get_memory_mapped_image()
secs = {s.Name.rstrip(b'\0').decode(): (BASE + s.VirtualAddress, BASE + s.VirtualAddress + s.Misc_VirtualSize) for s in pe.sections}
md = Cs(CS_ARCH_X86, CS_MODE_32); md.detail = False
def rd(va, n): return img[va - BASE: va - BASE + n]
def u32(va): return struct.unpack('<I', rd(va, 4))[0]
def find_str(s):
    b = s.encode() + b'\0'
    return [BASE + m.start() for m in re.finditer(re.escape(b), img) if img[m.start()-1:m.start()] in (b'\0',)]
def xrefs(va, sec=None):
    pat = struct.pack('<I', va); out = []
    for name, (lo, hi) in secs.items():
        if sec and name != sec: continue
        chunk = img[lo - BASE: hi - BASE]
        for m in re.finditer(re.escape(pat), chunk): out.append((name, lo + m.start()))
    return out
def calls_to(target):
    lo, hi = secs['.text']; chunk = img[lo-BASE:hi-BASE]; out = []
    for m in re.finditer(b'\xe8', chunk):
        i = m.start()
        if i + 5 > len(chunk): break
        if (lo + i + 5 + struct.unpack('<i', chunk[i+1:i+5])[0]) & 0xffffffff == target: out.append(lo + i)
    return out
def dis(va, n=60, stop_ret=True):
    out = []
    for ins in md.disasm(rd(va, n * 8), va):
        out.append(f"{ins.address:08x}  {ins.mnemonic} {ins.op_str}")
        if len(out) >= n or (stop_ret and ins.mnemonic in ('ret', 'retn')): break
    return '\n'.join(out)
def func_start(va, maxback=0x3000):
    # walk back to common MSVC prologue / int3 padding
    for a in range(va, va - maxback, -1):
        b = rd(a, 3)
        if rd(a-1,1) in (b'\xcc', b'\x90', b'\xc3') and (b[:3] == b'\x55\x8b\xec' or b[:1] in (b'\x83', b'\x56', b'\x51', b'\x53', b'\x6a', b'\x8b', b'\x81', b'\x57')):
            return a
    return None
