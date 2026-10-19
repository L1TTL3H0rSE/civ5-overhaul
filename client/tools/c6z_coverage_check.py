"""Ordered coverage of supplied triangles; no geometry generation or storage."""
import argparse
import copy
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

CONTRACT_HASH = "03db886000051e2fbaa1e1c3e3e30562705d544f355833351bf4f43af1e01a11"
VECTOR_HASH = "1a3b15d710683b1965947e1b457f62cd85e97dab87c7a5aef627d5be47957505"
VALID_COUNT = 29
REJECT_COUNT = 40
AREA_EPSILON = Fraction(5902958103587057, 1 << 69)


def require(ok, message):
    if not ok:
        raise ValueError("C6z: " + message)


def keys(obj, names):
    require(type(obj) is dict and set(obj) == set(names), "object fields")


def value(word):
    exponent, mantissa = (word >> 23) & 255, word & 0x7fffff
    require(exponent != 255 and (exponent or not mantissa), "normal-or-zero binary32")
    if exponent == 0:
        return Fraction(0)
    mantissa |= 1 << 23
    power = exponent - 150
    result = Fraction(mantissa << power) if power >= 0 else Fraction(mantissa, 1 << -power)
    return -result if word & 0x80000000 else result


def rounded(number, precision=24):
    number = Fraction(number)
    if not number:
        return Fraction(0)
    sign = -1 if number < 0 else 1
    number = abs(number)
    n, d = number.numerator, number.denominator
    exponent = n.bit_length() - d.bit_length()
    if (n < d << exponent) if exponent >= 0 else (n << -exponent < d):
        exponent -= 1
    low, high = (-126, 127) if precision == 24 else (-1022, 1023)
    # Below the normal range, IEEE rounding uses the fixed subnormal step.
    # The resulting word may still carry into minimum normal; accept that
    # case, while retaining this contract's rejection of subnormals/true UF0.
    shift = precision - 1 - max(exponent, low)
    n, d = (n << shift, d) if shift >= 0 else (n, d << -shift)
    significand, remainder = divmod(n, d)
    significand += int(2 * remainder > d or (2 * remainder == d and significand & 1))
    if exponent < low:
        require(significand == 1 << (precision - 1), "normal-or-exact-zero arithmetic profile")
        exponent = low
    elif significand == 1 << precision:
        significand >>= 1
        exponent += 1
    require(low <= exponent <= high, "normal-or-exact-zero arithmetic profile")
    shift = exponent - (precision - 1)
    return sign * (Fraction(significand << shift) if shift >= 0
                   else Fraction(significand, 1 << -shift))


def bits_hex(number):
    number = rounded(number)
    if not number:
        return "00000000"
    sign = 0x80000000 if number < 0 else 0
    number = abs(number)
    n, d = number.numerator, number.denominator
    exponent = n.bit_length() - d.bit_length()
    if (n < d << exponent) if exponent >= 0 else (n << -exponent < d):
        exponent -= 1
    shift = 23 - exponent
    significand = (n << shift) // d if shift >= 0 else n // (d << -shift)
    return f"{sign | ((exponent + 127) << 23) | (significand - (1 << 23)):08x}"


def add(a, b):
    return rounded(a + b)


def subtract(a, b):
    return rounded(a - b)


def multiply(a, b):
    return rounded(a * b)


def lower_bound(number):
    number = rounded(number + Fraction(1, 2), 53)
    return number.numerator // number.denominator


