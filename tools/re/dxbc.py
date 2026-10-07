import ctypes, struct
from c5 import *
lo, hi = secs['.shader']; data = img[lo-BASE:hi-BASE]
d3dc = ctypes.WinDLL(r'C:\Windows\System32\d3dcompiler_47.dll')
class Blob(ctypes.Structure): pass
def disasm(code):
    blob = ctypes.c_void_p()
    hr = d3dc.D3DDisassemble(code, len(code), 0, None, ctypes.byref(blob))
    if hr != 0: return None
    vt = ctypes.cast(ctypes.cast(blob, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    ptr = ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p)(vt[3])(blob)
    size = ctypes.WINFUNCTYPE(ctypes.c_size_t, ctypes.c_void_p)(vt[4])(blob)
    s = ctypes.string_at(ptr, size).decode(errors='replace')
    ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt[2])(blob)
    return s
def blobs():
    i = 0
    while True:
        i = data.find(b'DXBC', i)
        if i < 0: return
        size = struct.unpack('<I', data[i+24:i+28])[0]
        if 0 < size < 0x100000: yield lo + i, data[i:i+size]
        i += 4
