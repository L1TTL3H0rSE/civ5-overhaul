"""D1 E5/E6: minimal D3D11 probe (ctypes COM). Hidden window + swap chain 3834x2120 + 4 staging textures of the
same size, N frames of clear/present/CopyResource/Map readback, then one of:
  clean        release everything, return normally
  exitprocess  ExitProcess(0) with everything still alive
  selfkill     TerminateProcess(self) with everything alive
  killed       spawn itself in 'hold' mode and TerminateProcess the child from outside (proc.kill)
Usage: d3d_probe.py MODE [frames=60] [w=3834] [h=2120]"""
import ctypes, ctypes.wintypes as w, subprocess, sys

mode = sys.argv[1]
frames = int(sys.argv[2]) if len(sys.argv) > 2 else 60
W = int(sys.argv[3]) if len(sys.argv) > 3 else 3834
H = int(sys.argv[4]) if len(sys.argv) > 4 else 2120

if mode == "killed":
    child = subprocess.Popen([sys.executable, "-I", __file__, "hold", str(frames), str(W), str(H)],
                             stdout=subprocess.PIPE, text=True)
    for ln in child.stdout:
        if ln.startswith("READY"):
            child.kill()  # TerminateProcess
            break
    child.wait()
    print("killed child exit", child.returncode)
    sys.exit(0 if child.returncode != 0 else 1)

u32 = ctypes.WinDLL("user32"); k32 = ctypes.WinDLL("kernel32"); d3d = ctypes.WinDLL("d3d11")
u32.CreateWindowExW.restype = w.HWND
u32.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, ctypes.c_void_p]


class DXGI_SWAP_CHAIN_DESC(ctypes.Structure):
    _fields_ = [("Width", w.UINT), ("Height", w.UINT), ("RefNum", w.UINT), ("RefDen", w.UINT), ("Format", w.UINT),
                ("Scanline", w.UINT), ("Scaling", w.UINT), ("SampleCount", w.UINT), ("SampleQuality", w.UINT),
                ("BufferUsage", w.UINT), ("BufferCount", w.UINT), ("OutputWindow", w.HWND), ("Windowed", w.BOOL),
                ("SwapEffect", w.UINT), ("Flags", w.UINT)]


class TEX2D(ctypes.Structure):
    _fields_ = [(n, w.UINT) for n in ("Width", "Height", "MipLevels", "ArraySize", "Format", "SampleCount",
                                      "SampleQuality", "Usage", "BindFlags", "CPUAccessFlags", "MiscFlags")]


class MAPPED(ctypes.Structure):
    _fields_ = [("pData", ctypes.c_void_p), ("RowPitch", w.UINT), ("DepthPitch", w.UINT)]


def arg(a):
    if isinstance(a, ctypes.c_void_p):
        return a.value
    if isinstance(a, (ctypes.Structure, ctypes.Array)):
        return ctypes.addressof(a)
    return a


def ref(x):
    return ctypes.addressof(x)


def call(obj, idx, restype, *args):
    vt = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    fn = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *[ctypes.c_void_p] * len(args))(vt[idx])
    r = fn(obj, *[arg(a) for a in args])
    if restype is ctypes.c_long and r < 0:
        raise OSError("COM call %d failed 0x%08X" % (idx, r & 0xFFFFFFFF))
    return r


release = lambda o: call(o, 2, ctypes.c_ulong)
hwnd = u32.CreateWindowExW(0, "STATIC", "d1-probe", 0x80000000, 0, 0, W, H, None, None, None, None)  # WS_POPUP, hidden
sd = DXGI_SWAP_CHAIN_DESC(W, H, 60, 1, 28, 0, 0, 1, 0, 0x20, 1, hwnd, True, 0, 0)  # R8G8B8A8, RT output, DISCARD
swap, dev, ctx, fl = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p(), w.UINT()
hr = d3d.D3D11CreateDeviceAndSwapChain(None, 1, None, 0, None, 0, 7, ctypes.byref(sd), ctypes.byref(swap),
                                       ctypes.byref(dev), ctypes.byref(fl), ctypes.byref(ctx))
assert hr == 0, hex(hr & 0xFFFFFFFF)
IID_Tex2D = (ctypes.c_ubyte * 16).from_buffer_copy(bytes.fromhex("f2aa156f08d2894e9ab4489535d34f9c"))  # ID3D11Texture2D
back = ctypes.c_void_p()
call(swap, 9, ctypes.c_long, 0, IID_Tex2D, ref(back))  # GetBuffer
rtv = ctypes.c_void_p()
call(dev, 9, ctypes.c_long, back, None, ref(rtv))  # CreateRenderTargetView
staging = []
for _ in range(4):
    t = ctypes.c_void_p()
    call(dev, 5, ctypes.c_long, TEX2D(W, H, 1, 1, 28, 1, 0, 3, 0, 0x20000, 0), None, ref(t))
    staging.append(t)
color = (ctypes.c_float * 4)(0.2, 0.4, 0.6, 1.0)
checksum = 0
for f in range(frames):
    color[0] = (f % 16) / 16
    call(ctx, 50, None, rtv, color)  # ClearRenderTargetView
    s = staging[f % 4]
    call(ctx, 47, None, s, back)  # CopyResource
    m = MAPPED()
    call(ctx, 14, ctypes.c_long, s, 0, 1, 0, m)  # Map READ
    checksum += ctypes.string_at(m.pData, 16)[0]
    call(ctx, 15, None, s, 0)  # Unmap
    call(swap, 8, ctypes.c_long, 0, 0)  # Present
print("READY frames", frames, "checksum", checksum, flush=True)
if mode == "hold":
    k32.Sleep(0xFFFFFFFF)
elif mode == "exitprocess":
    k32.ExitProcess(0)
elif mode == "selfkill":
    k32.TerminateProcess(w.HANDLE(-1), 0)
for o in staging + [rtv, back]:
    release(o)
call(ctx, 110, None)  # ClearState
call(ctx, 111, None)  # Flush
for o in (ctx, swap, dev):
    release(o)
u32.DestroyWindow(hwnd)
print("CLEAN")
