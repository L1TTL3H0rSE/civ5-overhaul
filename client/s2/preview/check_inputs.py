"""Validate snapshot math and preview bounds without creating a GPU device."""
import hashlib
import json
import struct
import sys
from pathlib import Path

surface = Path(sys.argv[1])
payload = (surface / 'surface-u16le.bin').read_bytes()
assert len(payload) == 169902080
assert hashlib.sha256(payload).hexdigest() == 'a43f1f6e086b98a438cbf097c1e5e985fc281dfbbfa32323ec589146879c8709'
meta_bytes = (surface / 'spec/c6k-surface-snapshot.json').read_bytes()
cam_bytes = (surface / 'spec/c6n-camera.json').read_bytes()
assert hashlib.sha256(meta_bytes).hexdigest() == '6802f3e6d03f6d063207b1b6c16df9db2419041f76ec9b9ddf0ddfb6351c9a77'
assert hashlib.sha256(cam_bytes).hexdigest() == 'a67d106209b07212469a53cee7810680b82fd8c97684ef0cc59586d21fb18d56'
meta, cameras = json.loads(meta_bytes), json.loads(cam_bytes)
assert meta['payload']['width'] == 10880 and meta['payload']['height'] == 7808
for s in meta['sentinels']:
    assert struct.unpack_from('<H', payload, 2 * (s['y'] * 10880 + s['x']))[0] == s['raw16']
assert 4063 <= 4319 <= 4575 < 10880 and 1984 <= 2240 <= 2496 < 7808
assert (4575 - 4063) // 8 + 1 == (2496 - 1984) // 8 + 1 == 65
assert 64 * 64 * 6 == 24576 and 64 * 65 + 64 == 4224
f32 = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]
samples = [struct.unpack_from("<H", payload, 2 * (y * 10880 + x))[0]
           for y in range(1984, 2497, 8) for x in range(4063, 4576, 8)]
assert len(samples) == 4225 and min(samples) == 0 and max(samples) == 54365 and len(set(samples)) == 1792
heights = [f32(f32(value * f32(1 / 255)) * f32(.2)) for value in samples]
print("sample statistics: count", len(samples), "distinct", len(set(samples)), "raw_min", min(samples), "raw_max", max(samples), "z_min", min(heights), "z_max", max(heights))
raw = struct.unpack_from('<H', payload, 2 * (2240 * 10880 + 4319))[0]
z = f32(f32(raw * f32(1 / 255)) * f32(.2))
world = [-1121., f32(f32(2240 * f32(.866)) - f32(3380.864013671875)), z, 1.]
c = cameras['snapshots'][0]
assert c['id'] == 'A6-r5c-idle-1'
def apply(v, m):
    return [sum(v[k] * m[k * 4 + j] for k in range(4)) for j in range(4)]
clip = apply(apply(world, c['values']['view']), c['values']['projection'])
assert clip[3] > 0 and abs(clip[0]) < clip[3] and abs(clip[1]) < clip[3] and 0 <= clip[2] <= clip[3], clip
assert c['values']['viewport']['width'] == 1914 and c['values']['viewport']['height'] == 1051
print('PASS hash, endian, sentinels, geometry bounds and Rome camera clip', clip)
