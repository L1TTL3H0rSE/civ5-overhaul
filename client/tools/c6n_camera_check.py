"""Validate the measured camera fixture and analytical projections, without native inputs."""
import copy
import hashlib
import json
import math
import struct

SEMANTIC_HASH = "f6fed3ad519cafde3d4c2a92b173393c50d5b1d5eaee6693e2838e39b8c723dd"
DUMP_HASHES = ["196b9e0bcb541dc42cb5c18c47fb6566fa0047cda289f05b955bc13072535412",
               "7e0896e93318acbaddf78bd1bb6c45cb6916b686d0e7448285c25f25fcf28d82"]
SENTINELS = ["near-centre", "far-centre", "right-edge", "left-edge",
             "top-edge", "bottom-edge", "behind-camera"]
PHASE = ("Turn 129, 775 BC, idle after loading m2ref-T128, France Back, Venice Refuse, "
         "CHOOSE PRODUCTION pending; before strategic round trip")


def require(ok, message):
    if not ok:
        raise ValueError("C6n: " + message)


def mul(vector, matrix):
    return [sum(vector[k] * matrix[k*4+c] for k in range(4)) for c in range(4)]


def semantic_hash(s):
    def floats(values):
        return struct.pack("<%df" % len(values), *values)
    viewport, zoom = s["viewport"], s["zoom"]
    blob = b"".join([
        floats([s["fov_y_degrees"], s["aspect"]]), floats(s["camera_to_world"]),
        floats([s["near"], s["far"]]),
        floats([zoom[k] for k in ("step", "base_height", "minimum", "maximum", "u")]),
        floats(s["projection"]), floats(s["view"]), floats(s["inverse_view"]),
        struct.pack("<4I2f", *[viewport[k] for k in
                              ("x", "y", "width", "height", "min_depth", "max_depth")]),
        struct.pack("<II", s["camera_image_count"], s["wrap_x"]),
        floats(s["camera_image_translation"]),
    ])
    return hashlib.sha256(blob).hexdigest()


def check(snapshot, vectors, height):
    require(snapshot["schema"] == "c6n-camera-snapshot/1" and snapshot["phase"] == PHASE,
            "snapshot schema/phase")
    require(snapshot["classification"] == "MEASURED two idle dumps from one load; not independent loads",
            "single-load qualification")
    require(snapshot["inputs"]["save_sha256"] == height["inputs"]["save_sha256"] and
            snapshot["inputs"]["original_exe_sha256"] == height["inputs"]["exe_sha256"] and
            snapshot["inputs"]["prepared_exe_sha256"] ==
            "a4d263e29809c1ec3d59ab2dab842d6a011e63b3c6886f0d8aea5571899c44d3",
            "source identity")
    require(snapshot["static_startup_getters"] == {"fov_parameter": 60.0, "far": 4000.0},
            "startup inputs")
    require(snapshot["matrix_convention"] == vectors["matrix_convention"] ==
            "row-major storage, row-vector multiplication, right-handed camera forward -Z, NDC depth 0..1",
            "matrix convention")
    pair = snapshot["snapshots"]
    require(len(pair) == 2 and [p["dump_sha256"] for p in pair] == DUMP_HASHES,
            "two distinct source dumps")
    require(pair[0]["values"] == pair[1]["values"], "idle snapshot equality")
    s = pair[0]["values"]
    require(all(p["semantic_sha256"] == SEMANTIC_HASH for p in pair) and
            semantic_hash(s) == SEMANTIC_HASH, "measured camera digest")
    require(s["eye"] == s["camera_to_world"][12:15], "eye/pose agreement")
    viewport = s["viewport"]
    width, height_px = viewport["width"], viewport["height"]
    expected_y_scale = 1 / math.tan(math.radians(s["fov_y_degrees"]) / 2)
    near, far = s["near"], s["far"]
    projection = [expected_y_scale/s["aspect"], 0, 0, 0,
                  0, expected_y_scale, 0, 0, 0, 0, far/(near-far), -1,
                  0, 0, near*far/(near-far), 0]
    require(all(abs(a-b) <= 1e-5 for a, b in zip(s["projection"], projection, strict=True)),
            "RH perspective coefficients")
    require(vectors["schema"] == "c6n-camera-vectors/1" and
            vectors["classification"] == "ANALYTICAL only; expected positions were not read from native controls",
            "analytical vector classification")
    rows = vectors["vectors"]
    anchors = height["named_plots"]
    require(len(rows) == 14 and [r["id"] for r in rows] ==
            [a["plot"] for a in anchors] + SENTINELS, "vector inventory")
    sentinels = [
        ([0, 0, -50], [width/2, height_px/2, 0]),
        ([0, 0, -4000], [width/2, height_px/2, 1]),
        ([600/s["projection"][0], 0, -600], [width, height_px/2, None]),
        ([-600/s["projection"][0], 0, -600], [0, height_px/2, None]),
        ([0, 600/s["projection"][5], -600], [width/2, 0, None]),
        ([0, -600/s["projection"][5], -600], [width/2, height_px, None]),
        ([0, 0, 600], [width/2, height_px/2, None]),
    ]
    for index, row in enumerate(rows):
        world_case = index < 7
        require(row["kind"] == ("ANALYTICAL world-to-viewport with measured matrix inputs" if world_case else
                               "ANALYTICAL camera-space sentinel; no native clipping disposition"),
                "per-vector analytical qualification")
        require(row["screen_tolerance"] == (0.003 if world_case else 1e-5) and
                row["depth_tolerance"] == 1e-5, "fixed tolerances")
        if world_case:
            anchor = anchors[index]
            require(row["grid"] == [anchor["x"], anchor["y"]] and row["world"] ==
                    [anchor[k] for k in ("world_x", "world_y", "z")], "measured world input")
            camera = mul(row["world"] + [1], s["view"])
        else:
            require((row["camera_xyz"], row["expected_screen_xyz"]) == sentinels[index-7],
                    "fixed near/far/edge/behind sentinel " + row["id"])
            camera = row["camera_xyz"] + [1]
        clip = mul(camera, s["projection"])
        require(math.isfinite(clip[3]) and clip[3] != 0, "finite homogeneous divisor")
        if not world_case:
            require(clip[3] == row["expected_clip_w"], "sentinel clip w")
        actual = [viewport["x"] + width*(1+clip[0]/clip[3])/2,
                  viewport["y"] + height_px*(1-clip[1]/clip[3])/2,
                  viewport["min_depth"] + (viewport["max_depth"]-viewport["min_depth"])*clip[2]/clip[3]]
        expected = row["expected_screen_xyz"]
        require(len(expected) == 3 and (world_case or index < 9 or expected[2] is None),
                "expected coordinate inventory")
        for component, (a, e) in enumerate(zip(actual, expected, strict=True)):
            if e is None:
                require(component == 2 and index >= 9, "only edge/behind depth may be absent")
            else:
                tolerance = row["depth_tolerance"] if component == 2 else row["screen_tolerance"]
                require(math.isfinite(e) and abs(a-e) <= tolerance, "projection " + row["id"])


