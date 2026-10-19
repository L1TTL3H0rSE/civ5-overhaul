"""Supplied covered-sample height updates; no geometry or owner generation."""
import argparse
import copy
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

CONTRACT_HASH = "6469d2e67af45f5c181a0c2c618a46f82c64adcfca444b46dc7295a8147b1702"
VECTOR_HASH = "210899c132e37ab944052f18178be5e289093127674f9696745f6c4bbe56538b"
VALID_COUNT = 36
REJECT_COUNT = 42
ZERO, ONE, TWO = 0, 0x3f800000, 0x40000000
NORMALIZER, SCALE = 0x37800080, 0x477fff00


def require(ok, message):
    if not ok:
        raise ValueError("C6x: " + message)


def keys(value, names):
    require(type(value) is dict and set(value) == set(names), "object fields")


def integer(value, low, high):
    require(type(value) is int and low <= value <= high, "integer domain")
    return value


def value(bits):
    exponent, mantissa = (bits >> 23) & 255, bits & 0x7fffff
    require(exponent != 255 and (exponent != 0 or mantissa == 0), "normal-or-zero binary32")
    if exponent == 0:
        return Fraction(0)
    mantissa |= 1 << 23
    power = exponent-150
    result = Fraction(mantissa << power) if power >= 0 else Fraction(mantissa, 1 << -power)
    return -result if bits & 0x80000000 else result


def round32(number):
    if number == 0:
        return ZERO
    sign = 0x80000000 if number < 0 else 0
    number = abs(Fraction(number))
    n, d = number.numerator, number.denominator
    exponent = n.bit_length()-d.bit_length()
    if (n < d << exponent) if exponent >= 0 else (n << -exponent < d):
        exponent -= 1
    shift = 149 if exponent < -126 else 23-exponent
    q, remainder = divmod(n << shift, d) if shift >= 0 else divmod(n, d << -shift)
    denominator = d if shift >= 0 else d << -shift
    q += int(2*remainder > denominator or (2*remainder == denominator and q & 1))
    if exponent < -126:
        if q == 0:
            return ZERO
        require(q == 1 << 23, "subnormal intermediate")
        return sign | 0x00800000
    if q == 1 << 24:
        q >>= 1
        exponent += 1
    require(-126 <= exponent <= 127, "nonfinite intermediate")
    return sign | ((exponent+127) << 23) | (q-(1 << 23))


def add(a, b):
    return round32(value(a)+value(b))


def multiply(a, b):
    return round32(value(a)*value(b))


def bits_hex(bits):
    return f"{bits:08x}" if bits & 0x7fffffff else "00000000"


def triplet(row, nonnegative=False):
    require(type(row) is list and len(row) == 3, "three binary32 inputs")
    result = []
    for item in row:
        require(type(item) is str and re.fullmatch(r"[0-9a-f]{8}", item), "lowercase binary32 hex")
        bits = int(item, 16)
        number = value(bits)
        require(abs(number) <= 32768 and (not nonnegative or number >= 0), "bounded scalar input")
        result.append(bits if number else ZERO)
    return result


