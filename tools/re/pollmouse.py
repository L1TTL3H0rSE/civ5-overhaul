import sys, time, struct
sys.path.insert(0, r"C:\Users\Maks\AppData\Roaming\Claude\scratch-workspaces\3437f541-9ade-45ba-a3f2-0ee4465f43b5\bfe3ac08-358e-4145-aafe-8b89141b6693\scratch-2026-10-05-ffebad")
import civ5_uiscale_test as t
pid, base, h = t.find_game()
app = t.u32(h, base + t.APP_PTR)
out = open(r"C:\Users\Maks\AppData\Local\Temp\c5re\mouse_log.txt", 'w')
first = t.rd(h, app + 0x654, 8); w0 = time.time()
while t.rd(h, app + 0x654, 8) == first and time.time() - w0 < 600:
    time.sleep(0.01)
last = None; t0 = time.time()
while time.time() - t0 < 40:
    b = t.rd(h, app + 0x654, 0x28)
    f = struct.unpack('<10f', b)
    cur = (round(f[0], 1), round(f[1], 1), round(f[4], 1), round(f[5], 1), round(f[6], 4), round(f[7], 4))
    if cur != last:
        out.write(f"{time.time()-t0:7.3f} px=({cur[0]},{cur[1]}) dpx=({cur[2]},{cur[3]}) norm=({cur[4]},{cur[5]})\n"); out.flush()
        last = cur
    time.sleep(0.001)
out.close()
