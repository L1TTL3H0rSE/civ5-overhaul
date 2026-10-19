"""Compose supplied placement records into a conditional pixel ledger; no native execution."""
import copy
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path

CONTRACT_HASH = "505e9f64acd2c61c18f18a70b3ceeaf9d907b42a5c4f6aaaebef2f6e6fad0dbc"
VECTOR_HASH = "342a14225c74627f00b3dfcf82ab0175c2b145a10e93527b0b110831a19f7d0a"
ASSUMPTIONS = {
    "builder": "main",
    "tile_size": 64,
    "sse": "binary32_nearest_even",
    "x87": "binary53_nearest_even",
    "normal_completion": True,
    "orientation_rectangles": "supplied",
    "anchor_transform_results": "supplied",
    "h7_classes": "supplied",
    "decoded_pieces": "supplied",
    "blend_offset_bits": "3e70fcf1",
}


def require(ok, message):
    if not ok:
        raise ValueError("C6v: " + message)


def fields(value, names):
    require(type(value) is dict and set(value) == set(names.split()), "exact fields: " + names)


def integer(value, lo, hi):
    require(type(value) is int and lo <= value <= hi, "integer outside bounded domain")
    return value


def sequence(value, size):
    require(type(value) is list and len(value) == size, "fixed-size list required")
    return value


def bounded_list(value, limit):
    require(type(value) is list and len(value) <= limit, "bounded list required")
    return value


def i32(value):
    return integer(value, -(1 << 31), (1 << 31) - 1)


def binary32(bits):
    require(type(bits) is str and re.fullmatch(r"[0-9a-f]{8}", bits) is not None,
            "lowercase binary32 bits required")
    require(int(bits, 16) & 0x7f800000 != 0x7f800000, "finite transform outputs required")
    return struct.unpack("<f", bytes.fromhex(bits)[::-1])[0]


def f32(value):
    return struct.unpack("<f", struct.pack("<f", value))[0]


def bits32(value):
    return struct.pack("<f", value)[::-1].hex()


K1 = binary32("37800080")
C = binary32("3e70fcf1")
R255 = binary32("3b808081")
W0 = binary32("358637bd")


def anchor_integer(bits):
    value = binary32(bits)
    # The anchor branch adds/subtracts in x87, then stores a double before floor/ceil.
    rounded = math.floor(value + 0.5) if value >= 0 else math.ceil(value - 0.5)
    return i32(int(f32(rounded)))


def trunc_div(value, divisor):
    return value // divisor if value >= 0 else -((-value) // divisor)


def channels(value):
    sequence(value, 4)
    integer(value[0], 0, 65535)
    for component in value[1:]:
        integer(component, 0, 255)
    return value


def axis_crop(start, end, low, high, size):
    if start < end:
        first, stop, direction = max(start, low), min(end, high), 1
        source = first - start
    else:
        right, left = min(start, high), max(end, low)
        first, stop, direction = right - 1, left - 1, -1
        source = start - right
    length = abs(stop - first)
    require((stop - first) * direction >= 0, "inverted native crop is outside normal completion")
    require(0 <= source <= source + length <= size and length <= 64,
            "source crop outside decoded piece or tile scratch capacity")
    return [first, stop, direction, source, source + length]


def crop(bounds, tx, ty, raster_width, size):
    x0, y0, x1, y1 = bounds
    low, high = tx * 64, (tx + 1) * 64
    if min(x0, x1) > high:
        x0, x1 = i32(x0 - raster_width), i32(x1 - raster_width)
    if max(x0, x1) < low:
        x0, x1 = i32(x0 + raster_width), i32(x1 + raster_width)
    xc = axis_crop(x0, x1, low, high, size)
    yc = axis_crop(y0, y1, ty * 64, (ty + 1) * 64, size)
    # In this accepted crop domain, iterated destination coordinates are within this tile.
    # The native +10*width signed remainder therefore maps each such X back to itself.
    i32(10 * raster_width + xc[0])
    i32(10 * raster_width + xc[1])
    return {"rebased_bounds": [x0, y0, x1, y1], "x": xc, "y": yc}


def state(s, w, material, dominance):
    return {"s_bits": bits32(s), "w_bits": bits32(w), "material": material,
            "dominance": dominance}


