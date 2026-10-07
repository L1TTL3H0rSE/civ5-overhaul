import ctypes, ctypes.wintypes as wt, struct, subprocess, sys, time
from importlib.machinery import SourceFileLoader
m = SourceFileLoader('launcher', r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V\civ5_uiscale.pyw").load_module()
k32 = m.k32; k32.OpenProcess.restype = wt.HANDLE
def pid():
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq CivilizationV_DX11.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True, errors='replace').stdout
    for line in out.splitlines():
        if 'CivilizationV_DX11' in line: return int(line.split(',')[1].strip('"'))
secs = int(sys.argv[1]) if len(sys.argv) > 1 else 45
t0 = time.time(); p = None
while time.time() - t0 < secs:
    p = pid()
    time.sleep(3)
    if p is None and time.time() - t0 > 12: break
print('pid after', round(time.time() - t0), 's:', p)
if p:
    h = k32.OpenProcess(0x410, False, p)      # QUERY_INFORMATION | VM_READ
    base = m.image_base(h); app = m.u32(h, base + m.APP_PTR)
    print('base', hex(base), 'app', hex(app))
    if app:
        print('UI size', struct.unpack('<ii', m.rd(h, app + m.SIZE_OFF, 8)), 'ortho', struct.unpack('<f', m.rd(h, app + m.ORTHO_OFF, 4))[0], struct.unpack('<f', m.rd(h, app + m.ORTHO_OFF + 20, 4))[0],
              'viewport', struct.unpack('<ii', m.rd(h, base + m.VIEWPORT_WH, 8)))
print(open(r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V\civ5_uiscale.log", encoding='utf-8').read()[-700:])