def validate(spec, self_test=False):
    def read(name):
        path = spec / name
        require(path.stat().st_size <= 1 << 20, name + " size")
        blob = path.read_bytes().replace(b"\r\n", b"\n")
        return json.loads(blob), hashlib.sha256(blob).hexdigest()
    snapshot, snapshot_hash = read("c6n-camera.json")
    vectors, _ = read("c6n-camera-vectors.json")
    height, height_hash = read("c6k-height-table.json")
    require(vectors["text_hash_format"] == "UTF-8 with CRLF normalized to LF" and
            vectors["source_snapshot"] == "c6n-camera.json" and
            vectors["source_snapshot_sha256"] == snapshot_hash and
            vectors["height_table_sha256"] == height_hash ==
            "f9b2a54cff833374e068045339297443e5f9bfea77f28f719cd3355257a81b60",
            "linked input digests")
    check(snapshot, vectors, height)
    if self_test:
        mutations = [
            lambda s, v: s.update(phase="Turn 130"),
            lambda s, v: s.update(classification="MEASURED independent loads"),
            lambda s, v: s["static_startup_getters"].update(fov_parameter=45),
            lambda s, v: s["snapshots"][1].update(dump_sha256=DUMP_HASHES[0]),
            lambda s, v: s["snapshots"][0]["values"]["view"].__setitem__(0, 2),
            lambda s, v: s["snapshots"][0]["values"]["viewport"].update(width=3840),
            lambda s, v: s["snapshots"][0]["values"]["eye"].__setitem__(0, 0),
            lambda s, v: v.update(classification="MEASURED"),
            lambda s, v: v["vectors"].pop(),
            lambda s, v: v["vectors"][0].update(screen_tolerance=10),
            lambda s, v: v["vectors"][0]["world"].__setitem__(2, 12),
            lambda s, v: v["vectors"][0]["expected_screen_xyz"].__setitem__(0, 1000),
            lambda s, v: v["vectors"][-1].update(expected_clip_w=600),
            lambda s, v: v["vectors"][-1].update(camera_xyz=[0, 0, -600], expected_clip_w=600),
            lambda s, v: v["vectors"][9].update(camera_xyz=[0, 0, -600],
                                               expected_screen_xyz=[957, 525.5, None]),
        ]
        for mutate in mutations:
            bad_snapshot, bad_vectors = copy.deepcopy(snapshot), copy.deepcopy(vectors)
            mutate(bad_snapshot, bad_vectors)
            try:
                check(bad_snapshot, bad_vectors, height)
            except ValueError:
                continue
            raise ValueError("C6n: corruption accepted")
        print(f"PASS: C6n rejects {len(mutations)} camera/vector corruptions.")
    print("PASS: C6n two measured idle snapshots, 14 analytical projection vectors. "
          "Native pixels, phase transitions, clipping and occlusion NOT RUN.")
