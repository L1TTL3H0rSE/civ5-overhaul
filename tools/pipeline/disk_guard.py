"""disk_guard.py <roots-file> -> every 60 s check free space on C:, D: and E:; if below the floor, suspend every listed session tree and exit."""
import shutil, subprocess, sys, time
FLOOR_GB = {'C:/': 30, 'D:/': 40, 'E:/': 100}
roots_file = sys.argv[1]
while True:
    low = {d: round(shutil.disk_usage(d).free / 2**30, 1) for d in FLOOR_GB if shutil.disk_usage(d).free / 2**30 < FLOOR_GB[d]}
    if low:
        roots = open(roots_file).read().split()
        out = subprocess.run([sys.executable, __file__.replace('disk_guard.py', 'freeze.py'), 'suspend', *roots], capture_output=True, text=True).stdout
        print(f'LOW DISK {low}: suspended roots {roots}\n{out}')
        break
    time.sleep(60)