def compose(data):
    """Return descriptors and requested-pixel ledgers for one bounded supplied main-path batch."""
    fields(data, "assumptions raster orientations patterns pieces records pixels")
    require(data["assumptions"] == ASSUMPTIONS and
            type(data["assumptions"].get("tile_size")) is int and
            data["assumptions"].get("normal_completion") is True,
            "explicit qualified supplied inputs and arithmetic assumptions required")
    require(sys.float_info.radix == 2 and sys.float_info.mant_dig == 53,
            "binary64 host arithmetic required")
    width, height = sequence(data["raster"], 2)
    for extent in (width, height):
        integer(extent, 64, 16384)
        require(extent % 64 == 0, "raster must contain complete 64 by 64 tiles")
    nx, ny = width // 64, height // 64
    orientations, pieces, patterns = {}, {}, {}
    for orientation in bounded_list(data["orientations"], 256):
        fields(orientation, "id rect128 rect512")
        oid = integer(orientation["id"], 0, 255)
        require(oid not in orientations, "duplicate orientation")
        for size in (128, 512):
            rect = sequence(orientation["rect" + str(size)], 4)
            for value in rect:
                i32(value)
            require(abs(rect[2] - rect[0]) == size and abs(rect[3] - rect[1]) == size,
                    "only full-size axis-aligned directed rectangles are qualified")
        orientations[oid] = orientation
    for piece in bounded_list(data["pieces"], 4096):
        fields(piece, "id size class decoded")
        pid = integer(piece["id"], 0, 65535)
        require(pid not in pieces, "duplicate piece")
        integer(piece["size"], 128, 512)
        require(piece["size"] in (128, 512), "compiled piece size must be 128 or 512")
        integer(piece["class"], 0, 65535)
        fields(piece["decoded"], "uniform overrides")
        channels(piece["decoded"]["uniform"])
        overrides = {}
        for override in bounded_list(piece["decoded"]["overrides"], 4096):
            sequence(override, 6)
            xy = tuple(integer(v, 0, piece["size"] - 1) for v in override[:2])
            require(xy not in overrides, "duplicate decoded texel override")
            overrides[xy] = channels(override[2:])
        pieces[pid] = (piece, overrides)
    for pattern in bounded_list(data["patterns"], 4096):
        fields(pattern, "id piece")
        pid = integer(pattern["id"], 0, 65535)
        integer(pattern["piece"], 0, 65535)
        require(pid not in patterns and pattern["piece"] in pieces, "unique bound pattern required")
        patterns[pid] = pattern["piece"]

    descriptors, tiles = [], {}
    for ordinal, record in enumerate(bounded_list(data["records"], 4096)):
        fields(record, "pattern orientation anchor_cube transformed_anchor_bits")
        integer(record["pattern"], 0, 65535)
        integer(record["orientation"], 0, 255)
        require(record["pattern"] in patterns and record["orientation"] in orientations,
                "record identity must resolve to supplied pattern and orientation")
        for value in sequence(record["anchor_cube"], 3):
            i32(value)
        anchor = [anchor_integer(v) for v in sequence(record["transformed_anchor_bits"], 2)]
        pid = patterns[record["pattern"]]
        piece = pieces[pid][0]
        rect = orientations[record["orientation"]]["rect" + str(piece["size"])]
        bounds = [i32(value + anchor[i % 2]) for i, value in enumerate(rect)]
        descriptor = {"record": ordinal, "piece": pid, "anchor_rounded": anchor,
                      "bounds": bounds, "size": piece["size"], "class": piece["class"]}
        descriptors.append(descriptor)
        for tx in range(trunc_div(min(bounds[0], bounds[2]), 64),
                        trunc_div(max(bounds[0], bounds[2]), 64) + 1):
            biased = i32(100 * nx + tx)
            require(biased >= 0, "negative signed remainder would address an invalid tile")
            wrapped = biased % nx
            for ty in range(trunc_div(min(bounds[1], bounds[3]), 64),
                            trunc_div(max(bounds[1], bounds[3]), 64) + 1):
                if 0 <= ty < ny:
                    occurrences = tiles.setdefault((wrapped, ty), [])
                    require(len(occurrences) < 256, "native tile ordinal capacity exceeded")
                    clipped = crop(bounds, wrapped, ty, width, piece["size"])
                    occurrences.append((ordinal, [tx, ty], clipped))

    result_pixels, seen = [], set()
    for request in bounded_list(data["pixels"], 4096):
        fields(request, "xy h7_class")
        x, y = sequence(request["xy"], 2)
        integer(x, 0, width - 1)
        integer(y, 0, height - 1)
        integer(request["h7_class"], 0, 255)
        require((x, y) not in seen, "duplicate requested pixel")
        seen.add((x, y))
        s, w, material, dominance = 0.0, W0, 3, 0
        ledger = []
        for ordinal, builder_xy, clipped in tiles.get((x // 64, y // 64), []):
            descriptor = descriptors[ordinal]
            xc, yc = clipped["x"], clipped["y"]
            ix, iy = (x - xc[0]) * xc[2], (y - yc[0]) * yc[2]
            crop_width, crop_height = xc[4] - xc[3], yc[4] - yc[3]
            covered = 0 <= ix < crop_width and 0 <= iy < crop_height
            texel, source_xy, packed_index = None, None, None
            gate = covered and request["h7_class"] == descriptor["class"]
            if covered:
                source_xy = [xc[3] + ix, yc[3] + iy]
                packed_index = iy * crop_width + ix
                piece, overrides = pieces[descriptor["piece"]]
                texel = overrides.get(tuple(source_xy), piece["decoded"]["uniform"])
                if gate:
                    h, weight, dom, mat = texel
                    if dom > dominance:
                        dominance, material = dom, mat
                    t = f32(f32(float(h) * K1) - C)
                    wp = f32(float(weight) * R255)
                    s = f32(f32(t * wp) + s)
                    w = f32(w + wp)
            ledger.append({"record": ordinal, "piece": descriptor["piece"],
                           "builder_xy": builder_xy, "crop": clipped,
                           "source_xy": source_xy, "packed_index": packed_index,
                           "channels": texel, "class_pass": gate,
                           "after": state(s, w, material, dominance)})
        # PC53/RN applies to arithmetic. The source changes only FISTP to truncation.
        stored = math.trunc(((s / w) + C) * 65535.0)
        i32(stored)
        result_pixels.append({"xy": [x, y], "h7_class": request["h7_class"], "ledger": ledger,
                              "final": {**state(s, w, material, dominance), "raw16": stored & 65535}})
    return {"descriptors": descriptors, "pixels": result_pixels}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def read_json(path):
    raw = Path(path).read_bytes().replace(b"\r\n", b"\n")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    def nonfinite(value):
        raise ValueError("C6v: nonfinite JSON literal: " + value)
    return raw, json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=nonfinite)


def check_contract(contract, corpus, raw):
    require(hashlib.sha256(canonical(contract).encode()).hexdigest() == CONTRACT_HASH,
            "contract identity mismatch")
    require(hashlib.sha256(raw).hexdigest() == VECTOR_HASH, "normalized corpus identity mismatch")
    require(contract["validation"]["vector_sha256"] == VECTOR_HASH and
            contract["validation"]["text_hash_format"] == "UTF-8 with CRLF normalized to LF",
            "declared corpus identity mismatch")
    for vector in corpus["vectors"]:
        require(compose(vector["input"]) == vector["expected"], vector["id"] + " result mismatch")
    for vector in corpus["reject_inputs"]:
        try:
            compose(vector["input"])
        except ValueError:
            continue
        raise ValueError("C6v: accepted out-of-domain input " + vector["id"])


def validate(spec_path, self_test=False):
    spec_path = Path(spec_path)
    _, contract = read_json(spec_path / "c6v-pixel-composition.json")
    raw, corpus = read_json(spec_path / "contract-vectors/c6v-pixel-composition.json")
    check_contract(contract, corpus, raw)
    rejected = 0
    if self_test:
        mutations = []
        for field in ("rules", "unknown", "provenance", "input_domain", "scope"):
            altered = copy.deepcopy(contract)
            altered[field] = None
            mutations.append((altered, corpus, raw))
        for index, vector in enumerate(corpus["vectors"]):
            altered = copy.deepcopy(corpus)
            altered["vectors"][index]["expected"] = None
            mutations.append((contract, altered, raw))
            mutations.append((contract, altered, canonical(altered).encode()))
        for args in mutations:
            try:
                check_contract(*args)
            except ValueError:
                rejected += 1
            else:
                raise ValueError("C6v: accepted corrupt public contract/corpus")
    return {"suite": "c6v", "vectors": len(corpus["vectors"]),
            "rejected_inputs": len(corpus["reject_inputs"]), "corruptions_rejected": rejected,
            "generated_named_raw16": "0/7", "scope": "supplied main-path pixel composition"}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, default=Path(__file__).resolve().parents[1] / "spec")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    print(json.dumps(validate(args.spec, args.self_test), indent=2))