def compose(data):
    keys(data, ("initial_raw16", "updates"))
    old = integer(data["initial_raw16"], 0, 65535)
    require(type(data["updates"]) is list and len(data["updates"]) <= 256, "update count")
    parsed = []
    for update in data["updates"]:
        keys(update, ("barycentric_bits", "height_bits", "diagonal_bits", "edge_bits"))
        parsed.append((triplet(update["barycentric_bits"], True), triplet(update["height_bits"]),
                       triplet(update["diagonal_bits"]), triplet(update["edge_bits"])))

    ledger = []
    for index, (b, h, d, c) in enumerate(parsed):
        diagonal = [multiply(multiply(d[i], b[i]), b[i]) for i in range(3)]
        cross = [multiply(multiply(multiply(c[0], b[1]), b[0]), TWO),
                 multiply(multiply(multiply(c[1], b[2]), b[1]), TWO),
                 multiply(multiply(multiply(c[2], b[2]), b[0]), TWO)]
        quadratic = diagonal[0]
        for term in diagonal[1:]+cross:
            quadratic = add(quadratic, term)
        alpha = ZERO if value(quadratic) < 0 else quadratic
        triangle = add(add(multiply(h[2], b[2]), multiply(h[1], b[1])), multiply(h[0], b[0]))
        weighted = multiply(triangle, alpha)
        retained = multiply(multiply(round32(old), NORMALIZER), round32(1-value(alpha)))
        scaled = multiply(add(weighted, retained), SCALE)
        number = value(scaled)
        converted = (1 if number >= 0 else -1)*(abs(number.numerator)//number.denominator)
        require(-(1 << 31) <= converted < (1 << 31), "signed-i32 conversion domain")
        after = converted & 65535
        ledger.append({"index": index, "before_raw16": old,
                       "quadratic_bits": bits_hex(quadratic), "alpha_bits": bits_hex(alpha),
                       "triangle_height_bits": bits_hex(triangle), "weighted_bits": bits_hex(weighted),
                       "retained_bits": bits_hex(retained), "scaled_bits": bits_hex(scaled),
                       "cvtt_i32": converted, "raw16": after})
        old = after
    return {"raw16": old, "ledger": ledger}


def check_contract(contract):
    encoded = json.dumps(contract, sort_keys=True, separators=(",", ":")).encode()
    require(hashlib.sha256(encoded).hexdigest() == CONTRACT_HASH, "fixed contract and boundaries")


def check_cases(corpus):
    keys(corpus, ("schema", "scope", "vectors", "rejects"))
    require(corpus["schema"] == "c6x-height-updates-v1" and corpus["scope"] ==
            "Supplied covered samples; no geometry, material or owner-generation claim", "corpus scope")
    rows, rejects = corpus["vectors"], corpus["rejects"]
    require(type(rows) is list and len(rows) == VALID_COUNT and
            [r["id"] for r in rows] == [f"C6X-V{i:02}" for i in range(1, VALID_COUNT+1)], "valid inventory")
    require(type(rejects) is list and len(rejects) == REJECT_COUNT and
            [r["id"] for r in rejects] == [f"C6X-R{i:02}" for i in range(1, REJECT_COUNT+1)], "reject inventory")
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
        raise ValueError("C6x: accepted rejected input " + row["id"])


def validate(spec_path, self_test=False):
    spec_path = Path(spec_path)

    def read(name):
        path = spec_path / name
        require(path.stat().st_size < 1048576, "artifact size")
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        return json.loads(raw), hashlib.sha256(raw).hexdigest()

    contract, _ = read("c6x-height-updates.json")
    corpus, digest = read("contract-vectors/c6x-height-updates.json")
    require(digest == VECTOR_HASH, "fixed LF-normalized corpus")
    check_contract(contract)
    check_cases(corpus)
    if self_test:
        mutations = [
            lambda c: c["vectors"][0]["expected"].update(raw16=-1),
            lambda c: c["vectors"][1]["expected"]["ledger"][0].update(alpha_bits="3f800000"),
            lambda c: c["vectors"][2]["expected"]["ledger"][0].update(cvtt_i32=123),
            lambda c: c["vectors"][3]["expected"].update(extra=True),
            lambda c: c["vectors"].pop(),
            lambda c: c["rejects"].pop(),
            lambda c: c.update(scope="owner execution"),
            lambda c: c["rejects"][0].update(input=copy.deepcopy(c["vectors"][0]["input"])),
        ]
        for mutate in mutations:
            bad = copy.deepcopy(corpus)
            mutate(bad)
            try:
                check_cases(bad)
            except ValueError:
                continue
            raise ValueError("C6x: semantic corruption accepted")
        for field in ("status", "input_domain", "unknown", "validation"):
            bad = copy.deepcopy(contract)
            bad[field] = "corrupted"
            try:
                check_contract(bad)
            except ValueError:
                continue
            raise ValueError("C6x: contract corruption accepted")
        print("PASS: C6x rejects 12 contract/corpus corruptions.")
    print(f"PASS: C6x {VALID_COUNT} supplied sequences, {REJECT_COUNT} domain rejects. "
          "Coverage and owner raw16 generation remain unverified (0/7).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec-path", type=Path, default=Path(__file__).resolve().parents[1] / "spec")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    validate(args.spec_path, args.self_test)
