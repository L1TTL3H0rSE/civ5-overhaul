"""S2a step 1: C6h native world basis as renderer-independent data and functions.

Native world is Z-up, x east, y north, global odd-row shift toward +X (C6h).
Everything here stays native; `to_renderer`/`from_renderer` are the single
point where a stack (chosen later by S1d) converts axes, normals and pick rays.
Loaded ground Z is not available anywhere in this module: it is None, never 0.
"""
import math
import struct

import numpy as np

SPEC_BASIS = "client/spec/c6h-world-basis.json"


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


SAMPLES = 64                      # raster samples per grid interval
SX, SY, SZ = 1.0, f32(.866), f32(.2)
THETA = f32(math.pi / 6)
PICK_PLANE_Z = 12.0               # flat hover/drag plane, not a terrain raycast
INV255 = f32(1 / 255)

# Consumer anchor offsets above a supplied ground point (C6-WORLD-07).
ANCHOR_OFFSET = {"city": 35, "unit": 35, "airbase-at-city": 35, "airbase": 25, "strike": 0, "yield": 0}

# Single axis boundary. Row vectors: renderer = native @ R. Both are proper
# rotations (det +1): winding/culling is unchanged and normals use the same R.
AXES = {
    "native-z-up": np.eye(3),
    "y-up-rh": np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float),  # (x,y,z) -> (x, z, -y)
}


def to_renderer(v, axes):
    """Native point/normal/direction (..., 3) -> renderer convention."""
    return np.asarray(v, float) @ AXES[axes]


def from_renderer(v, axes):
    """Inverse of to_renderer; use for pick rays before world_to_grid."""
    return np.asarray(v, float) @ AXES[axes].T


def _f32m(m):
    return np.array([[f32(x) for x in row] for row in m])


