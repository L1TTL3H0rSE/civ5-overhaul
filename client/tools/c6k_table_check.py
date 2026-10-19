"""Check the measured C6k snapshot; this does not reproduce terrain generation."""
import base64
import copy
import hashlib
import json
import math
import struct


HASHES = {
    "raw16": "67e9ffa95f99641ae01fcb5ad93fb602786e7bf65106d7987dddafd910469f71",
    "world_x": "2af951390273a4be4aa28c67dd99bce9cfe0aac41ffa02e63119664d25a40d63",
    "world_y": "61bad77c6995658a55d6779559ccfcd626f69b27f1593b9cf828d50bfe5295d2",
    "z": "fe28b3dace9f64b2b8625f513ad66baec6a5eeecb57c247477584f7e00787bfe",
}
ANCHORS = [(65, 33, 15245), (66, 33, 15254), (66, 34, 15351),
           (65, 34, 23763), (64, 33, 15340), (65, 32, 9766), (66, 32, 9793),
           (0, 0, 14821), (1, 0, 15300), (0, 1, 15300)]


def require(ok, message):
    if not ok:
        raise ValueError("C6k: " + message)


def f32(value):
    return struct.unpack("<f", struct.pack("<f", value))[0]


def bits(value):
    return "0x%08x" % struct.unpack("<I", struct.pack("<f", value))[0]


def check(doc):
    require(doc["schema"] == "c6k-height-table/1", "schema")
    require(doc["phase"] == "Turn 129 (775 BC) idle after loading m2ref-T128-613bc25e.Civ5Save, "
            "France Back, Venice Refuse, CHOOSE PRODUCTION pending, no further input", "measured phase")
    require(doc["inputs"]["exe_sha256"] ==
            "5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf", "exe identity")
    require(doc["inputs"]["save_sha256"] ==
            "613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff", "save identity")
    require(doc["grid"] == {"width": 166, "height": 118, "plots": 19588,
                            "wrap_x": False, "order": "row-major, index = y*166 + x"}, "grid")
    arrays = {}
    for name, encoding in (("raw16", "H"), ("world_x", "f"), ("world_y", "f")):
        suffix = "le" if name == "raw16" else "f32_le"
        blob = base64.b64decode(doc[f"{name}_{suffix}_base64"], validate=True)
        require(len(blob) == 19588 * struct.calcsize(encoding), name + " length")
        require(hashlib.sha256(blob).hexdigest() == doc[f"sha256_{name}_{suffix}"] == HASHES[name],
                name + " measured digest")
        arrays[name] = struct.unpack("<19588" + encoding, blob)
    transform = doc["transform"]
    matrix = transform["matrix_row_major_f32"]
    require(len(matrix) == 16 and [bits(v) for v in matrix] == transform["matrix_bits"], "matrix bits")
    scales = [transform[k] for k in ("sx", "sy", "sz", "ox", "oy")]
    require([bits(v) for v in scales] == transform["sx_sy_sz_ox_oy_bits"] ==
            ["0x3f800000", "0x3f5db22d", "0x3e4ccccd", "0x45aa0000", "0x45534dd3"], "transform scales")
    inv = f32(1 / 255)
    require(transform["inv255_bits"] == bits(inv), "inverse 255")
    z = tuple(f32(f32(raw * inv) * scales[2]) for raw in arrays["raw16"])
    require(hashlib.sha256(struct.pack("<19588f", *z)).hexdigest() ==
            doc["z_f32_le_sha256"] == HASHES["z"], "computed Z digest")
    # Independent stdlib evaluation of the published C6k SSE order (the extractor used NumPy).
    indices = []
    for y in range(118):
        for x in range(166):
            q = x - y // 2
            v = (q, y, -q-y, 1)
            t = []
            for c in range(2):
                p = [f32(v[i] * matrix[i*4+c]) for i in range(4)]
                t.append(f32(f32(p[3]+p[2]) + f32(p[1]+p[0])))
            wx = f32(f32(t[0]*scales[0]) - scales[3])
            wy = f32(f32(t[1]*scales[1]) - scales[4])
            index = y*166+x
            require(bits(wx) == bits(arrays["world_x"][index]) and
                    bits(wy) == bits(arrays["world_y"][index]), "computed XY at %d,%d" % (x, y))
            indices.append([math.trunc(f32(f32(scales[3]+wx)/scales[0])),
                            math.trunc(f32(f32(scales[4]+wy)/scales[1]))])
    require(len(doc["named_plots"]) == 7 and len(doc["basis"]) == 3, "anchor inventory")
    for row, (x, y, raw) in zip(doc["named_plots"] + doc["basis"], ANCHORS, strict=True):
        index = y*166+x
        require((row["x"], row["y"], row["raw16"]) == (x, y, raw), "anchor identity")
        require(arrays["raw16"][index] == raw and row["height_index"] == indices[index], "anchor sample")
        for name, values in (("world_x", arrays["world_x"]), ("world_y", arrays["world_y"]), ("z", z)):
            require(row[name] == values[index] and row[name+"_bits"] == bits(values[index]), "anchor " + name)
        require(row["w"] == 1.0, "anchor w")
    raw = arrays["raw16"]
    require(doc["raw16_stats"] == {"min": min(raw), "max": max(raw), "count_15423": raw.count(15423)}, "sample statistics")
    all_z = [f32(f32(i*inv)*scales[2]) for i in range(65536)]
    require(all(a < b for a, b in zip(all_z, all_z[1:])), "raw16 to Z must be injective")


def validate(spec, self_test=False):
    path = spec / "c6k-height-table.json"
    require(path.stat().st_size <= 1 << 20, "table exceeds 1 MiB")
    doc = json.loads(path.read_text(encoding="utf-8"))
    check(doc)
    if self_test:
        mutations = [
            lambda d: d["grid"].update(width=165),
            lambda d: d["inputs"].update(save_sha256="0"*64),
            lambda d: d.update(raw16_le_base64="!"),
            lambda d: d.update(phase="Turn 130"),
            lambda d: d.update(sha256_world_x_f32_le="0"*64),
            lambda d: d["transform"].update(sz=1.0),
            lambda d: d["transform"]["matrix_row_major_f32"].__setitem__(0, 64.0),
            lambda d: d.update(z_f32_le_sha256="0"*64),
            lambda d: d["named_plots"].pop(),
            lambda d: d["named_plots"][0].update(x=64),
            lambda d: d["named_plots"][0].update(z_bits="0x41400000"),
            lambda d: d["basis"][0].update(height_index=[128, 128]),
        ]
        for mutate in mutations:
            bad = copy.deepcopy(doc)
            mutate(bad)
            try:
                check(bad)
            except ValueError:
                continue
            raise ValueError("C6k: corruption accepted")
        print(f"PASS: C6k rejects {len(mutations)} corrupted tables.")
    print("PASS: C6k measured snapshot: 19588 XYZ entries, 10 anchors, 65536 raw16/Z values. "
          "Placement generation, other map states and UI behavior NOT RUN.")