def compose(data):
    keys(data, ("vertices_xy_bits", "triangles", "row_limit"))
    rows, triangles, row_limit = data["vertices_xy_bits"], data["triangles"], data["row_limit"]
    require(type(rows) is list and 1 <= len(rows) <= 256, "vertex count")
    require(type(triangles) is list and len(triangles) <= 256, "triangle count")
    require(type(row_limit) is int and 0 <= row_limit <= 32768, "row limit")
    vertices = []
    for row in rows:
        require(type(row) is list and len(row) == 2, "coordinate pair")
        parsed = []
        for text in row:
            require(type(text) is str and re.fullmatch(r"[0-9a-f]{8}", text), "binary32 hex")
            number = value(int(text, 16))
            require(abs(number) <= 32768, "coordinate magnitude")
            parsed.append(number)
        vertices.append(parsed)
    for triangle in triangles:
        require(type(triangle) is list and len(triangle) == 3, "index triple")
        require(all(type(i) is int and 0 <= i < len(vertices) for i in triangle), "vertex index")

    # Resource limits reject the entire invocation, even if a large rectangle
    # would later be skipped as degenerate. They never clip a triangle.
    prepared, budget = [], 0
    for triangle in triangles:
        points = [vertices[i] for i in triangle]
        start = [lower_bound(min(p[k] for p in points)) for k in (0, 1)]
        end = [int(max(p[k] for p in points)) + 1 for k in (0, 1)]
        extent = [max(0, end[k] - start[k]) for k in (0, 1)]
        require(max(extent) <= 128, "scan extent")
        budget += extent[0] * extent[1]
        require(budget <= 65536, "candidate budget")
        prepared.append((points, start, end, extent))

    samples, ledger, visited = [], [], 0
    for ordinal, (triangle, item) in enumerate(zip(triangles, prepared)):
        points, start, end, extent = item
        xy = [[subtract(p[k], Fraction(start[k])) for k in (0, 1)] for p in points]
        (x0, y0), (x1, y1), (x2, y2) = xy
        a = [subtract(y1, y2), subtract(y2, y0), subtract(y0, y1)]
        b = [subtract(x2, x1), subtract(x0, x2), subtract(x1, x0)]
        c = [subtract(multiply(y2, x1), multiply(x2, y1)),
             subtract(multiply(x2, y0), multiply(y2, x0)),
             subtract(multiply(y1, x0), multiply(x1, y0))]
        area = add(add(multiply(b[0], y0), multiply(a[0], x0)), c[0])
        skipped = abs(area) < AREA_EPSILON
        record = dict(triangle=ordinal, indices=triangle[:], coefficient_byte_offset=12 * ordinal,
                      scan_bbox=start + end, bbox_candidate_count=extent[0] * extent[1],
                      relative_xy_bits=[[bits_hex(v) for v in p] for p in xy],
                      edge_a_bits=list(map(bits_hex, a)), edge_b_bits=list(map(bits_hex, b)),
                      edge_c_bits=list(map(bits_hex, c)), area_bits=bits_hex(area),
                      skipped_small_area=skipped, reciprocal_bits=None,
                      visited=0, edge_pass=0, row_pass=0, sample_start=len(samples))
        if not skipped:
            inverse = rounded(1 / area)
            record["reciprocal_bits"] = bits_hex(inverse)
            row_factor = Fraction(0)
            for y in range(start[1], end[1]):
                column_factor = Fraction(0)
                if start[0] < end[0]:
                    row0 = add(multiply(c[0], inverse), multiply(b[0], row_factor))
                    row1, row2 = multiply(b[1], row_factor), multiply(b[2], row_factor)
                    base1, base2 = multiply(c[1], inverse), multiply(c[2], inverse)
                    for x in range(start[0], end[0]):
                        bary1 = add(add(multiply(a[1], column_factor), base1), row1)
                        bary2 = add(add(multiply(a[2], column_factor), base2), row2)
                        bary0 = add(multiply(a[0], column_factor), row0)
                        bary = [bary0, bary1, bary2]
                        record["visited"] += 1
                        visited += 1
                        if all(v >= 0 for v in bary):
                            record["edge_pass"] += 1
                            if 0 <= y < row_limit:
                                record["row_pass"] += 1
                                samples.append(dict(triangle=ordinal, xy=[x, y],
                                                    barycentric_bits=list(map(bits_hex, bary))))
                        column_factor = add(column_factor, inverse)
                row_factor = add(row_factor, inverse)
        record["sample_count"] = len(samples) - record["sample_start"]
        ledger.append(record)
    return dict(triangles=ledger, samples=samples, visited_candidates=visited,
                preflight_candidates=budget)