def _matrices(mode):
    c, s = math.cos(THETA), math.sin(THETA)
    S1 = np.diag([1, SY, 1, 1])
    Rz = np.array([[c, s, 0, 0], [-s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
    S2 = np.diag([f32(1 / (SAMPLES * f32(.866))), 1 / SAMPLES, 1, 1])
    K = np.eye(4)
    K[0][1] = -.5
    T = np.eye(4)
    T[3, :3] = (-1, -2, 3) if mode == 0 else (.5, -2, 1.5)
    M = _f32m(S1 @ Rz @ S2 @ K @ T)
    D = np.diag([1, 1, 0, 1])
    B = _f32m(D @ np.linalg.inv(M) @ D)       # cube -> raster; s ignored
    F = M.copy()                              # raster -> cube, enforce q+r+s=0
    F[:, 2] = [f32(-(F[i, 0] + F[i, 1])) for i in range(4)]
    F[2, :] = 0
    return M, B, F


def basis(width, height, wrap_x):
    mode = 1 if wrap_x else 0
    pw, ph = (width if wrap_x else width + 4), height + 4
    rw, rh = SAMPLES * pw, SAMPLES * ph
    ox, oy = rw / 2, f32(rh / 2 * SY)
    ex, ey = SAMPLES * pw - 1, f32((SAMPLES * ph - 1) * SY)
    M, B, F = _matrices(mode)
    return {
        "map": [width, height], "wrap_x": bool(wrap_x), "wrap_y": False, "mode": mode,
        "padded_grid": [pw, ph], "raster": [rw, rh], "scales": [SX, SY, SZ],
        "origin": [ox, oy], "extent": [ex, ey],
        "bounds": [[-ex / 2, ex / 2], [-ey / 2, ey / 2], [0, 255]],
        "padded_origin_grid": [0, -2] if wrap_x else [-2, -2],
        "raster_to_cube": F.tolist(), "cube_to_raster": B.tolist(), "affine_before_cube_constraint": M.tolist(),
    }


def grid_to_cube(x, y):
    q = x - math.floor(y / 2)
    return [q, y, -q - y]


def cube_to_grid(q, r):
    return [q + math.floor(r / 2), r]


def grid_to_world(b, x, y):
    """Loaded GridToWorld: (x, y, None, 1). Ground Z is UNKNOWN, never 0."""
    q, r, s = grid_to_cube(x, y)
    t = np.array([q, r, s, 1.0]) @ np.array(b["cube_to_raster"])
    ox, oy = b["origin"]
    return [f32(f32(t[0] * SX) - ox), f32(f32(t[1] * SY) - oy), None, 1]


def no_map_results():
    """Native shapes with no loaded map (not the same as a missing bridge)."""
    return {"GridToWorld": [0, 0, 0, 0], "HexToWorld": {"x": 0, "y": 0, "z": 0, "w": 0}}


def _round_half_away(v):
    return math.floor(v + .5) if v >= 0 else -math.floor(-v + .5)


def round_cube(c):
    """Round cube components, repair the largest residual; ties prefer q, r, s."""
    rc = [_round_half_away(v) for v in c]
    d = [abs(rc[i] - c[i]) for i in range(3)]
    i = max(range(3), key=lambda k: (d[k], -k))
    rc[i] = -(rc[(i + 1) % 3] + rc[(i + 2) % 3])
    return [int(v) + 0 for v in rc]


def world_to_cube(b, wx, wy):
    ox, oy = b["origin"]
    raster = np.array([(wx + ox) / SX, (wy + oy) / SY, 0.0, 1.0])
    return round_cube(list(raster @ np.array(b["raster_to_cube"]))[:3])


def world_to_grid(b, wx, wy):
    """Hover pick result; no X canonicalization or Y rejection (Map.GetPlot decides)."""
    q, r, s = world_to_cube(b, wx, wy)
    return cube_to_grid(q, r), [q, r, s]


def int16(v):
    return (int(v) + 0x8000) % 0x10000 - 0x8000


def hover_store(enabled, old_cube, candidate_cube, old_grid):
    """Store signed16 grid before the event; unchanged hexes emit nothing."""
    if not enabled or list(old_cube) == list(candidate_cube):
        return list(old_grid), False
    g = cube_to_grid(candidate_cube[0], candidate_cube[1])
    return [int16(g[0]), int16(g[1])], True


def unproject_pick(cursor, view, projection):
    """Normalized cursor at depth 0 and 1 -> intersection with the Z=12 plane."""
    inv = np.linalg.inv(np.array(view) @ np.array(projection))
    pts = []
    for depth in (0.0, 1.0):
        p = np.array([cursor[0], cursor[1], depth, 1.0]) @ inv
        pts.append(p[:3] / p[3])
    return plane_hit(*pts)


def plane_hit(near, far):
    near, far = np.asarray(near, float), np.asarray(far, float)
    t = (PICK_PLANE_Z - near[2]) / (far[2] - near[2])
    return t, list(near + t * (far - near))


def raster_sample_index(ix, iy, raster, mode, wrap_stride):
    """Mode 1 wraps X by C-style signed remainder; out-of-raster -> None."""
    if mode == 1:
        ix = int(math.fmod(100 * wrap_stride + ix, wrap_stride))
    ok = 0 <= ix < raster[0] and 0 <= iy < raster[1]
    return [ix, iy], ok


def source_height(raw, sz=SZ):
    """Raw sample arithmetic only; a source-piece sample is not a loaded plot Z."""
    return f32(f32((raw & 0xFFFF) * INV255) * sz)


def anchor(consumer, ground):
    """Offsets a supplied ground point; the loaded ground itself stays UNKNOWN."""
    return [ground[0], ground[1], ground[2] + ANCHOR_OFFSET[consumer]]


def water_flow(values, known_water_resource_present):
    return [f32(values[0] * f32(.01)), f32(values[1] * f32(.01)), float(values[2])], not known_water_resource_present


def map_header(data):
    """Civ5Map header: version byte (0x80 = scenario), width, height, players, flags."""
    v, w, h, _players, flags = struct.unpack_from("<BIIBI", data, 0)
    return {"version": v & 0x7F, "scenario": bool(v & 0x80), "dimensions": [w, h], "flags": flags, "wrap_x": bool(flags & 1)}


def dds_red_range(data):
    """Unsigned red range of mip 0 of an A16B16G16R16 (fourcc 36) DDS."""
    fourcc = struct.unpack_from("<I", data, 84)[0]
    h, w = struct.unpack_from("<II", data, 12)
    if fourcc != 36:
        raise ValueError(f"unsupported height DDS fourcc {fourcc}")
    px = np.frombuffer(data, "<u2", w * h * 4, 128).reshape(-1, 4)
    return int(px[:, 0].min()), int(px[:, 0].max())


def named_anchors(spec):
    """The seven inherited Rome-area anchors with loaded Z kept UNKNOWN."""
    b = basis(*spec["computed"]["basis"]["map"], spec["computed"]["basis"]["wrap_x"])
    out = []
    for p in spec["computed"]["named_plots"]:
        x, y = p["grid"]
        out.append({"name": p["name"], "grid": [x, y], "cube": grid_to_cube(x, y),
                    "world": grid_to_world(b, x, y), "spec_world": p["world"],
                    "terrain": p["terrain"], "feature": p["feature"], "plot_type": p["plot_type"],
                    "loaded_ground_z": None, "loaded_ground_z_status": "UNKNOWN: composed renderer raster unavailable (C6h)"})
    return out