def check_contract(contract):
    encoded = json.dumps(contract, sort_keys=True, separators=(",", ":")).encode()
    require(hashlib.sha256(encoded).hexdigest() == CONTRACT_HASH, "fixed contract and boundaries")


def check_cases(corpus):
    keys(corpus, ("schema", "scope", "vectors", "rejects"))
    require(corpus["schema"] == "c6z-triangle-coverage-v1" and corpus["scope"] ==
            "Supplied pre-storage triangles only; no owner geometry or generation", "corpus scope")
    rows, rejects = corpus["vectors"], corpus["rejects"]
    require(type(rows) is list and len(rows) == VALID_COUNT and
            [r["id"] for r in rows] == [f"C6Z-V{i:02}" for i in range(1, VALID_COUNT + 1)], "valid inventory")
    require(type(rejects) is list and len(rejects) == REJECT_COUNT and
            [r["id"] for r in rejects] == [f"C6Z-R{i:02}" for i in range(1, REJECT_COUNT + 1)], "reject inventory")
    for row in rows:
        keys(row, ("id", "case", "input", "expected"))
        actual = compose(row["input"])
        require(json.dumps(actual, sort_keys=True) == json.dumps(row["expected"], sort_keys=True), row["id"])
    for row in rejects:
        keys(row, ("id", "case", "input"))
        try:
            compose(row["input"])
        except ValueError:
            continue
        raise ValueError("C6z: accepted rejected input " + row["id"])


def validate(spec_path, self_test=False):
    spec_path = Path(spec_path)

    def read(name):
        path = spec_path / name
        require(path.stat().st_size < 1048576, "artifact size")
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        return json.loads(raw), hashlib.sha256(raw).hexdigest()

    contract, _ = read("c6z-triangle-coverage.json")
    corpus, digest = read("contract-vectors/c6z-triangle-coverage.json")
    require(digest == VECTOR_HASH, "fixed LF-normalized corpus")
    check_contract(contract)
    check_cases(corpus)
    if self_test:
        mutations = [
            lambda c: c["vectors"][0]["expected"].update(visited_candidates=-1),
            lambda c: c["vectors"][0]["expected"]["triangles"][0].update(area_bits="00000000"),
            lambda c: c["vectors"][0]["expected"]["samples"][0].update(xy=[-99, -99]),
            lambda c: c["vectors"][0]["expected"]["samples"][0].update(barycentric_bits=["00000000"] * 3),
            lambda c: c["vectors"][0]["expected"]["triangles"][0].update(coefficient_byte_offset=12),
            lambda c: c["vectors"][0]["expected"]["triangles"][0].update(scan_bbox=[0, 0, 1, 1]),
            lambda c: c["vectors"][0]["expected"]["samples"].reverse(),
            lambda c: c["vectors"][0]["expected"].update(extra=True),
            lambda c: c["vectors"].pop(),
            lambda c: c["rejects"].pop(),
            lambda c: c.update(scope="owner generation"),
            lambda c: c["rejects"][0].update(input=copy.deepcopy(c["vectors"][0]["input"])),
        ]
        for mutate in mutations:
            bad = copy.deepcopy(corpus)
            mutate(bad)
            try:
                check_cases(bad)
            except ValueError:
                continue
            raise ValueError("C6z: semantic corruption accepted")
        for field in ("status", "input_domain", "unknown", "validation"):
            bad = copy.deepcopy(contract)
            bad[field] = "corrupted"
            try:
                check_contract(bad)
            except ValueError:
                continue
            raise ValueError("C6z: contract corruption accepted")
        print("PASS: C6z rejects 16 contract/corpus corruptions.")
    print(f"PASS: C6z {VALID_COUNT} supplied triangle cases, {REJECT_COUNT} domain rejects. "
          "Owner geometry, storage and raw16 generation remain unverified (0/7).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec-path", type=Path, default=Path(__file__).resolve().parents[1] / "spec")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    validate(args.spec_path, args.self_test)
